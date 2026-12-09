"""
ETL - Campus Alimentar UPCoimbra (SI2 2026/2027)

Extrai os serviços das duas origens operacionais, harmoniza-os, valida-os
e carrega o data mart em estrela CampusAlimentarDM (SQL Server).

    Origem MYSQL     -> base campus_alimentar_db (unidades U001..U015, massas em kg)
    Origem CSV_LOCAL -> ficheiro servicos_cantina_local.csv (unidade U016, massas em g)

Fluxo:
    1. Extração      : cadastro + serviços do MySQL; linhas do CSV (lidas como texto)
    2. Harmonização  : datas, códigos de período e estado, g -> kg, vírgula decimal
    3. Duplicados    : cópias idênticas; versões contraditórias do mesmo id
    4. Validação     : regras de negócio do enunciado (secção 3.4)
    5. Unicidade     : no máximo um serviço por unidade, data e período
    6. Carga         : dim_periodo, dim_unidade (SCD 1) e fact_servico (MERGE);
                       sk_calendario obtido pela data em dim_calendario_academico
    7. Registo       : ficheiros em saida/ (fora da base de dados):
                         rejeitados_<data>.csv - cada registo não carregado e o motivo
                         execucoes.csv         - uma linha por execução com as contagens

Utilização:
    python etl_campus.py                       # execução completa
    python etl_campus.py --dry-run             # só extrai e valida (não escreve no SQL Server)
    python etl_campus.py --config outro.ini

Nunca se faz JOIN entre servico.id_servico (MySQL) e id_servico_local (CSV):
a identidade de um serviço é sempre o par (origem, identificador na origem).
"""

from __future__ import annotations

import argparse
import configparser
import csv
import json
import logging
import re
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

# ---------------------------------------------------------------------------
# Constantes do domínio
# ---------------------------------------------------------------------------
MYSQL = "MYSQL"
CSV_LOCAL = "CSV_LOCAL"
SK_ORIGEM = {MYSQL: 1, CSV_LOCAL: 2}

MAPA_PERIODO_CSV = {"ALMOCO": "ALM", "JANTAR": "JAN"}
MAPA_ESTADO_CSV = {"F": "concluido", "C": "cancelado", "P": "planeado"}
ESTADOS_VALIDOS = {"concluido", "cancelado", "planeado"}

CONTAGENS = ["refeicoes_previstas", "refeicoes_preparadas", "refeicoes_servidas"]
MASSAS = ["massa_preparada_kg", "massa_servida_kg", "sobra_aproveitada_kg", "desperdicio_kg"]
VALORES = ["receita_eur", "custo_direto_eur"]
MEDIDAS = CONTAGENS + MASSAS + VALORES          # as 9 medidas obrigatórias

TOLERANCIA_BALANCO_KG = Decimal("0.010")        # 10 g (enunciado, 3.4)
MIL = Decimal(1000)

RE_INTEIRO = re.compile(r"^-?\d+$")
RE_MONTANTE = re.compile(r"^-?\d+(,\d{1,2})?$")  # vírgula decimal, até 2 casas
RE_DATA_CSV = re.compile(r"^\d{2}/\d{2}/\d{4}$")

log = logging.getLogger("etl")


# ---------------------------------------------------------------------------
# Funções auxiliares de conversão
# ---------------------------------------------------------------------------
def para_date(v) -> date | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    return datetime.strptime(str(v)[:10], "%Y-%m-%d").date()


def para_decimal(v) -> Decimal | None:
    """Converte sem perder precisão (Decimal do MySQL, ou float/str noutros clientes)."""
    if v is None:
        return None
    return v if isinstance(v, Decimal) else Decimal(str(v))


def para_hora(v) -> str:
    """TIME do MySQL chega como timedelta (pymysql); devolve 'HH:MM:SS'."""
    if isinstance(v, timedelta):
        s = int(v.total_seconds())
        return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"
    if isinstance(v, time):
        return v.strftime("%H:%M:%S")
    return str(v)


def texto_json(d: dict) -> str:
    return json.dumps({k: (str(v) if v is not None else None) for k, v in d.items()}, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Representação comum de um serviço
# ---------------------------------------------------------------------------
class Servico:
    """Um serviço de qualquer origem, já na representação comum."""

    __slots__ = ("origem", "id_origem", "id_servico", "codigo_unidade", "data", "codigo_periodo",
                 "estado", "medidas", "problemas", "original", "linha")

    def __init__(self, origem: str, id_origem: str, original: dict, linha: int | None = None):
        self.origem = origem
        self.id_origem = id_origem            # texto, tal como veio (para rastreabilidade)
        self.id_servico: int | None = None    # inteiro validado
        self.codigo_unidade: str | None = None
        self.data: date | None = None
        self.codigo_periodo: str | None = None
        self.estado: str | None = None
        self.medidas: dict[str, object] = {}  # None = ausente; "INVALIDO" = texto não interpretável
        self.problemas: list[tuple[str, str]] = []
        self.original = original              # registo original (para o ficheiro de rejeitados)
        self.linha = linha                    # nº da linha no CSV (1 = cabeçalho)

    def problema(self, codigo: str, descricao: str) -> None:
        self.problemas.append((codigo, descricao))

    def conteudo_negocio(self) -> tuple:
        """Campos que definem o serviço (ignora observações e identificador)."""
        return (self.codigo_unidade, self.data, self.codigo_periodo, self.estado,
                tuple(self.medidas.get(m) for m in MEDIDAS))

    def ref(self) -> str:
        return f"({self.origem}, {self.id_origem})" + (f" linha {self.linha}" if self.linha else "")


# ---------------------------------------------------------------------------
# 1. EXTRAÇÃO
# ---------------------------------------------------------------------------
def _consulta(conn, sql: str) -> list[dict]:
    cur = conn.cursor()
    cur.execute(sql)
    nomes = [c[0] for c in cur.description]
    linhas = [dict(zip(nomes, r)) for r in cur.fetchall()]
    cur.close()
    return linhas


def extrair_mysql(conn) -> tuple[list[dict], list[dict], list[dict]]:
    """Devolve (cadastro de unidades, períodos, serviços) do MySQL."""
    cadastro = _consulta(conn, """
        SELECT u.id_unidade, u.codigo AS codigo_unidade, u.nome AS nome_unidade,
               u.lugares_sentados, u.data_abertura, u.origem_registo AS origem_prevista,
               t.codigo AS tipo_unidade_codigo, t.designacao AS tipo_unidade_designacao,
               c.codigo AS campus_codigo, c.nome AS campus_nome,
               l.codigo AS localizacao_codigo, l.municipio, l.distrito, l.pais_codigo,
               l.latitude, l.longitude
        FROM unidade u
        JOIN tipo_unidade t ON t.id_tipo_unidade = u.id_tipo_unidade
        JOIN campus c       ON c.id_campus = u.id_campus
        JOIN localizacao l  ON l.id_localizacao = c.id_localizacao
        ORDER BY u.id_unidade""")
    periodos = _consulta(conn, """
        SELECT id_periodo, codigo, designacao, hora_inicio, hora_fim
        FROM periodo_servico ORDER BY id_periodo""")
    servicos = _consulta(conn, """
        SELECT id_servico, id_unidade, data_servico, id_periodo, estado,
               refeicoes_previstas, refeicoes_preparadas, refeicoes_servidas,
               massa_preparada_kg, massa_servida_kg, sobra_aproveitada_kg, desperdicio_kg,
               receita_eur, custo_direto_eur, observacoes
        FROM servico ORDER BY id_servico""")
    log.info("MySQL: %d unidades, %d períodos, %d serviços", len(cadastro), len(periodos), len(servicos))
    return cadastro, periodos, servicos


def extrair_csv(caminho: Path) -> list[dict]:
    """Lê o CSV como texto (UTF-8, ';', aspas duplas); acrescenta o nº da linha."""
    with open(caminho, encoding="utf-8", newline="") as f:
        leitor = csv.DictReader(f, delimiter=";", quotechar='"')
        linhas = []
        for n, row in enumerate(leitor, start=2):
            row["_linha"] = n
            linhas.append(row)
    log.info("CSV: %d linhas lidas de %s", len(linhas), caminho.name)
    return linhas


# ---------------------------------------------------------------------------
# 2. HARMONIZAÇÃO
# ---------------------------------------------------------------------------
def harmonizar_mysql(row: dict, unidade_por_id: dict, periodo_por_id: dict) -> Servico:
    original = {k: v for k, v in row.items()}
    s = Servico(MYSQL, str(row["id_servico"]), original)
    s.id_servico = int(row["id_servico"])
    u = unidade_por_id.get(row["id_unidade"])
    s.codigo_unidade = u["codigo_unidade"] if u else f"id={row['id_unidade']}"
    s.data = para_date(row["data_servico"])
    p = periodo_por_id.get(row["id_periodo"])
    s.codigo_periodo = p["codigo"] if p else None
    if p is None:
        s.problema("PERIODO_INVALIDO", f"id_periodo {row['id_periodo']} não existe no cadastro")
    s.estado = row["estado"]
    if s.estado not in ESTADOS_VALIDOS:     # comparação sensível a maiúsculas (collation utf8mb4_bin)
        s.problema("ESTADO_INVALIDO", f"estado '{s.estado}' não reconhecido")
    for m in CONTAGENS:
        s.medidas[m] = None if row[m] is None else int(row[m])
    for m in MASSAS + VALORES:
        s.medidas[m] = para_decimal(row[m])
    return s


def _ler_inteiro(s: Servico, campo: str, texto: str):
    if texto == "":
        return None
    if not RE_INTEIRO.match(texto):
        s.problema("VALOR_INVALIDO", f"{campo}='{texto}' não é um inteiro")
        return "INVALIDO"
    return int(texto)


def harmonizar_csv(row: dict) -> Servico:
    linha = row.pop("_linha")
    original = dict(row)
    # normalização de formato: espaços à volta dos valores (ex.: ' 206 ') são removidos
    v = {k: (val or "").strip() for k, val in row.items()}
    s = Servico(CSV_LOCAL, v["id_servico_local"], original, linha)

    if RE_INTEIRO.match(v["id_servico_local"]) and int(v["id_servico_local"]) > 0:
        s.id_servico = int(v["id_servico_local"])
    else:
        s.problema("ID_INVALIDO", f"id_servico_local='{v['id_servico_local']}' não é um inteiro positivo")

    s.codigo_unidade = v["codigo_unidade"]

    txt = v["data_servico_local"]
    try:
        if not RE_DATA_CSV.match(txt):
            raise ValueError
        s.data = datetime.strptime(txt, "%d/%m/%Y").date()
    except ValueError:
        s.problema("DATA_INVALIDA", f"data_servico_local='{txt}' não é uma data DD/MM/AAAA existente")

    s.codigo_periodo = MAPA_PERIODO_CSV.get(v["periodo_local"])
    if s.codigo_periodo is None:
        s.problema("PERIODO_INVALIDO", f"periodo_local='{v['periodo_local']}' (esperado ALMOCO ou JANTAR)")

    s.estado = MAPA_ESTADO_CSV.get(v["estado_local"])
    if s.estado is None:
        s.problema("ESTADO_INVALIDO", f"estado_local='{v['estado_local']}' (esperado F, C ou P)")

    # contagens
    for m in CONTAGENS:
        s.medidas[m] = _ler_inteiro(s, m, v[m])
    # massas: gramas inteiros -> kg (divisão exata em Decimal, sem arredondar)
    for m in MASSAS:
        campo_g = m.replace("_kg", "_g")
        g = _ler_inteiro(s, campo_g, v[campo_g])
        s.medidas[m] = g if g in (None, "INVALIDO") else Decimal(g) / MIL
    # montantes: '1532,40' -> Decimal('1532.40')
    for m in VALORES:
        txt = v[m]
        if txt == "":
            s.medidas[m] = None
        elif RE_MONTANTE.match(txt):
            s.medidas[m] = Decimal(txt.replace(",", "."))
        else:
            s.problema("VALOR_INVALIDO", f"{m}='{txt}' não é um montante com vírgula decimal")
            s.medidas[m] = "INVALIDO"
    return s


# ---------------------------------------------------------------------------
# 3. DUPLICADOS POR IDENTIDADE OPERACIONAL
# ---------------------------------------------------------------------------
def tratar_duplicados_identidade(servicos: list[Servico], rejeitados: list[dict]) -> list[Servico]:
    """
    Agrupa por (origem, identificador). Num grupo com mais de um registo:
      - cópias idênticas (mesmo conteúdo de negócio): mantém-se a primeira, as restantes são DUPLICADO;
      - versões diferentes: não há critério objetivo para escolher (o CSV não tem data de
        atualização), por isso TODAS vão para QUARENTENA, sem escolha arbitrária.
    """
    grupos: dict[tuple, list[Servico]] = defaultdict(list)
    for s in servicos:
        grupos[(s.origem, s.id_origem)].append(s)

    resultado = []
    for (origem, ident), regs in grupos.items():
        if len(regs) == 1:
            resultado.append(regs[0])
            continue
        conteudos = {r.conteudo_negocio() for r in regs}
        if len(conteudos) == 1:
            resultado.append(regs[0])
            for r in regs[1:]:
                rejeitar(rejeitados, r, "DUPLICADO", "DUPLICADO_IDENTICO",
                         f"Cópia do serviço {regs[0].ref()} (reexportação); mantida a primeira ocorrência")
        else:
            difs = [m for m in MEDIDAS if len({str(r.medidas.get(m)) for r in regs}) > 1]
            outros = [f for f, i in (("unidade", 0), ("data", 1), ("período", 2), ("estado", 3))
                      if len({r.conteudo_negocio()[i] for r in regs}) > 1]
            campos = ", ".join(outros + difs)
            for r in regs:
                rejeitar(rejeitados, r, "QUARENTENA", "VERSOES_CONTRADITORIAS",
                         f"{len(regs)} versões do mesmo serviço ({origem}, {ident}) diferem em: {campos}. "
                         f"Sem critério objetivo para escolher; todas em quarentena")
    return resultado


# ---------------------------------------------------------------------------
# 4. VALIDAÇÃO (enunciado, secção 3.4)
# ---------------------------------------------------------------------------
def validar(s: Servico, unidades: dict, data_referencia: date) -> str:
    """Devolve 'VALIDO', 'EXCLUIDO' ou 'QUARENTENA' (os motivos ficam em s.problemas)."""
    # serviços cancelados/planeados: excluídos pela regra de negócio, sem imputar valores
    if s.estado in ("cancelado", "planeado"):
        return "EXCLUIDO"

    # cadastro: unidade existente e da origem prevista
    u = unidades.get(s.codigo_unidade)
    if u is None:
        s.problema("UNIDADE_DESCONHECIDA", f"unidade '{s.codigo_unidade}' não existe no cadastro")
    elif u["origem_prevista"] != s.origem:
        s.problema("ORIGEM_INCORRETA",
                   f"unidade {s.codigo_unidade} regista na origem {u['origem_prevista']}, não em {s.origem}")

    # datas
    if s.data is not None:
        if u is not None and s.data < para_date(u["data_abertura"]):
            s.problema("DATA_ANTERIOR_ABERTURA", f"serviço em {s.data} antes da abertura ({u['data_abertura']})")
        if s.data > data_referencia:
            s.problema("DATA_FUTURA", f"serviço concluído com data futura ({s.data})")

    # as 9 medidas têm de estar preenchidas (ausente não equivale a zero)
    em_falta = [m for m in MEDIDAS if s.medidas.get(m) is None]
    if em_falta:
        s.problema("MEDIDA_EM_FALTA", "medidas obrigatórias vazias: " + ", ".join(em_falta))

    numericas = all(s.medidas.get(m) not in (None, "INVALIDO") for m in MEDIDAS)
    if numericas:
        md = s.medidas
        negativos = [m for m in MEDIDAS if md[m] < 0]
        if negativos:
            s.problema("VALOR_NEGATIVO", "valores negativos em: " + ", ".join(negativos))
        if md["refeicoes_servidas"] > md["refeicoes_preparadas"]:
            s.problema("SERVIDAS_SUPERIOR_PREPARADAS",
                       f"servidas ({md['refeicoes_servidas']}) > preparadas ({md['refeicoes_preparadas']})")
        dif = md["massa_preparada_kg"] - (md["massa_servida_kg"] + md["sobra_aproveitada_kg"] + md["desperdicio_kg"])
        if abs(dif) > TOLERANCIA_BALANCO_KG:
            s.problema("BALANCO_MASSA", f"preparada - (servida + sobra + desperdício) = {dif} kg (tolerância 0,010 kg)")

    return "QUARENTENA" if s.problemas else "VALIDO"


# ---------------------------------------------------------------------------
# 5. UNICIDADE (unidade, data, período) após a harmonização das duas origens
# ---------------------------------------------------------------------------
def tratar_unicidade_servico(validos: list[Servico], rejeitados: list[dict]) -> list[Servico]:
    """
    Dois registos válidos (de qualquer origem) para a mesma unidade, data e período
    representam o mesmo serviço. Se o conteúdo for igual, mantém-se o de menor
    identificador; se for diferente, ambos vão para quarentena.
    """
    grupos: dict[tuple, list[Servico]] = defaultdict(list)
    for s in validos:
        grupos[(s.codigo_unidade, s.data, s.codigo_periodo)].append(s)
    resultado = []
    for chave, regs in grupos.items():
        if len(regs) == 1:
            resultado.append(regs[0])
            continue
        regs.sort(key=lambda r: (r.origem, r.id_servico))
        if len({r.conteudo_negocio() for r in regs}) == 1:
            resultado.append(regs[0])
            for r in regs[1:]:
                rejeitar(rejeitados, r, "DUPLICADO", "MESMO_SERVICO_OUTRO_ID",
                         f"Mesmo serviço que {regs[0].ref()} (unidade, data e período iguais, conteúdo idêntico)")
        else:
            for r in regs:
                rejeitar(rejeitados, r, "QUARENTENA", "SERVICO_DUPLICADO_CONTRADITORIO",
                         f"{len(regs)} registos diferentes para {chave[0]} {chave[1]} {chave[2]}")
    return resultado


# ---------------------------------------------------------------------------
# Registo dos rejeitados (em memória; gravado em ficheiro no fim da execução)
# ---------------------------------------------------------------------------
def rejeitar(rejeitados: list[dict], s: Servico, tipo: str, codigo: str, descricao: str) -> None:
    rejeitados.append({
        "codigo_origem": s.origem,
        "id_servico_origem": s.id_origem[:20],
        "tipo": tipo,
        "motivo_codigo": codigo,
        "motivo_descricao": descricao[:400],
        "registo_original": texto_json({**({"_linha": s.linha} if s.linha else {}), **s.original}),
    })


# ---------------------------------------------------------------------------
# Pipeline de transformação (sem base de dados de destino)
# ---------------------------------------------------------------------------
def transformar(cadastro, periodos, servicos_mysql, linhas_csv, data_referencia: date):
    unidade_por_id = {u["id_unidade"]: u for u in cadastro}
    unidades = {u["codigo_unidade"]: u for u in cadastro}
    periodo_por_id = {p["id_periodo"]: p for p in periodos}
    rejeitados: list[dict] = []

    todos = [harmonizar_mysql(r, unidade_por_id, periodo_por_id) for r in servicos_mysql]
    todos += [harmonizar_csv(r) for r in linhas_csv]

    unicos = tratar_duplicados_identidade(todos, rejeitados)

    validos = []
    for s in unicos:
        estado = validar(s, unidades, data_referencia)
        if estado == "VALIDO":
            validos.append(s)
        elif estado == "EXCLUIDO":
            rejeitar(rejeitados, s, "EXCLUIDO", f"ESTADO_{s.estado.upper()}",
                     f"Serviço {s.estado}: só entram serviços concluídos")
        else:
            codigo = s.problemas[0][0]
            rejeitar(rejeitados, s, "QUARENTENA", codigo, "; ".join(d for _, d in s.problemas))

    validos = tratar_unicidade_servico(validos, rejeitados)
    return validos, rejeitados


def resumo(lidos: dict, validos: list[Servico], rejeitados: list[dict]) -> dict:
    por_tipo = Counter(r["tipo"] for r in rejeitados)
    r = {
        "lidos_mysql": lidos[MYSQL], "lidos_csv": lidos[CSV_LOCAL],
        "validos": len(validos),
        "validos_mysql": sum(1 for s in validos if s.origem == MYSQL),
        "validos_csv": sum(1 for s in validos if s.origem == CSV_LOCAL),
        "excluidos_estado": por_tipo["EXCLUIDO"],
        "duplicados_eliminados": por_tipo["DUPLICADO"],
        "quarentena": por_tipo["QUARENTENA"],
    }
    total = r["validos"] + r["excluidos_estado"] + r["duplicados_eliminados"] + r["quarentena"]
    r["reconciliacao_ok"] = (total == r["lidos_mysql"] + r["lidos_csv"])
    return r


# ---------------------------------------------------------------------------
# 6. CARGA NO SQL SERVER
# ---------------------------------------------------------------------------
SQL_MERGE_PERIODO = """
MERGE dw.dim_periodo AS t
USING (SELECT CAST(? AS TINYINT) AS sk_periodo, CAST(? AS CHAR(3)) AS codigo_periodo,
              CAST(? AS NVARCHAR(20)) AS designacao, CAST(? AS TIME(0)) AS hora_inicio,
              CAST(? AS TIME(0)) AS hora_fim) AS s
   ON t.sk_periodo = s.sk_periodo
WHEN MATCHED AND (t.codigo_periodo <> s.codigo_periodo OR t.designacao <> s.designacao
                  OR t.hora_inicio <> s.hora_inicio OR t.hora_fim <> s.hora_fim) THEN
    UPDATE SET codigo_periodo = s.codigo_periodo, designacao = s.designacao,
               hora_inicio = s.hora_inicio, hora_fim = s.hora_fim
WHEN NOT MATCHED THEN
    INSERT (sk_periodo, codigo_periodo, designacao, hora_inicio, hora_fim)
    VALUES (s.sk_periodo, s.codigo_periodo, s.designacao, s.hora_inicio, s.hora_fim);
"""

COLUNAS_UNIDADE = ["codigo_unidade", "id_unidade_origem", "nome_unidade", "tipo_unidade_codigo",
                   "tipo_unidade_designacao", "campus_codigo", "campus_nome", "localizacao_codigo",
                   "municipio", "distrito", "pais_codigo", "latitude", "longitude",
                   "lugares_sentados", "data_abertura", "origem_prevista"]

# SCD Tipo 1: atributos alterados são sobrescritos; data_ultima_atualizacao regista a alteração
SQL_MERGE_UNIDADE = f"""
MERGE dw.dim_unidade AS t
USING (SELECT {", ".join(f"? AS {c}" for c in COLUNAS_UNIDADE)}) AS s
   ON t.codigo_unidade = s.codigo_unidade
WHEN MATCHED AND ({" OR ".join(f"t.{c} <> s.{c}" for c in COLUNAS_UNIDADE[1:])}) THEN
    UPDATE SET {", ".join(f"{c} = s.{c}" for c in COLUNAS_UNIDADE[1:])},
               data_ultima_atualizacao = SYSDATETIME()
WHEN NOT MATCHED THEN
    INSERT ({", ".join(COLUNAS_UNIDADE)}) VALUES ({", ".join(f"s.{c}" for c in COLUNAS_UNIDADE)})
OUTPUT $action;
"""

COLUNAS_FACTO = ["sk_tempo", "sk_calendario", "sk_unidade", "sk_periodo", "sk_origem", "id_servico_origem"] + MEDIDAS

SQL_CRIAR_TEMP = """
CREATE TABLE #fact_novo (
    sk_tempo INT NOT NULL, sk_calendario INT NOT NULL, sk_unidade INT NOT NULL, sk_periodo TINYINT NOT NULL, sk_origem TINYINT NOT NULL,
    id_servico_origem INT NOT NULL,
    refeicoes_previstas INT NOT NULL, refeicoes_preparadas INT NOT NULL, refeicoes_servidas INT NOT NULL,
    massa_preparada_kg DECIMAL(12,3) NOT NULL, massa_servida_kg DECIMAL(12,3) NOT NULL,
    sobra_aproveitada_kg DECIMAL(12,3) NOT NULL, desperdicio_kg DECIMAL(12,3) NOT NULL,
    receita_eur DECIMAL(12,2) NOT NULL, custo_direto_eur DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (sk_origem, id_servico_origem)
);
"""

# Carga incremental por identidade operacional (UK1). As origens são extrações completas:
#   - serviço novo                          -> INSERT
#   - serviço existente com valores novos   -> UPDATE (propagação de alterações na origem)
#   - serviço já carregado que deixou de ser válido/de existir na origem -> DELETE
#   - serviço existente sem alterações      -> não é tocado (reexecutar não duplica factos)
_ATRIBUTOS = ["sk_tempo", "sk_calendario", "sk_unidade", "sk_periodo"] + MEDIDAS
SQL_MERGE_FACTO = f"""
MERGE dw.fact_servico AS t
USING #fact_novo AS s
   ON t.sk_origem = s.sk_origem AND t.id_servico_origem = s.id_servico_origem
WHEN MATCHED AND ({" OR ".join(f"t.{c} <> s.{c}" for c in _ATRIBUTOS)}) THEN
    UPDATE SET {", ".join(f"{c} = s.{c}" for c in _ATRIBUTOS)}
WHEN NOT MATCHED BY TARGET THEN
    INSERT ({", ".join(COLUNAS_FACTO)}) VALUES ({", ".join(f"s.{c}" for c in COLUNAS_FACTO)})
WHEN NOT MATCHED BY SOURCE THEN
    DELETE
OUTPUT $action;
"""


def ligar_sqlserver(cfg):
    import pyodbc
    c = cfg["sqlserver"]
    partes = [f"DRIVER={{{c.get('driver', 'ODBC Driver 18 for SQL Server')}}}",
              f"SERVER={c['server']}", f"DATABASE={c.get('database', 'CampusAlimentarDM')}",
              f"Encrypt={c.get('encrypt', 'no')}", f"TrustServerCertificate={c.get('trust_server_certificate', 'yes')}"]
    if c.getboolean("trusted_connection", fallback=True):
        partes.append("Trusted_Connection=yes")
    else:
        partes += [f"UID={c['user']}", f"PWD={c['password']}"]
    conn = pyodbc.connect(";".join(partes), autocommit=False)
    return conn


def ligar_mysql(cfg):
    import pymysql
    c = cfg["mysql"]
    return pymysql.connect(host=c.get("host", "localhost"), port=c.getint("port", 3306),
                           user=c["user"], password=c["password"],
                           database=c.get("database", "campus_alimentar_db"), charset="utf8mb4")


def carregar(conn, cadastro, periodos, validos: list[Servico], r: dict) -> dict:
    """Carrega dimensões e factos numa única transação: ou tudo, ou nada."""
    cur = conn.cursor()
    try:
        # dim_periodo
        for p in periodos:
            cur.execute(SQL_MERGE_PERIODO, int(p["id_periodo"]), p["codigo"], p["designacao"],
                        para_hora(p["hora_inicio"]), para_hora(p["hora_fim"]))

        # dim_unidade (SCD 1)
        acoes_unid = Counter()
        for u in cadastro:
            valores = [u["codigo_unidade"], int(u["id_unidade"]), u["nome_unidade"], u["tipo_unidade_codigo"],
                       u["tipo_unidade_designacao"], u["campus_codigo"], u["campus_nome"], u["localizacao_codigo"],
                       u["municipio"], u["distrito"], u["pais_codigo"], para_decimal(u["latitude"]),
                       para_decimal(u["longitude"]), int(u["lugares_sentados"]), para_date(u["data_abertura"]),
                       u["origem_prevista"]]
            cur.execute(SQL_MERGE_UNIDADE, *valores)
            for (acao,) in cur.fetchall():
                acoes_unid[acao] += 1
        log.info("dim_unidade: %d inseridas, %d atualizadas (SCD 1)", acoes_unid["INSERT"], acoes_unid["UPDATE"])

        cur.execute("SELECT codigo_unidade, sk_unidade FROM dw.dim_unidade")
        sk_unidade = {cod: sk for cod, sk in cur.fetchall()}

        # dim_calendario_academico (criada pelo script SQL): cada data pertence a um período
        cur.execute("SELECT data_inicio, data_fim, sk_calendario FROM dw.dim_calendario_academico ORDER BY data_inicio")
        periodos_academicos = [(para_date(i), para_date(f), sk) for i, f, sk in cur.fetchall()]
        inicios = [i for i, _, _ in periodos_academicos]

        def sk_calendario(d: date) -> int:
            k = bisect_right(inicios, d) - 1
            if k < 0 or d > periodos_academicos[k][1]:
                raise RuntimeError(f"A data {d} não pertence a nenhum período de dw.dim_calendario_academico")
            return periodos_academicos[k][2]

        # factos: tabela temporária + MERGE
        cur.execute(SQL_CRIAR_TEMP)
        linhas = []
        for s in validos:
            linhas.append([s.data.year * 10000 + s.data.month * 100 + s.data.day,
                           sk_calendario(s.data),
                           sk_unidade[s.codigo_unidade],
                           1 if s.codigo_periodo == "ALM" else 2,
                           SK_ORIGEM[s.origem], s.id_servico]
                          + [s.medidas[m] for m in CONTAGENS]
                          + [s.medidas[m].quantize(Decimal("0.001")) for m in MASSAS]   # exato: no máximo 3 casas
                          + [s.medidas[m].quantize(Decimal("0.01")) for m in VALORES])  # exato: no máximo 2 casas
        # tipos explícitos: evita que o pyodbc deduza a precisão dos DECIMAL a partir da 1.ª linha
        import pyodbc
        cur.setinputsizes([(pyodbc.SQL_INTEGER, 0, 0)] * 3 + [(pyodbc.SQL_TINYINT, 0, 0)] * 2
                          + [(pyodbc.SQL_INTEGER, 0, 0)] * 4
                          + [(pyodbc.SQL_DECIMAL, 12, 3)] * 4 + [(pyodbc.SQL_DECIMAL, 12, 2)] * 2)
        cur.fast_executemany = True
        cur.executemany(f"INSERT INTO #fact_novo ({', '.join(COLUNAS_FACTO)}) "
                        f"VALUES ({', '.join('?' * len(COLUNAS_FACTO))})", linhas)
        cur.fast_executemany = False
        cur.execute(SQL_MERGE_FACTO)
        acoes = Counter(a for (a,) in cur.fetchall())
        cur.execute("DROP TABLE #fact_novo")
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    r.update(factos_inseridos=acoes["INSERT"], factos_atualizados=acoes["UPDATE"],
             factos_removidos=acoes["DELETE"],
             factos_inalterados=len(validos) - acoes["INSERT"] - acoes["UPDATE"])
    return r


# ---------------------------------------------------------------------------
# Relatórios locais
# ---------------------------------------------------------------------------
def escrever_relatorio_rejeitados(rejeitados: list[dict], pasta: Path) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / f"rejeitados_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["codigo_origem", "id_servico_origem", "tipo", "motivo_codigo",
                                          "motivo_descricao", "registo_original"], delimiter=";")
        w.writeheader()
        w.writerows(rejeitados)
    return caminho


CAMPOS_EXECUCAO = ["inicio", "fim", "estado", "lidos_mysql", "lidos_csv", "validos", "excluidos_estado",
                   "duplicados_eliminados", "quarentena", "factos_inseridos", "factos_atualizados",
                   "factos_removidos", "factos_inalterados", "reconciliacao_ok", "ficheiro_rejeitados", "erro"]


def registar_execucao(pasta: Path, dados: dict) -> Path:
    """Acrescenta uma linha a saida/execucoes.csv (cria o ficheiro com cabeçalho na 1.ª vez)."""
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / "execucoes.csv"
    novo = not caminho.exists()
    with open(caminho, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_EXECUCAO, delimiter=";", extrasaction="ignore")
        if novo:
            w.writeheader()
        w.writerow({c: dados.get(c, "") for c in CAMPOS_EXECUCAO})
    return caminho


def imprimir_resumo(r: dict, rejeitados: list[dict]) -> None:
    print("\n================ RESUMO DO ETL ================")
    print(f"Lidos            MySQL: {r['lidos_mysql']:>6}   CSV: {r['lidos_csv']:>6}")
    print(f"Válidos          MySQL: {r['validos_mysql']:>6}   CSV: {r['validos_csv']:>6}   total: {r['validos']}")
    print(f"Excluídos (cancelados/planeados): {r['excluidos_estado']}")
    print(f"Duplicados eliminados:            {r['duplicados_eliminados']}")
    print(f"Quarentena:                       {r['quarentena']}")
    print(f"Reconciliação lidos = válidos + excluídos + duplicados + quarentena: "
          f"{'OK' if r['reconciliacao_ok'] else 'FALHOU'}")
    if "factos_inseridos" in r:
        print(f"Factos  inseridos: {r['factos_inseridos']}  atualizados: {r['factos_atualizados']}  "
              f"removidos: {r['factos_removidos']}  inalterados: {r['factos_inalterados']}")
    print("\nMotivos (tipo / origem / motivo):")
    for (tipo, origem, motivo), n in sorted(Counter((x["tipo"], x["codigo_origem"], x["motivo_codigo"])
                                                     for x in rejeitados).items()):
        print(f"  {tipo:<10} {origem:<9} {motivo:<32} {n:>5}")
    print("===============================================\n")


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ETL Campus Alimentar -> CampusAlimentarDM")
    ap.add_argument("--config", default=str(Path(__file__).with_name("config.ini")))
    ap.add_argument("--dry-run", action="store_true", help="extrai e valida, sem escrever no SQL Server")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")

    cfg = configparser.ConfigParser()
    if not cfg.read(args.config, encoding="utf-8"):
        log.error("Ficheiro de configuração não encontrado: %s (copiar config.example.ini para config.ini)", args.config)
        return 1
    base = Path(args.config).resolve().parent
    caminho_csv = (base / cfg["csv"]["caminho"]).resolve()
    ref = cfg["etl"].get("data_referencia", "").strip() if cfg.has_section("etl") else ""
    data_referencia = datetime.strptime(ref, "%Y-%m-%d").date() if ref else date.today()

    saida = base / "saida"
    execucao = {"inicio": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "estado": "DRY_RUN" if args.dry_run else "FALHOU"}
    try:
        with ligar_mysql(cfg) as conn_mysql:
            cadastro, periodos, servicos_mysql = extrair_mysql(conn_mysql)
        linhas_csv = extrair_csv(caminho_csv)
        lidos = {MYSQL: len(servicos_mysql), CSV_LOCAL: len(linhas_csv)}

        validos, rejeitados = transformar(cadastro, periodos, servicos_mysql, linhas_csv, data_referencia)
        r = resumo(lidos, validos, rejeitados)
        execucao.update(r)
        execucao["ficheiro_rejeitados"] = escrever_relatorio_rejeitados(rejeitados, saida).name

        if not args.dry_run:
            conn_ss = ligar_sqlserver(cfg)
            try:
                r = carregar(conn_ss, cadastro, periodos, validos, r)
            finally:
                conn_ss.close()
            execucao.update(r)
            execucao["estado"] = "CONCLUIDA"
    except Exception as e:
        execucao["estado"] = "FALHOU"
        execucao["erro"] = f"{type(e).__name__}: {e}"[:300]
        raise
    finally:
        execucao["fim"] = f"{datetime.now():%Y-%m-%d %H:%M:%S}"
        registar_execucao(saida, execucao)

    imprimir_resumo(r, rejeitados)
    log.info("Registo da execução: %s | rejeitados: %s", saida / "execucoes.csv", saida / execucao["ficheiro_rejeitados"])
    return 0 if r["reconciliacao_ok"] else 2


if __name__ == "__main__":
    sys.exit(main())

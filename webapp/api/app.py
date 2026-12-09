"""
API web - Campus Alimentar UPCoimbra (SI2 2026/2027, Modalidade B)

A API é a única peça que fala com o SQL Server. As páginas (pasta ../static)
pedem dados à API em JSON e nunca veem credenciais nem SQL.

Segurança (enunciado, secção 7):
  - liga com o login campus_leitura, que só tem SELECT no esquema dw;
  - credenciais apenas em config.ini, no servidor (não entregue; ver config.example.ini);
  - todos os filtros são validados (formato + lista de valores existentes);
  - todas as consultas são parametrizadas ('?'): o valor de um filtro nunca é
    colado no texto SQL, por isso não há SQL injection;
  - nomes de colunas para agrupar vêm de uma lista fixa no código, nunca do pedido.

Indicadores: rácios calculados SEMPRE a partir dos totais filtrados, com
NULLIF(denominador, 0) -> null = "não aplicável" (iguais a sql/02_consultas_referencia.sql).

Executar (na pasta webapp/api):
    pip install -r requirements.txt
    copy config.example.ini config.ini      (e preencher)
    python app.py                           -> http://localhost:8000
"""
from __future__ import annotations

import configparser
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

PASTA = Path(__file__).resolve().parent
CFG = configparser.ConfigParser()
CFG.read(PASTA / "config.ini", encoding="utf-8")

# ---------------------------------------------------------------------------
# Ligação à base de dados
# ---------------------------------------------------------------------------
MOTOR = CFG.get("app", "motor", fallback="sqlserver")   # sqlserver | sqlite (sqlite só para testes sem SQL Server)


def ligar():
    if MOTOR == "sqlite":
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("ATTACH DATABASE ? AS dw", (CFG.get("sqlite", "caminho"),))
        return conn
    import pyodbc
    c = CFG["sqlserver"]
    partes = [f"DRIVER={{{c.get('driver', 'ODBC Driver 17 for SQL Server')}}}",
              f"SERVER={c['server']}", f"DATABASE={c.get('database', 'CampusAlimentarDM')}",
              *(["Trusted_Connection=yes"] if c.getboolean("trusted_connection", fallback=False)
                else [f"UID={c['user']}", f"PWD={c['password']}"]),
              f"Encrypt={c.get('encrypt', 'no')}", f"TrustServerCertificate={c.get('trust_server_certificate', 'yes')}",
              "ApplicationIntent=ReadOnly"]
    return pyodbc.connect(";".join(partes), autocommit=True, timeout=10)


def consultar(sql: str, params: list | tuple = ()) -> list[dict]:
    conn = ligar()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        nomes = [d[0] for d in cur.description]
        return [{n: _json(v) for n, v in zip(nomes, linha)} for linha in cur.fetchall()]
    finally:
        conn.close()


def _json(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, date):
        return v.isoformat()
    return v


# ---------------------------------------------------------------------------
# Indicadores (os 7 obrigatórios + complementares)
# ---------------------------------------------------------------------------
SQL_INDICADORES = """
    COUNT(*)                                                                          AS servicos,
    SUM(f.refeicoes_servidas)                                                         AS refeicoes_servidas,
    SUM(f.desperdicio_kg)                                                             AS desperdicio_kg,
    100.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.massa_preparada_kg), 0)              AS taxa_desperdicio_pct,
    SUM(f.custo_direto_eur) / NULLIF(SUM(f.refeicoes_servidas), 0)                    AS custo_por_refeicao_eur,
    SUM(f.receita_eur)                                                                AS receita_eur,
    100.0 * (SUM(f.refeicoes_servidas) - SUM(f.refeicoes_previstas))
          / NULLIF(SUM(f.refeicoes_previstas), 0)                                     AS desvio_previsao_pct,
    100.0 * SUM(f.sobra_aproveitada_kg)
          / NULLIF(SUM(f.sobra_aproveitada_kg) + SUM(f.desperdicio_kg), 0)            AS aproveitamento_excedentes_pct,
    100.0 * SUM(f.erro_abs_previsao) / NULLIF(SUM(f.refeicoes_previstas), 0)          AS erro_abs_previsao_pct,
    1000.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.refeicoes_servidas), 0)             AS desperdicio_por_refeicao_g,
    SUM(f.refeicoes_previstas)                                                        AS refeicoes_previstas,
    SUM(f.massa_preparada_kg)                                                         AS massa_preparada_kg,
    SUM(f.sobra_aproveitada_kg)                                                       AS sobra_aproveitada_kg,
    SUM(f.custo_direto_eur)                                                           AS custo_direto_eur
"""

SQL_JUNCOES = """
FROM dw.fact_servico f
JOIN dw.dim_tempo t                ON t.sk_tempo      = f.sk_tempo
JOIN dw.dim_calendario_academico c ON c.sk_calendario = f.sk_calendario
JOIN dw.dim_unidade u              ON u.sk_unidade    = f.sk_unidade
JOIN dw.dim_periodo p              ON p.sk_periodo    = f.sk_periodo
JOIN dw.dim_origem o               ON o.sk_origem     = f.sk_origem
"""

# Agrupamentos permitidos: (expressão da chave, expressão do rótulo, expressão de ordenação).
# Lista FIXA: o pedido só escolhe o nome; o SQL vem daqui.
DIMENSOES = {
    "unidade":        ("u.codigo_unidade", "u.nome_unidade", "u.codigo_unidade"),
    "tipologia":      ("u.tipo_unidade_codigo", "u.tipo_unidade_designacao", "u.tipo_unidade_codigo"),
    "campus":         ("u.campus_codigo", "u.campus_nome", "u.campus_codigo"),
    "periodo":        ("p.codigo_periodo", "p.designacao", "p.codigo_periodo"),
    "origem":         ("o.codigo_origem", "o.descricao", "o.codigo_origem"),
    "fase_academica": ("c.tipo_periodo", "c.tipo_periodo", "c.tipo_periodo"),
    "periodo_academico": ("c.codigo_periodo_academico", "c.designacao", "MIN(c.ordem)"),
    "ano_letivo":     ("c.ano_letivo", "c.ano_letivo", "c.ano_letivo"),
    "estacao":        ("t.estacao", "t.estacao", "MIN(t.estacao_ordem)"),
    "dia_semana":     ("t.dia_semana_nome", "t.dia_semana_nome", "MIN(t.dia_semana_num)"),
}
GRANULARIDADES = {
    "dia":      ("t.data_completa", "t.data_completa"),
    "mes":      ("t.ano_mes", "t.ano_mes"),
    "semestre": ("t.semestre_ano", "t.semestre_ano"),
    "ano":      ("t.ano", "t.ano"),
    "ano_letivo": ("c.ano_letivo", "c.ano_letivo"),
}

# ---------------------------------------------------------------------------
# Validação dos filtros
# ---------------------------------------------------------------------------
RE_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VALORES: dict[str, set] = {}   # valores existentes no data mart (carregados no arranque)


def carregar_valores_validos() -> None:
    VALORES["campus"] = {r["v"] for r in consultar("SELECT DISTINCT campus_codigo AS v FROM dw.dim_unidade")}
    VALORES["unidade"] = {r["v"] for r in consultar("SELECT codigo_unidade AS v FROM dw.dim_unidade")}
    VALORES["tipologia"] = {r["v"] for r in consultar("SELECT DISTINCT tipo_unidade_codigo AS v FROM dw.dim_unidade")}
    VALORES["periodo"] = {r["v"] for r in consultar("SELECT codigo_periodo AS v FROM dw.dim_periodo")}
    VALORES["origem"] = {r["v"] for r in consultar("SELECT codigo_origem AS v FROM dw.dim_origem")}
    VALORES["ano_letivo"] = {r["v"] for r in consultar("SELECT DISTINCT ano_letivo AS v FROM dw.dim_calendario_academico")}
    VALORES["fase"] = {r["v"] for r in consultar("SELECT DISTINCT tipo_periodo AS v FROM dw.dim_calendario_academico")}


def _erro(campo: str, msg: str):
    raise HTTPException(status_code=422, detail={"campo": campo, "erro": msg})


def _data(campo: str, v: str | None) -> str | None:
    if v is None:
        return None
    if not RE_DATA.match(v):
        _erro(campo, "formato esperado AAAA-MM-DD")
    try:
        date.fromisoformat(v)
    except ValueError:
        _erro(campo, "data inexistente")
    return v


def _inteiro(campo: str, v: str, minimo: int, maximo: int) -> int:
    if not re.fullmatch(r"\d{1,4}", v) or not minimo <= int(v) <= maximo:
        _erro(campo, f"inteiro entre {minimo} e {maximo}")
    return int(v)


def construir_filtros(q: dict) -> tuple[str, list, dict]:
    """Devolve (cláusula WHERE com '?', parâmetros, filtros aplicados)."""
    cond, params, aplicados = [], [], {}

    def add(sql, valor, nome):
        cond.append(sql)
        params.append(valor)
        aplicados[nome] = valor

    if q.get("data_inicio"):
        add("t.data_completa >= ?", _data("data_inicio", q["data_inicio"]), "data_inicio")
    if q.get("data_fim"):
        add("t.data_completa <= ?", _data("data_fim", q["data_fim"]), "data_fim")
    if q.get("data"):
        add("t.data_completa = ?", _data("data", q["data"]), "data")
    if q.get("ano") is not None:
        add("t.ano = ?", _inteiro("ano", q["ano"], 2000, 2100), "ano")
    if q.get("semestre") is not None:
        add("t.semestre = ?", _inteiro("semestre", q["semestre"], 1, 2), "semestre")
    if q.get("mes") is not None:
        add("t.mes_numero = ?", _inteiro("mes", q["mes"], 1, 12), "mes")
    for nome, coluna in (("campus", "u.campus_codigo"), ("unidade", "u.codigo_unidade"),
                         ("tipologia", "u.tipo_unidade_codigo"), ("periodo", "p.codigo_periodo"),
                         ("origem", "o.codigo_origem"), ("ano_letivo", "c.ano_letivo"),
                         ("fase", "c.tipo_periodo")):
        v = q.get(nome)
        if v is not None:
            if v not in VALORES.get(nome, set()):
                _erro(nome, f"valor desconhecido; permitidos: {sorted(VALORES.get(nome, []))}")
            add(f"{coluna} = ?", v, nome)
    where = ("WHERE " + " AND ".join(cond)) if cond else ""
    return where, params, aplicados


# ---------------------------------------------------------------------------
# Aplicação
# ---------------------------------------------------------------------------
@asynccontextmanager
async def ciclo_de_vida(app_):
    carregar_valores_validos()
    yield


app = FastAPI(title="API Campus Alimentar UPCoimbra", version="1.0", lifespan=ciclo_de_vida,
              description="Indicadores de refeições e desperdício a partir do data mart CampusAlimentarDM (só leitura).")


@app.exception_handler(Exception)
def _erro_generico(request: Request, exc: Exception):
    # nunca devolver detalhes internos (SQL, credenciais) ao browser
    return JSONResponse(status_code=500, content={"erro": "erro interno ao consultar o data mart"})


class Filtros:
    """Filtros comuns a todos os endpoints de dados (query string). Todos opcionais."""

    def __init__(self,
                 data_inicio: str | None = Query(None, description="AAAA-MM-DD (inclusive)"),
                 data_fim: str | None = Query(None, description="AAAA-MM-DD (inclusive)"),
                 data: str | None = Query(None, description="um único dia, AAAA-MM-DD"),
                 ano: str | None = Query(None, description="ano civil, ex.: 2025"),
                 semestre: str | None = Query(None, description="1 (jan-jun) ou 2 (jul-dez)"),
                 mes: str | None = Query(None, description="1 a 12"),
                 campus: str | None = Query(None, description="código do campus (ver /api/filtros)"),
                 unidade: str | None = Query(None, description="código da unidade, ex.: U001"),
                 tipologia: str | None = Query(None, description="CENTRAL, REFEITORIO ou RESIDENCIA"),
                 periodo: str | None = Query(None, description="ALM ou JAN"),
                 origem: str | None = Query(None, description="MYSQL ou CSV_LOCAL"),
                 ano_letivo: str | None = Query(None, description="ex.: 2025/26"),
                 fase: str | None = Query(None, description="Aulas, Exames ou Férias")):
        # um filtro vazio (?ano=) é tratado como não aplicado
        self.valores = {k: (None if v is None or str(v).strip() == "" else str(v).strip()) for k, v in dict(data_inicio=data_inicio, data_fim=data_fim, data=data, ano=ano, semestre=semestre,
                            mes=mes, campus=campus, unidade=unidade, tipologia=tipologia, periodo=periodo,
                            origem=origem, ano_letivo=ano_letivo, fase=fase).items()}


@app.get("/api/saude")
def saude():
    n = consultar("SELECT COUNT(*) AS factos FROM dw.fact_servico")[0]["factos"]
    return {"estado": "ok", "factos": n}


@app.get("/api/filtros")
def filtros():
    """Valores possíveis de cada filtro, para preencher as listas das páginas."""
    return {
        "datas": consultar(f"SELECT MIN(t.data_completa) AS minima, MAX(t.data_completa) AS maxima {SQL_JUNCOES}")[0],
        "anos": [r["ano"] for r in consultar(f"SELECT DISTINCT t.ano AS ano {SQL_JUNCOES} ORDER BY ano")],
        "semestres": [{"valor": 1, "rotulo": "1.º semestre (jan-jun)"}, {"valor": 2, "rotulo": "2.º semestre (jul-dez)"}],
        "meses": consultar("SELECT DISTINCT mes_numero AS valor, mes_nome AS rotulo FROM dw.dim_tempo ORDER BY valor"),
        "campus": consultar("SELECT DISTINCT campus_codigo AS valor, campus_nome AS rotulo FROM dw.dim_unidade ORDER BY valor"),
        "unidades": consultar("""SELECT codigo_unidade AS valor, nome_unidade AS rotulo, tipo_unidade_codigo AS tipologia,
                                        campus_codigo AS campus, origem_prevista AS origem, lugares_sentados
                                 FROM dw.dim_unidade ORDER BY codigo_unidade"""),
        "tipologias": consultar("SELECT DISTINCT tipo_unidade_codigo AS valor, tipo_unidade_designacao AS rotulo FROM dw.dim_unidade ORDER BY valor"),
        "periodos": consultar("SELECT codigo_periodo AS valor, designacao AS rotulo FROM dw.dim_periodo ORDER BY sk_periodo"),
        "origens": consultar("SELECT codigo_origem AS valor, descricao AS rotulo FROM dw.dim_origem ORDER BY sk_origem"),
        "anos_letivos": [r["v"] for r in consultar(f"SELECT DISTINCT c.ano_letivo AS v {SQL_JUNCOES} ORDER BY v")],
        "fases": ["Aulas", "Exames", "Férias"],
        "dimensoes_comparacao": list(DIMENSOES),
        "granularidades": list(GRANULARIDADES),
    }


@app.get("/api/indicadores")
def indicadores(f: Filtros = Depends()):
    """Os 7 indicadores (e complementares) para os filtros pedidos."""
    where, params, aplicados = construir_filtros(f.valores)
    linha = consultar(f"SELECT {SQL_INDICADORES} {SQL_JUNCOES} {where}", params)[0]
    return {"filtros": aplicados, "indicadores": linha}


@app.get("/api/evolucao")
def evolucao(granularidade: str = Query("mes", description="dia, mes, semestre, ano ou ano_letivo"),
             f: Filtros = Depends()):
    """Indicadores por período de tempo (o mesmo mês em anos diferentes fica separado)."""
    if granularidade not in GRANULARIDADES:
        _erro("granularidade", f"valores permitidos: {list(GRANULARIDADES)}")
    where, params, aplicados = construir_filtros(f.valores)
    chave, ordem = GRANULARIDADES[granularidade]
    series = consultar(f"SELECT {chave} AS periodo, {SQL_INDICADORES} {SQL_JUNCOES} {where} "
                       f"GROUP BY {chave} ORDER BY {ordem}", params)
    return {"granularidade": granularidade, "filtros": aplicados, "series": series}


@app.get("/api/comparacao")
def comparacao(dimensao: str = Query("unidade", description=", ".join(DIMENSOES)), f: Filtros = Depends()):
    """Indicadores por grupo (unidade, tipologia, campus, período, origem, fase académica, ...)."""
    if dimensao not in DIMENSOES:
        _erro("dimensao", f"valores permitidos: {list(DIMENSOES)}")
    where, params, aplicados = construir_filtros(f.valores)
    chave, rotulo, ordem = DIMENSOES[dimensao]
    extra = ", MIN(u.tipo_unidade_codigo) AS tipologia, MIN(u.campus_codigo) AS campus" if dimensao == "unidade" else ""
    grupos = consultar(f"SELECT {chave} AS chave, MIN({rotulo}) AS rotulo{extra}, {SQL_INDICADORES} {SQL_JUNCOES} {where} "
                       f"GROUP BY {chave} ORDER BY {ordem}", params)
    return {"dimensao": dimensao, "filtros": aplicados, "grupos": grupos}


# páginas web (HTML/JS/CSS) servidas pela mesma aplicação: mesmo endereço, sem CORS
PASTA_STATIC = PASTA.parent / "static"
if PASTA_STATIC.exists():
    app.mount("/", StaticFiles(directory=PASTA_STATIC, html=True), name="paginas")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=CFG.get("app", "host", fallback="127.0.0.1"), port=CFG.getint("app", "port", fallback=8000))

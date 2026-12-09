# Contrato da API – Campus Alimentar UPCoimbra

A API corre em `http://localhost:8000` (`python app.py`, na pasta `webapp/api`). As páginas ficam em `webapp/static/` e são servidas pela mesma aplicação, por isso fazem os pedidos com caminhos relativos (`fetch('/api/indicadores?ano=2025')`) e não precisam de CORS. A documentação interativa de todos os endpoints está em `http://localhost:8000/docs`.

Todas as respostas são JSON. Os números vêm com a precisão total; **a página arredonda só na apresentação**. Um indicador `null` significa **"não aplicável"** (denominador 0) e deve aparecer como "n/a", nunca como 0.

## Filtros (query string, todos opcionais, combináveis)

Os mesmos filtros servem `/api/indicadores`, `/api/evolucao` e `/api/comparacao`. Um filtro omitido ou vazio (`?ano=`) não é aplicado. A página pode enviar sempre todos os filtros, vazios incluídos; a API devolve em `filtros` os que aplicou de facto.

| Parâmetro | Tipo / valores | Exemplo |
|---|---|---|
| `data_inicio`, `data_fim` | data AAAA-MM-DD (inclusive) | `data_inicio=2025-01-01&data_fim=2025-03-31` |
| `data` | um único dia AAAA-MM-DD | `data=2025-05-14` |
| `ano` | inteiro (ver `anos` em /api/filtros) | `ano=2025` |
| `semestre` | 1 (jan–jun) ou 2 (jul–dez) | `semestre=1` |
| `mes` | 1 a 12 | `mes=3` |
| `campus` | código (ver `campus`) | `campus=C001` |
| `unidade` | código U001…U016 | `unidade=U016` |
| `tipologia` | CENTRAL, REFEITORIO, RESIDENCIA | `tipologia=CENTRAL` |
| `periodo` | ALM, JAN | `periodo=ALM` |
| `origem` | MYSQL, CSV_LOCAL | `origem=CSV_LOCAL` |
| `ano_letivo` | ex.: 2025/26 (ver `anos_letivos`) | `ano_letivo=2025%2F26` |
| `fase` | Aulas, Exames, Férias | `fase=Exames` |

Um filtro inválido devolve **HTTP 422** com `{"detail": {"campo": "...", "erro": "..."}}`. A página deve mostrar a mensagem.

## Nomes dos indicadores (iguais em todos os endpoints)

| Campo JSON | Indicador | Unidade | Formato sugerido |
|---|---|---|---|
| `refeicoes_servidas` | 1. Refeições servidas | refeições | 9 030 437 |
| `desperdicio_kg` | 2. Desperdício | kg | 302 300,7 kg |
| `taxa_desperdicio_pct` | 3. Taxa de desperdício | % | 5,50 % |
| `custo_por_refeicao_eur` | 4. Custo direto por refeição servida | EUR | 2,54 € |
| `receita_eur` | 5. Receita | EUR | 30 529 379,90 € |
| `desvio_previsao_pct` | 6. Desvio percentual da previsão (< 0 = previu-se a mais) | % | −3,22 % |
| `aproveitamento_excedentes_pct` | 7. Taxa de aproveitamento de excedentes | % | 42,90 % |
| `erro_abs_previsao_pct` | Erro absoluto de previsão (complementar) | % | 8,12 % |
| `desperdicio_por_refeicao_g` | Desperdício por refeição servida (complementar) | g | 33,5 g |
| `servicos`, `refeicoes_previstas`, `massa_preparada_kg`, `sobra_aproveitada_kg`, `custo_direto_eur` | totais auxiliares | – | – |

## GET /api/filtros
Os valores possíveis de cada filtro, para preencher as listas. Exemplo (encurtado):
```json
{
  "datas": {
    "minima": "2023-01-01",
    "maxima": "2026-09-30"
  },
  "anos": [
    2023,
    2024,
    2025,
    2026
  ],
  "semestres": [
    {
      "valor": 1,
      "rotulo": "1.º semestre (jan-jun)"
    },
    {
      "valor": 2,
      "rotulo": "2.º semestre (jul-dez)"
    }
  ],
  "meses": [
    {
      "valor": 1,
      "rotulo": "janeiro"
    },
    {
      "valor": 2,
      "rotulo": "fevereiro"
    },
    "..."
  ],
  "campus": [
    {
      "valor": "C001",
      "rotulo": "Campus Minho"
    },
    {
      "valor": "C002",
      "rotulo": "Campus Douro"
    },
    {
      "valor": "C003",
      "rotulo": "Campus Ria"
    },
    {
      "valor": "C004",
      "rotulo": "Campus Mondego"
    },
    {
      "valor": "C005",
      "rotulo": "Campus Pinhal"
    },
    {
      "valor": "C006",
      "rotulo": "Campus Tejo"
    },
    {
      "valor": "C007",
      "rotulo": "Campus Alentejo"
    },
    {
      "valor": "C008",
      "rotulo": "Campus Ria Formosa"
    }
  ],
  "unidades": [
    {
      "valor": "U001",
      "rotulo": "Cantina Minho",
      "tipologia": "CENTRAL",
      "campus": "C001",
      "origem": "MYSQL",
      "lugares_sentados": 300
    },
    {
      "valor": "U002",
      "rotulo": "Refeitório Minho",
      "tipologia": "REFEITORIO",
      "campus": "C001",
      "origem": "MYSQL",
      "lugares_sentados": 125
    },
    "..."
  ],
  "tipologias": [
    {
      "valor": "CENTRAL",
      "rotulo": "Cantina central"
    },
    {
      "valor": "REFEITORIO",
      "rotulo": "Refeitório de polo"
    },
    {
      "valor": "RESIDENCIA",
      "rotulo": "Unidade de residência"
    }
  ],
  "periodos": [
    {
      "valor": "ALM",
      "rotulo": "Almoço"
    },
    {
      "valor": "JAN",
      "rotulo": "Jantar"
    }
  ],
  "origens": [
    {
      "valor": "MYSQL",
      "rotulo": "Unidades ligadas ao sistema central"
    },
    {
      "valor": "CSV_LOCAL",
      "rotulo": "Unidade com registo local (exportação CSV)"
    }
  ],
  "anos_letivos": [
    "2022/23",
    "2023/24",
    "2024/25",
    "2025/26",
    "2026/27"
  ],
  "fases": [
    "Aulas",
    "Exames",
    "Férias"
  ],
  "dimensoes_comparacao": [
    "unidade",
    "tipologia",
    "campus",
    "periodo",
    "origem",
    "fase_academica",
    "periodo_academico",
    "ano_letivo",
    "estacao",
    "dia_semana"
  ],
  "granularidades": [
    "dia",
    "mes",
    "semestre",
    "ano",
    "ano_letivo"
  ]
}
```

## GET /api/indicadores?…filtros
Os indicadores para os filtros pedidos. Exemplo com `?ano=2025&periodo=ALM`:
```json
{
  "filtros": {
    "ano": 2025,
    "periodo": "ALM"
  },
  "indicadores": {
    "servicos": 4153,
    "refeicoes_servidas": 1563617,
    "desperdicio_kg": 46733.863,
    "taxa_desperdicio_pct": 4.942689,
    "custo_por_refeicao_eur": 2.635459,
    "receita_eur": 5417855.29,
    "desvio_previsao_pct": -3.537416,
    "aproveitamento_excedentes_pct": 45.717239,
    "erro_abs_previsao_pct": 7.863256,
    "desperdicio_por_refeicao_g": 29.888306,
    "refeicoes_previstas": 1620957,
    "massa_preparada_kg": 945514.912,
    "sobra_aproveitada_kg": 39359.515,
    "custo_direto_eur": 4120848.38
  }
}
```

## GET /api/evolucao?granularidade=…&…filtros
Série temporal. `granularidade` = `dia`, `mes` (defeito), `semestre`, `ano` ou `ano_letivo`. Cada elemento de `series` tem `periodo` (ex.: `"2025-03"`, `"2025-S1"`, `2025`, `"2025/26"`) e todos os indicadores, já ordenados. Exemplo com `?granularidade=ano` (encurtado):
```json
{
  "granularidade": "ano",
  "filtros": {},
  "series": [
    {
      "periodo": 2023,
      "servicos": 7211,
      "refeicoes_servidas": 2351343,
      "desperdicio_kg": 84998.673,
      "taxa_desperdicio_pct": 5.9265,
      "custo_por_refeicao_eur": 2.2752,
      "receita_eur": 7450555.01,
      "desvio_previsao_pct": -2.7426,
      "aproveitamento_excedentes_pct": 40.4331,
      "erro_abs_previsao_pct": 8.3009,
      "desperdicio_por_refeicao_g": 36.149,
      "refeicoes_previstas": 2417649,
      "massa_preparada_kg": 1434222.809,
      "sobra_aproveitada_kg": 57695.74,
      "custo_direto_eur": 5349690.1
    },
    {
      "periodo": 2024,
      "servicos": 7289,
      "refeicoes_servidas": 2401009,
      "desperdicio_kg": 89036.842,
      "taxa_desperdicio_pct": 6.0506,
      "custo_por_refeicao_eur": 2.4757,
      "receita_eur": 7968338.66,
      "desvio_previsao_pct": -2.9958,
      "aproveitamento_excedentes_pct": 40.6712,
      "erro_abs_previsao_pct": 8.3961,
      "desperdicio_por_refeicao_g": 37.0831,
      "refeicoes_previstas": 2475161,
      "massa_preparada_kg": 1471530.559,
      "sobra_aproveitada_kg": 61036.83,
      "custo_direto_eur": 5944113.21
    },
    "..."
  ]
}
```

## GET /api/comparacao?dimensao=…&…filtros
Indicadores por grupo. `dimensao` = `unidade`, `tipologia`, `campus`, `periodo`, `origem`, `fase_academica`, `periodo_academico`, `ano_letivo`, `estacao`, `dia_semana`. Cada grupo tem `chave`, `rotulo` e os indicadores; com `dimensao=unidade` traz também `tipologia` e `campus`. Exemplo com `?dimensao=tipologia` (encurtado):
```json
{
  "dimensao": "tipologia",
  "filtros": {},
  "grupos": [
    {
      "chave": "CENTRAL",
      "rotulo": "Cantina central",
      "servicos": 13639,
      "refeicoes_servidas": 6203745,
      "desperdicio_kg": 208333.372,
      "taxa_desperdicio_pct": 5.5188,
      "custo_por_refeicao_eur": 2.5352,
      "receita_eur": 20846792.4,
      "desvio_previsao_pct": -3.2349,
      "aproveitamento_excedentes_pct": 42.934,
      "erro_abs_previsao_pct": 8.1436,
      "desperdicio_por_refeicao_g": 33.5819,
      "refeicoes_previstas": 6411140,
      "massa_preparada_kg": 3774947.469,
      "sobra_aproveitada_kg": 156741.009,
      "custo_direto_eur": 15727526.51
    },
    "..."
  ]
}
```

## GET /api/saude
`{"estado": "ok", "factos": 27441}`: serve para confirmar que a API está ligada ao data mart.

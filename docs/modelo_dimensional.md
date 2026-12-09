# Modelo dimensional – CampusAlimentarDM

Data mart em estrela, em SQL Server, para a gestão de refeições e desperdício alimentar da Campus Alimentar UPCoimbra.
Script de criação: `sql/01_criar_datamart.sql`. Diagrama: `docs/modelo_estrela.png`.

Convenções de nomes: `sk_*` = chave substituta do data mart; `id_*` = identificador operacional vindo da origem. Esquema `dw` = estrela (lida pela API da web app). A base de dados contém **apenas** as 6 tabelas da estrela (5 dimensões + 1 tabela de factos).

## 1. Problema, decisor e indicadores que o modelo serve

**Decisor:** Coordenador(a) de Planeamento de Produção e Sustentabilidade Alimentar.
**Decisão:** ajustar os volumes de confeção por unidade, tipologia (CENTRAL, REFEITORIO, RESIDENCIA), período (ALM/JAN) e época do ano, e dar prioridade a ações de redução de desperdício e encaminhamento de sobras nas unidades com pior eficiência relativa.

**Pergunta de negócio principal:**
> Em que unidades, tipologias, períodos de serviço e épocas do ano os desvios no planeamento da confeção mais contribuem para o desperdício alimentar, e onde existe maior margem para reduzir perdas e aproveitar excedentes?

| Elemento da pergunta | Onde está no modelo |
|---|---|
| Unidade | `dim_unidade.codigo_unidade`, `nome_unidade` |
| Tipologia | `dim_unidade.tipo_unidade_codigo`, `tipo_unidade_designacao` |
| Período de serviço | `dim_periodo.codigo_periodo` |
| Época do ano | `dim_calendario_academico.tipo_periodo` (aulas, exames, férias) e `designacao`; `dim_tempo.estacao` |
| Desvio de planeamento | `fact_servico.refeicoes_previstas`, `refeicoes_servidas` |
| Desperdício e excedentes | `fact_servico.desperdicio_kg`, `sobra_aproveitada_kg`, `massa_preparada_kg` |
| Origem (integração) | `dim_origem.codigo_origem` |

**Indicadores adicionais** (calculados na consulta SQL da API a partir dos totais filtrados, nunca pela média de rácios):

| Indicador | Fórmula | Unidade | Nulo quando |
|---|---|---|---|
| Desvio percentual da previsão | 100 × (Σ refeicoes_servidas − Σ refeicoes_previstas) / Σ refeicoes_previstas | % (negativo = previu-se a mais) | Σ previstas = 0 |
| Taxa de aproveitamento de excedentes | 100 × Σ sobra_aproveitada_kg / (Σ sobra_aproveitada_kg + Σ desperdicio_kg) | % | não há excedentes (denominador = 0) |

Filtros obrigatórios (enunciado, secção 4): data (ano, semestre, mês, dia), campus, unidade, período e origem. A análise por tipologia e por época do ano foi acrescentada por causa da pergunta de negócio.

## 2. Granularidade

**Um registo de `fact_servico` = um serviço concluído e válido**, isto é, uma unidade, numa data, num período (almoço ou jantar), independentemente da origem.

Consequências:
- Serviços cancelados, planeados ou inválidos não entram na tabela de factos. Ficam registados nos ficheiros do ETL (ver 4.10).
- Todas as medidas guardadas são aditivas. Os rácios (taxa de desperdício, custo por refeição, desvio da previsão, aproveitamento) **não são guardados**: calculam-se a partir dos totais filtrados, como o enunciado exige.

## 3. Dimensões e porquê

| Dimensão | Responde a | Porquê existe |
|---|---|---|
| `dim_tempo` | "Quando?" – evolução por ano, semestre, mês, dia e época do ano | O enunciado exige ano, semestre, mês e dia, com os meses ordenados (`mes_numero`) e o mesmo mês distinguido em anos diferentes (`ano_mes` = "2026-03"). A `estacao` responde à "época do ano" da pergunta de negócio. O dia da semana permite comparar dias úteis e fins de semana: as residências servem ao fim de semana e as cantinas centrais não. |
| `dim_unidade` | "Onde?" – unidade, tipologia, campus, município | Filtros obrigatórios por campus e unidade. A tipologia faz parte da pergunta de negócio e permite comparar cada unidade com a média da sua tipologia. Os lugares sentados ajudam a interpretar diferenças de volume. |
| `dim_calendario_academico` | "Em que fase do ano letivo?" – aulas, exames, férias; ano letivo | Sugestão do docente. A procura de uma cantina universitária depende do calendário académico, que não coincide com o ano civil (o ano letivo 2025/26 vai de setembro de 2025 a agosto de 2026). Responde à "época do ano" da pergunta de negócio de forma mais relevante do que a estação. |
| `dim_periodo` | "Almoço ou jantar?" | Filtro obrigatório. A decisão de quanto confecionar é tomada por período. |
| `dim_origem` | "De que sistema veio?" | O enunciado exige distinguir MYSQL e CSV_LOCAL para conferir a integração e interpretar a cobertura. |

## 4. Decisões de modelação (para justificar no relatório e na defesa)

**4.1 Estrela, não floco de neve.** No MySQL o cadastro está normalizado: unidade → tipo_unidade, unidade → campus → localizacao. No data mart estes dados foram **desnormalizados em `dim_unidade`**. São apenas 16 registos, por isso a redundância é irrelevante. Assim, a API tem uma única junção para filtrar por unidade, tipologia, campus ou município. O modelo operacional não foi copiado.

**4.2 Chaves substitutas vs. identificadores operacionais.**
- `dim_unidade.sk_unidade` é IDENTITY. O `id_unidade` e o `codigo` do MySQL ficam guardados como atributos (`id_unidade_origem`, `codigo_unidade`), ambos com UNIQUE. Assim o data mart não depende das chaves do sistema operacional.
- `dim_tempo.sk_tempo` usa o formato AAAAMMDD (ex.: 20260317): é legível, ordenável e estável, a convenção habitual para dimensões de data.
- `sk_periodo` e `sk_origem` são pequenos inteiros fixos (1, 2), porque os domínios são fechados e estáveis.

**4.3 Identidade operacional (UK1).** `fact_servico` guarda `sk_origem` + `id_servico_origem`, que funciona como **dimensão degenerada**. A restrição `UK1 (sk_origem, id_servico_origem)` permite que (MYSQL, 42) e (CSV_LOCAL, 42) coexistam, impede carregar o mesmo serviço duas vezes (o ETL pode ser reexecutado sem duplicar) e permite rastrear cada facto até ao registo original.

**4.4 Unicidade do serviço (UK2).** `UK2 (sk_unidade, sk_tempo, sk_periodo)` aplica a regra "não existe mais de um serviço para a mesma unidade, data e período". Uma reexportação do CSV com outro `id_servico_local` para o mesmo serviço é rejeitada pelo motor, mesmo que o ETL falhe.

**4.5 Origem como dimensão.** O enunciado aceita um atributo ou uma dimensão, desde que a escolha seja justificada. Optou-se por uma dimensão porque:
- (a) aparece como filtro próprio na web app;
- (b) documenta cada origem (sistema e unidade de massa original);
- (c) permite acrescentar uma terceira origem sem alterar a tabela de factos.

`dim_unidade.origem_prevista` guarda a origem *esperada* de cada unidade (cadastro). O ETL verifica se a origem do serviço coincide com a origem prevista da unidade, e um serviço da origem errada (ex.: U015 no CSV) vai para quarentena.

**4.6 Atributos que podem mudar (SCD).** Os atributos descritivos de `dim_unidade` são tratados como **SCD Tipo 1**: são atualizados no próprio registo, sem guardar histórico, e `data_ultima_atualizacao` regista a data da última alteração. Justificação:
- o conjunto de dados é uma extração congelada, e o enunciado indica que a origem de cada unidade é estável no período fornecido;
- os atributos que podem mudar (nome, lugares sentados) são descritivos e não alteram o significado das medidas históricas;
- com 16 unidades, manter versões acrescentaria complexidade sem benefício para a pergunta de negócio.

**Caso seja necessário histórico de alterações** (por exemplo, da lotação `lugares_sentados`, ou de uma mudança de campus ou de tipologia), `dim_unidade` deve evoluir para **SCD Tipo 2**: um novo registo por versão, com as colunas `valido_de`, `valido_ate` e `versao_atual`, e os factos ligados à versão em vigor na data do serviço.

**4.6.1 Calendário académico como dimensão própria.**
- **Granularidade:** um registo por período académico (ano letivo × período). São 6 períodos por ano letivo, contíguos, de 2020/21 a 2030/31 (66 registos): cada dia pertence a exatamente um período.

| Ordem | Código | Período | Datas (todos os anos) | Fonte |
|---|---|---|---|---|
| 1 | S1_AULAS | 1.º semestre – aulas | 01/09 – 22/12 | Pressuposto do grupo |
| 2 | FERIAS_NATAL | Férias de Natal | 23/12 – 02/01 | **Observado nos dados** |
| 3 | S1_EXAMES | 1.º semestre – exames | 03/01 – 14/02 | Pressuposto do grupo |
| 4 | S2_AULAS | 2.º semestre – aulas | 15/02 – 31/05 | Pressuposto do grupo |
| 5 | S2_EXAMES | 2.º semestre – exames | 01/06 – 31/07 | Pressuposto do grupo |
| 6 | FERIAS_VERAO | Férias de verão | 01/08 – 31/08 | **Observado nos dados** |

- **Proveniência:** nos dados, as cantinas centrais e os refeitórios não têm nenhum serviço em agosto nem entre 23/12 e 02/01 (todos os anos de 2023 a 2026), e as residências funcionam sempre. Estas duas interrupções foram observadas. O início e fim das aulas e as épocas de exames não são observáveis nos dados: são pressupostos do grupo, inspirados no calendário típico do ensino superior português. O atributo `fonte_definicao` deixa isto explícito, como o enunciado exige para dados definidos pelo grupo (secção 2).
- **Porquê uma dimensão e não atributos de `dim_tempo`:** os atributos poderiam estar em `dim_tempo`. Optou-se por uma dimensão separada, como sugeriu o docente, porque:
  - (a) o calendário académico é definido pela instituição e pode ser revisto (ex.: mudar as datas dos exames) sem tocar no calendário civil;
  - (b) tem uma granularidade própria (período, não dia), com atributos que só fazem sentido a esse nível (`data_inicio`, `data_fim`, `fonte_definicao`);
  - (c) o ano letivo atravessa dois anos civis, e misturar as duas hierarquias na mesma tabela tornava os filtros confusos.
- **Carga:** a dimensão é gerada pelo script SQL. O ETL atribui a cada serviço o `sk_calendario` do período que contém a data do serviço.
- **Chave:** `sk_calendario` = ano de início do ano letivo × 10 + ordem (ex.: 20251 = 2025/26, 1.º semestre – aulas). É uma chave legível e estável, como `sk_tempo`.
- **Limitação, a referir na análise:** com estes dados sintéticos, os indicadores quase não variam entre aulas, exames e férias (taxa de desperdício entre 5,45 % e 5,53 %). Nas férias só funcionam residências, por isso comparar "férias" com "aulas" compara também tipologias diferentes (efeito de composição).

**4.7 Precisão.** As massas usam `DECIMAL(12,3)` (1 g de precisão). Os gramas do CSV são divididos por 1000 sem arredondamento: 250750 g → 250,750 kg. Os valores monetários usam `DECIMAL(12,2)`. Não se usa FLOAT, para evitar erros de arredondamento nas somas.

**4.8 Colunas derivadas: virtuais e com nomes sem ambiguidade.** As três colunas derivadas de `fact_servico` são **colunas calculadas virtuais** (sem `PERSISTED`). O SQL Server calcula-as no momento da leitura, a partir das medidas da própria linha. **Não ocupam espaço em disco**, por isso não entram na estimativa de armazenamento, e nunca ficam incoerentes com as medidas.

| Coluna | Expressão | Para que serve |
|---|---|---|
| `desvio_previsao_refeicoes` | servidas − previstas (**com sinal**) | Mostra o sentido do erro: negativo = previu-se a mais (excesso de confeção). Σ desvio / Σ previstas dá o indicador "desvio percentual da previsão". |
| `erro_abs_previsao` | \|servidas − previstas\| (**sem sinal**) | Mostra a magnitude do erro. Erros para cima e para baixo não se anulam: é possível ter desvio médio ≈ 0 e errar muito nos dois sentidos. |
| `diferenca_balanco_kg` | preparada − (servida + sobra + desperdício) | Auditoria da tolerância de 0,010 kg. |

Os dois indicadores de previsão complementam-se: o **desvio com sinal** diz *para que lado* se erra; o **erro absoluto** diz *quanto* se erra. Os nomes distinguem os dois, para não haver confusão na defesa.

**4.9 Restrições CHECK em `fact_servico`.** As regras de negócio (não negativos, servidas ≤ preparadas, balanço ≤ 0,010 kg) são validadas no ETL e **repetidas no motor** como segunda linha de defesa.

**4.10 Rastreabilidade: registo do ETL em ficheiros, fora do data mart.** O enunciado exige que os serviços excluídos sejam *"contabilizados no registo do ETL"* e que se preserve *"a rastreabilidade das normalizações, correções, exclusões e quarentenas"* (3.4). Esse registo é feito pelo **próprio ETL, em ficheiros**, e não em tabelas, para que a base de dados contenha apenas o modelo em estrela:
- `etl/saida/rejeitados_<data>.csv`: um ficheiro por execução, com cada registo não carregado: origem, identificador, tipo (EXCLUIDO, DUPLICADO ou QUARENTENA), código e descrição do motivo, e a linha original completa;
- `etl/saida/execucoes.csv`: uma linha por execução, com início, fim, estado, lidos por origem, válidos, excluídos, duplicados, quarentena, factos inseridos, atualizados, removidos e inalterados, e o resultado da reconciliação.

Reconciliação verificada em cada execução: lidos = válidos + excluídos + duplicados + quarentena, e válidos = inseridos + atualizados + inalterados. Cada facto continua rastreável até ao registo original através de `sk_origem` + `id_servico_origem` (UK1).

**4.11 Sem área de staging.** Com cerca de 28 500 linhas, o ETL faz as transformações em memória e escreve diretamente no data mart, usando só uma tabela temporária (`#fact_novo`) durante o MERGE. A rastreabilidade que uma área de staging daria é garantida pelos ficheiros de registo (4.10).

## 5. Dicionário de dados

### dw.fact_servico
| Atributo | Tipo | Chave | Unidade | Origem MySQL | Origem CSV | Transformação |
|---|---|---|---|---|---|---|
| sk_servico | BIGINT IDENTITY | PK | – | – | – | Gerada pelo SQL Server |
| sk_tempo | INT | FK, UK2 | – | servico.data_servico | data_servico_local | DATE → AAAAMMDD; CSV: DD/MM/AAAA → DATE, rejeita datas impossíveis |
| sk_calendario | INT | FK | – | servico.data_servico | data_servico_local | Período académico cujo intervalo [data_inicio, data_fim] contém a data do serviço |
| sk_unidade | INT | FK, UK2 | – | servico.id_unidade | codigo_unidade | Pesquisa em dim_unidade (MySQL por id, CSV por código) |
| sk_periodo | TINYINT | FK, UK2 | – | servico.id_periodo | periodo_local | CSV: ALMOCO → ALM, JANTAR → JAN; outro valor → quarentena |
| sk_origem | TINYINT | FK, UK1 | – | constante MYSQL (1) | constante CSV_LOCAL (2) | Atribuída pelo ETL |
| id_servico_origem | INT | UK1 | – | servico.id_servico | id_servico_local | Sem conversão; nunca se faz JOIN entre os dois |
| refeicoes_previstas | INT | – | refeições | refeicoes_previstas | refeicoes_previstas | CSV: texto → inteiro |
| refeicoes_preparadas | INT | – | refeições | refeicoes_preparadas | refeicoes_preparadas | Obrigatório |
| refeicoes_servidas | INT | – | refeições | refeicoes_servidas | refeicoes_servidas | ≤ preparadas; 0 é válido |
| massa_preparada_kg | DECIMAL(12,3) | – | kg | massa_preparada_kg | massa_preparada_g | CSV: g / 1000, sem arredondar |
| massa_servida_kg | DECIMAL(12,3) | – | kg | massa_servida_kg | massa_servida_g | CSV: g / 1000 |
| sobra_aproveitada_kg | DECIMAL(12,3) | – | kg | sobra_aproveitada_kg | sobra_aproveitada_g | CSV: g / 1000 |
| desperdicio_kg | DECIMAL(12,3) | – | kg | desperdicio_kg | desperdicio_g | CSV: g / 1000 |
| receita_eur | DECIMAL(12,2) | – | EUR | receita_eur | receita_eur | CSV: "1532,40" → 1532.40 |
| custo_direto_eur | DECIMAL(12,2) | – | EUR | custo_direto_eur | custo_direto_eur | CSV: vírgula → ponto decimal |
| desvio_previsao_refeicoes | INT (virtual) | – | refeições | – | – | servidas − previstas |
| erro_abs_previsao | INT (virtual) | – | refeições | – | – | \|servidas − previstas\| |
| diferenca_balanco_kg | DECIMAL (virtual) | – | kg | – | – | preparada − (servida + sobra + desperdício) |

Campos das fontes **não carregados**:
- `estado` / `estado_local`: só entram serviços concluídos, por isso o valor seria constante;
- `observacoes`: texto livre que não determina a validade (enunciado, 3.4);
- `criado_em` / `atualizado_em`: não são data de análise.

### dw.dim_tempo
| Atributo | Tipo | Chave | Exemplo | Nota |
|---|---|---|---|---|
| sk_tempo | INT | PK | 20260317 | AAAAMMDD |
| data_completa | DATE | UK | 2026-03-17 | |
| ano | SMALLINT | | 2026 | |
| semestre | TINYINT | | 1 | 1 = jan–jun, 2 = jul–dez |
| semestre_ano | CHAR(7) | | 2026-S1 | Distingue o semestre entre anos |
| trimestre | TINYINT | | 1 | |
| mes_numero | TINYINT | | 3 | Ordenação de `mes_nome` |
| mes_nome | NVARCHAR(20) | | março | |
| mes_abrev | CHAR(3) | | mar | |
| ano_mes | CHAR(7) | | 2026-03 | Distingue o mesmo mês em anos diferentes; ordena-se bem como texto |
| dia | TINYINT | | 17 | |
| dia_semana_num | TINYINT | | 2 | 1 = segunda … 7 = domingo |
| dia_semana_nome | NVARCHAR(20) | | terça-feira | |
| fim_de_semana | BIT | | 0 | |
| estacao | NVARCHAR(10) | | Primavera | Época do ano: dez–fev Inverno, mar–mai Primavera, jun–ago Verão, set–nov Outono |
| estacao_ordem | TINYINT | | 2 | Ordenação de `estacao` (1 = Inverno … 4 = Outono) |

Carregada pelo script SQL com todos os dias de 2021-01-01 a 2030-12-31 (3 652 registos).

### dw.dim_calendario_academico
| Atributo | Tipo | Chave | Exemplo | Nota |
|---|---|---|---|---|
| sk_calendario | INT | PK | 20251 | ano de início × 10 + ordem |
| ano_letivo | CHAR(7) | UK1 (com o código) | 2025/26 | |
| codigo_periodo_academico | VARCHAR(12) | UK1 (com o ano) | S1_AULAS | |
| ano_letivo_inicio | SMALLINT | | 2025 | Ordenação de `ano_letivo` |
| designacao | NVARCHAR(40) | | 1.º semestre - aulas | |
| tipo_periodo | NVARCHAR(10) | | Aulas | Aulas / Exames / Férias |
| semestre_letivo | NVARCHAR(15) | | 1.º semestre | 1.º semestre / 2.º semestre / Interrupção |
| ordem | TINYINT | | 1 | Ordenação dentro do ano letivo (1..6) |
| data_inicio | DATE | UK2 | 2025-09-01 | |
| data_fim | DATE | | 2025-12-22 | |
| fonte_definicao | NVARCHAR(30) | | Pressuposto do grupo | Observado nos dados / Pressuposto do grupo |

Gerada pelo script SQL: 66 registos, de 2020-09-01 a 2031-08-31. O script verifica no fim que cada dia de `dim_tempo` pertence a exatamente um período.

### dw.dim_unidade (SCD Tipo 1)
| Atributo | Tipo | Chave | Origem (MySQL) |
|---|---|---|---|
| sk_unidade | INT IDENTITY | PK | Gerada |
| codigo_unidade | CHAR(4) | UK | unidade.codigo (U001…U016) |
| id_unidade_origem | SMALLINT | UK | unidade.id_unidade |
| nome_unidade | NVARCHAR(120) | | unidade.nome |
| tipo_unidade_codigo | VARCHAR(16) | | tipo_unidade.codigo |
| tipo_unidade_designacao | NVARCHAR(60) | | tipo_unidade.designacao |
| campus_codigo / campus_nome | CHAR(4) / NVARCHAR(120) | | campus.codigo / nome |
| localizacao_codigo | CHAR(3) | | localizacao.codigo |
| municipio / distrito | NVARCHAR(80) | | localizacao.* |
| pais_codigo | CHAR(2) | | localizacao.pais_codigo |
| latitude / longitude | DECIMAL(9,6) | | localizacao.* (permite um mapa na web app) |
| lugares_sentados | SMALLINT | | unidade.lugares_sentados |
| data_abertura | DATE | | unidade.data_abertura |
| origem_prevista | VARCHAR(12) | | unidade.origem_registo (MYSQL / CSV_LOCAL) |
| data_ultima_atualizacao | DATETIME2(0) | | Gerada pelo ETL (SCD Tipo 1) |

### dw.dim_periodo
| Atributo | Tipo | Chave | Origem |
|---|---|---|---|
| sk_periodo | TINYINT | PK | periodo_servico.id_periodo (1, 2) |
| codigo_periodo | CHAR(3) | UK | periodo_servico.codigo (ALM, JAN) |
| designacao | NVARCHAR(20) | | periodo_servico.designacao |
| hora_inicio / hora_fim | TIME(0) | | periodo_servico.* |

### dw.dim_origem
| sk_origem | codigo_origem | sistema_origem | unidade_massa_origem |
|---|---|---|---|
| 1 | MYSQL | MySQL campus_alimentar_db, tabela servico | kg |
| 2 | CSV_LOCAL | Ficheiro servicos_cantina_local.csv | g |

## 6. Volume atual (dados fornecidos)

| Origem | Serviços | Concluídos | Período |
|---|---|---|---|
| MySQL (U001–U015) | 25 758 | 24 764 | 2023-01-01 a 2026-10-31 |
| CSV (U016) | 2 812 linhas | 2 712 com estado F (antes da validação) | 2023-01-01 a 2026-10-31 |

No MySQL não foram encontrados serviços concluídos inválidos. Há 8 com 0 refeições servidas, que são válidos e entram. As anomalias estão no CSV e são tratadas pelo ETL.

### 6.1 Valores de referência para as metas (cálculo preliminar, MySQL + CSV)

| Indicador | Rede | Por tipologia | Melhor / pior unidade | Meta proposta |
|---|---|---|---|---|
| Desvio da previsão (com sinal) | −3,2 % | −3,2 % em todas | −2,4 % (U006) / −4,4 % (U014) | ≤ 8 % |
| Erro absoluto de previsão | 8,1 % | 8,0–8,1 % | 7,1 % (U014) / 8,6 % (U002) | – |
| Taxa de desperdício | 5,5 % | 5,4–5,5 % | 2,8 % (U014) / 6,9 % (U015) | < 5 % |
| Aproveitamento de excedentes | 42,9 % | 41,9–45,4 % | 64,2 % (U014) / 32,1 % (U015) | ≥ 40 % |

- A meta "desvio ≤ 8 %", aplicada ao desvio com sinal, já é cumprida por todas as unidades. Deve aplicar-se ao **valor absoluto** do desvio ou ao **erro absoluto** (rede: 8,1 %), onde de facto separa as unidades.
- As diferenças entre tipologias, períodos e estações são pequenas (≈ 0,2 p.p.). As diferenças relevantes estão entre unidades.

## 7. Como executar
1. Abrir `sql/01_criar_datamart.sql` no SSMS e executar (F5).
2. A primeira consulta final deve devolver: dim_tempo = 3 652 registos (2021-01-01 a 2030-12-31), dim_calendario_academico = 66 (2020-09-01 a 2031-08-31) e dim_origem = 2. A segunda consulta (verificação do calendário) deve devolver 0 linhas.
3. `dim_unidade`, `dim_periodo` e `fact_servico` são carregadas pelo ETL.

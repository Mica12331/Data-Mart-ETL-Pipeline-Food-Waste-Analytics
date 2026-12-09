# Relatório – secções técnicas (Elemento A)

Texto pronto a colar no relatório. Os números foram obtidos com os dados fornecidos. As figuras estão em `docs/`: `arquitetura.png` e `modelo_estrela.png`.

---

## 1. Arquitetura da solução

A solução tem quatro camadas: as **fontes operacionais**, o **ETL**, o **data mart** e a **apresentação**. Cada camada só comunica com a seguinte (Figura 1).

![Figura 1 – Arquitetura](arquitetura.png)

*Figura 1 – Arquitetura: das duas fontes operacionais ao dashboard web.*

| Camada | Componente | Função |
|---|---|---|
| Fontes | MySQL `campus_alimentar_db` (U001–U015) e ficheiro `servicos_cantina_local.csv` (U016) | Registos operacionais, em formatos diferentes |
| Integração | ETL em Python (`etl/etl_campus.py`) | Extrair, harmonizar, validar, deduplicar e carregar; registar o que não é carregado |
| Armazenamento | SQL Server, base `CampusAlimentarDM`, esquema `dw` | Modelo em estrela, só com serviços concluídos e válidos |
| Acesso | API FastAPI (`webapp/api/app.py`) | Única peça que lê o data mart, com um login só de leitura; devolve JSON |
| Apresentação | Páginas HTML/JS com Chart.js (`webapp/static/`) | 4 páginas com os 7 indicadores e filtros; o código foi gerado com o Ollama durante o desenvolvimento |

O browser **nunca** acede diretamente ao SQL Server e nunca recebe credenciais. O LLM (Ollama) foi usado apenas para gerar o código das páginas: não participa na execução da aplicação.

## 2. Fontes e mapeamento para o data mart

As duas origens descrevem o mesmo tipo de facto (um serviço de refeições), mas com convenções diferentes. O mapeamento para a tabela de factos é este:

| Conceito | MySQL (`servico`) | CSV local | Data mart (`dw.fact_servico`) |
|---|---|---|---|
| Identificador | `id_servico` | `id_servico_local` | `sk_origem` + `id_servico_origem` (nunca se faz JOIN entre os dois ids) |
| Unidade | `id_unidade` | `codigo_unidade` | `sk_unidade` (pesquisa em `dim_unidade`) |
| Data | `data_servico` (DATE) | `data_servico_local` (DD/MM/AAAA) | `sk_tempo` (AAAAMMDD) e `sk_calendario` |
| Período | `id_periodo` (1/2) | `ALMOCO` / `JANTAR` | `sk_periodo` (ALM/JAN) |
| Estado | `concluido` / `cancelado` / `planeado` | `F` / `C` / `P` | Só entram os concluídos |
| Massas | kg, DECIMAL(10,3) | gramas inteiros | kg, DECIMAL(12,3); CSV ÷ 1000 sem arredondar |
| Valores | DECIMAL(10,2) | texto com vírgula decimal (`1532,40`) | DECIMAL(12,2) |

O cadastro (unidades, tipologias, campus, localização e períodos) vem só do MySQL, que é a fonte de verdade, incluindo a unidade U016.

## 3. Modelo dimensional

O modelo é uma estrela com uma tabela de factos e cinco dimensões (Figura 2). **Granularidade: um registo por serviço concluído e válido**, ou seja, uma unidade, numa data, num período. As justificações completas e o dicionário de dados estão em `docs/modelo_dimensional.md`.

![Figura 2 – Modelo em estrela](modelo_estrela.png)

*Figura 2 – Modelo dimensional em estrela do CampusAlimentarDM.*

Decisões principais:
- **Estrela, não floco de neve:** unidade, tipologia, campus e localização ficam desnormalizados numa só dimensão (`dim_unidade`, com 16 registos).
- **Chaves substitutas** (`sk_*`) separadas dos identificadores operacionais (`id_*`).
- **Unicidade:**
  - UK1 (origem, id na origem) garante que (MYSQL, 42) e (CSV_LOCAL, 42) são serviços distintos;
  - UK2 (unidade, data, período) garante no máximo um serviço por unidade, data e período.
- **`dim_calendario_academico`** (sugestão do docente):
  - um registo por período académico (aulas, exames, férias), por ano letivo;
  - as férias de Natal e de agosto foram **observadas nos dados**;
  - as épocas de aulas e de exames são **pressupostos do grupo**, assinalados no atributo `fonte_definicao`.
- **SCD Tipo 1** em `dim_unidade`. Se for preciso histórico de alterações (por exemplo, da lotação), evolui-se para Tipo 2.
- **Precisão:** DECIMAL em vez de FLOAT; as massas com 3 casas decimais (1 g).
- **Colunas derivadas virtuais** (`desvio_previsao_refeicoes`, `erro_abs_previsao`, `diferenca_balanco_kg`): não ocupam espaço.
- **Regras de negócio repetidas** como restrições CHECK no motor, como segunda linha de defesa.

## 4. Processo ETL

### 4.1 Fluxo
1. **Extração.** No MySQL: o cadastro e todos os serviços. No CSV: todas as linhas, **lidas como texto**, para não perder zeros nem formatos.
2. **Harmonização.**
   - datas DD/MM/AAAA passam a DATE, rejeitando datas impossíveis;
   - ALMOCO/JANTAR passam a ALM/JAN;
   - F/C/P passam a concluido/cancelado/planeado;
   - gramas a dividir por 1000 em aritmética decimal exata;
   - a vírgula decimal passa a ponto;
   - os espaços à volta dos valores são removidos.
3. **Duplicados por identidade.** Agrupa-se por (origem, id). Cópias idênticas: fica a primeira. Versões diferentes: todas vão para quarentena.
4. **Validação** das regras do enunciado (secção 3.4).
5. **Unicidade** (unidade, data, período) depois de juntar as duas origens.
6. **Carga numa única transação.**
   - `dim_periodo` e `dim_unidade` com MERGE (SCD 1);
   - `fact_servico` com MERGE pela identidade operacional: insere os novos, atualiza os alterados, remove os que deixaram de ser válidos e não toca nos iguais.
7. **Registo.**
   - `saida/execucoes.csv`: uma linha por execução, com as contagens;
   - `saida/rejeitados_<data>.csv`: cada registo não carregado, com o motivo e a linha original.

**Idempotência:** como a carga é feita por identidade operacional, executar o ETL duas vezes não duplica factos. A segunda execução dá 0 inseridos e 27 441 inalterados.

### 4.2 Resultado com os dados fornecidos

| | MySQL | CSV | Total |
|---|---|---|---|
| Linhas lidas | 25 758 | 2 812 | 28 570 |
| Excluídos: cancelados ou planeados | 994 | 99 | 1 093 |
| Duplicados idênticos eliminados | 0 | 8 | 8 |
| Quarentena | 0 | 28 | 28 |
| **Factos carregados** | **24 764** | **2 677** | **27 441** |

Reconciliação: 28 570 = 27 441 + 1 093 + 8 + 28. ✔

### 4.3 Anomalias encontradas e tratamento

Todas as anomalias estão no CSV. No MySQL não foi encontrado nenhum serviço concluído inválido.

| Anomalia | Casos | Tratamento | Justificação |
|---|---|---|---|
| Linhas exatamente repetidas | 8 | Eliminadas; fica a 1.ª ocorrência | O enunciado permite eliminar duplicados idênticos |
| Mesmo id com receitas diferentes (17,25 €) | 4 pares (8 linhas) | Quarentena das duas versões | O CSV não tem data de atualização; escolher uma versão seria arbitrário |
| Unidade U015 no CSV | 1 | Quarentena (ORIGEM_INCORRETA) | A U015 regista no MySQL |
| Unidade U999 | 1 | Quarentena (UNIDADE_DESCONHECIDA) | Não existe no cadastro |
| Período `CEIA` | 1 | Quarentena | Só existem ALM e JAN |
| Estado `X` | 1 | Quarentena | Só F, C e P são válidos |
| Data `31/02/2025` | 1 | Quarentena | Data impossível |
| Medida vazia (sobra aproveitada) | 4 | Quarentena, sem imputar | Ausente não é zero |
| Contagem não inteira (`161,5`) | 2 | Quarentena | Arredondar seria inventar um valor |
| Custo `ND` | 1 | Quarentena | Valor não numérico |
| Custo negativo | 2 | Quarentena | Valores não podem ser negativos |
| Servidas > preparadas | 2 | Quarentena | Impossível |
| Balanço de massa fora de 10 g (−2 500 g e +11 g) | 4 | Quarentena | Ultrapassa a tolerância de 0,010 kg |
| Espaços à volta de um valor (`" 206 "`) | 4 | Normalizados e aceites | Só formatação; o valor não é ambíguo |
| Diferença no balanço ≤ 10 g | 8 | Aceites | Dentro da tolerância do enunciado |
| Serviços concluídos com 0 refeições servidas | 16 | Aceites | Válidos: o serviço funcionou sem atendimento (há observações que o confirmam) |

## 5. Acesso aos dados: API e segurança

A API (`webapp/api/app.py`, FastAPI) é a única peça que lê o data mart. Medidas de segurança, como pede a secção 7 do enunciado:
- **Só leitura:** liga com o login `campus_leitura` (`sql/03_utilizador_leitura.sql`), que tem SELECT apenas no esquema `dw` e DENY explícito a INSERT, UPDATE, DELETE e ALTER.
- **Credenciais só no servidor:** ficam no `config.ini`, que não é entregue (é entregue o `config.example.ini`).
- **Consultas parametrizadas:** o valor de cada filtro vai sempre como parâmetro (`?`), nunca colado no texto SQL.
- **Filtros validados:** formato (datas, inteiros com limites) e pertença aos valores que existem no data mart. Um valor inválido dá HTTP 422 com uma mensagem clara.
- **Lista fixa de agrupamentos:** os nomes das colunas usadas para agrupar e ordenar vêm de uma lista fixa no código, nunca do pedido.
- **Sem fugas de informação:** os erros internos não mostram SQL nem detalhes ao browser.

Endpoints: `/api/filtros`, `/api/indicadores`, `/api/evolucao`, `/api/comparacao`, `/api/saude`. Os pormenores estão em `webapp/CONTRATO_API.md`. Os rácios são calculados no SQL **a partir dos totais filtrados**, com `NULLIF(denominador, 0)`: o resultado é `null`, que a página mostra como "n/a" (não aplicável).

## 6. Testes e validação

| Teste | Como | Resultado |
|---|---|---|
| Reconciliação do ETL | Lidos = válidos + excluídos + duplicados + quarentena | ✔ 28 570 = 27 441 + 1 093 + 8 + 28 |
| Idempotência | Correr o ETL 2 vezes sem alterar as fontes | ✔ 2.ª execução: 0 inseridos, 27 441 inalterados *(confirmar no SQL Server)* |
| Integridade do data mart | 8 testes em `sql/02_consultas_referencia.sql` (UK1, UK2, balanço, servidas ≤ preparadas, negativos, origem, abertura, calendário, precisão) | ✔ 0 violações (verificado com aritmética decimal exata) |
| Indicadores | Calculados de duas formas independentes: SQL e Python com `Decimal` | ✔ Iguais (ex.: taxa de desperdício da rede 5,5015 %) |
| API vs SQL | 40 testes automáticos: 7 combinações de filtros comparadas com o SQL direto; soma dos meses = total; filtros inválidos → 422; tentativas de SQL injection rejeitadas | ✔ 40/40 |
| Páginas vs referência | Mesmos filtros na página e em `docs/valores_esperados.md` | *(preencher pelo Elemento B: 3 a 5 comparações)* |
| Propagação de uma alteração | Alterar 1 serviço no MySQL → ETL → página | *(preencher na demonstração: "atualizados: 1")* |

## 7. Armazenamento a 5 anos

Resumo de `docs/armazenamento.md`:
- **Hoje:** cerca de 6 MB.
- **Daqui a 5 anos:** cerca de 14 MB, com margem até 18 MB. São cerca de 65 400 factos, a um ritmo de cerca de 7 300 serviços por ano, com crescimento de 1,3 % ao ano.
- **Linha da tabela de factos:** cerca de 102 bytes, com 5 índices.
- **À parte:**
  - backups: cerca de 540 MB para 30 dias de backups completos diários, sem compressão;
  - log: modelo SIMPLE, porque o data mart pode ser reconstruído a partir das fontes;
  - ficheiros de rejeitados do ETL: cerca de 1,1 GB em 5 anos se nunca forem apagados. Recomenda-se guardar só os últimos 30.
- **Medição real:** `sql/04_medir_armazenamento.sql`.

## 8. Limitações técnicas
- Os dados são sintéticos. As conclusões ilustram o método e não descrevem cantinas reais.
- As refeições servidas não medem a procura total: quando a cantina esgota, a procura não satisfeita não fica registada, por isso o desvio da previsão é uma aproximação.
- As épocas de aulas e de exames do calendário académico são pressupostos do grupo.
- O ETL lê extrações completas em cada execução. Para volumes muito maiores, seria preciso uma extração incremental (por exemplo, por `atualizado_em`).
- O código das páginas foi gerado por um LLM local e revisto pelo grupo. Pode conter limitações de apresentação, mas os números vêm sempre da API.

---

## Rascunho para o Anexo A – utilização do Claude (Anthropic)

O Anexo A pede as ferramentas de IA e os prompts **organizados por ferramenta e por finalidade**. Esta é a lista das finalidades para que o Claude foi usado neste trabalho. Os prompts exatos estão no histórico da conversa.

| Finalidade | Componentes |
|---|---|
| Analisar o enunciado e os dados fornecidos (anomalias, intervalos de datas) | – |
| Propor e discutir o problema de gestão, o decisor e os indicadores (o grupo reformulou-os) | Secção 1 do relatório |
| Desenhar o modelo em estrela e juntá-lo com a proposta de um elemento do grupo; acrescentar a dimensão de calendário académico | `sql/01_criar_datamart.sql`, `docs/modelo_dimensional.md`, `docs/modelo_estrela.png` |
| Escrever e testar o ETL | `etl/etl_campus.py` |
| Escrever as consultas de referência e os valores esperados | `sql/02_consultas_referencia.sql`, `docs/valores_esperados.md` |
| Criar o utilizador só de leitura e a API | `sql/03_utilizador_leitura.sql`, `webapp/api/app.py` |
| Preparar a especificação e o script para gerar as páginas com o Ollama | `webapp/ollama/`, `webapp/static/comum.js`, `comum.css` |
| Estimar o armazenamento e redigir as secções técnicas | `docs/armazenamento.md`, este documento |

Todo o código foi revisto e executado pelo grupo. A IA não é citada como fonte bibliográfica.

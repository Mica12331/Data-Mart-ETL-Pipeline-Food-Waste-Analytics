# Modelos Prontos para os Anexos Oficiais do Relatório (Anexos A, B e C)

De acordo com a **Secção 8 do Enunciado Oficial (pág. 8)**, o relatório em PDF deve incluir obrigatoriamente os três anexos seguintes:
- **Anexo A:** Ferramentas de Inteligência Artificial utilizadas e respetivos prompts (organizados por ferramenta e finalidade);
- **Anexo B:** Matriz de distribuição de tarefas e percentagens individuais de contribuição (totalizando 100 %);
- **Anexo C:** Declaração de autoria e responsabilidade assinada por todos os elementos do grupo.

> **Nota:** Os scripts SQL (`sql/*.sql`) e o código Python do ETL (`etl/etl_campus.py`) são entregues diretamente nas respetivas pastas dentro do arquivo `si2_2627_tp_<numero1>_<numero2>.zip`, conforme indicado na Secção 8 do enunciado.

---

## Anexo A – Utilização de Ferramentas de Inteligência Artificial e Prompts

O desenvolvimento do projeto contou com o apoio de ferramentas de Inteligência Artificial generativa como suporte de engenharia e redação, tendo todo o código SQL, Python e HTML/JavaScript, bem como todas as análises e textos, sido integralmente analisados, revistos, executados, testados e validados pelos elementos do grupo. Nenhuma ferramenta de IA participa na execução da aplicação final nem é citada como fonte bibliográfica.

### A.1 Resumo das ferramentas utilizadas por componente

| Ferramenta / Modelo | Modo de utilização | Componentes do projeto apoiados | Finalidade principal |
|---|---|---|---|
| **Claude (Anthropic)** | Conversacional (apoio ao Elemento A) | Modelação dimensional (`sql/01_criar_datamart.sql`, `docs/modelo_dimensional.md`), ETL (`etl/etl_campus.py`), Consultas SQL e segurança (`sql/02_consultas_referencia.sql`, `sql/03_utilizador_leitura.sql`, `sql/04_medir_armazenamento.sql`), API FastAPI e base partilhada (`webapp/api/app.py`, `webapp/static/comum.js`, `comum.css`, `webapp/ollama/`), documentação técnica (`docs/armazenamento.md`, `docs/relatorio_seccoes_tecnicas.md`) | Apoio à análise de anomalias das fontes, escrita e validação de código SQL/Python/FastAPI, preparação da especificação comum para o Ollama e estruturação técnica. |
| **Ollama – `qwen2.5-coder:7b`** | Execução local via script `webapp/ollama/gerar_dashboards.py` (Elemento B) | Código HTML e JavaScript (Chart.js) das 4 páginas analíticas (`webapp/static/index.html`, `evolucao.html`, `comparacao.html`, `previsao.html`) | Geração automática do código frontend da Modalidade B a partir do contrato da API e dos prompts por página, seguida de revisão e correção pelo grupo. |
| **Antigravity / Gemini** | Conversacional (apoio ao Elemento B) | Revisão de código das 4 páginas HTML/JS geradas pelo Ollama, redação e estruturação das secções de negócio, indicadores, conclusões e reflexão (`docs/relatorio_seccoes_negocio.md`) e organização dos Anexos | Auditoria de conformidade do HTML/JS gerado face ao contrato da API e apoio à estruturação textual das secções de negócio a partir dos achados calculados no data mart. |

### A.2 Registo de interações e prompts – Claude (Anthropic)
*(Integrar aqui a tabela e os prompts principais resumidos pelo Elemento A no final de `docs/relatorio_seccoes_tecnicas.md`.)*

| Finalidade | Instrução / Prompt principal (resumo estruturado) | Validação / Revisão pelo grupo |
|---|---|---|
| Análise exploratória das fontes e anomalias | Pedir inspeção cruzada entre o dicionário MySQL (`01_CREATE_TABLES.sql`, `02_INSERT_DADOS.sql`) e `servicos_cantina_local.csv` face às regras da Secção 3.4 do enunciado. | Confirmadas as contagens exatas (28 570 lidos: 27 441 válidos, 1 093 cancelados/planeados, 8 duplicados idênticos e 28 em quarentena). |
| Modelação em estrela e 5.ª dimensão (`dim_calendario_academico`) | Conceber script T-SQL do esquema `dw` em estrela pura com chaves substitutas, `UK1`/`UK2`, colunas calculadas virtuais e incorporar a sugestão do docente para dimensão própria de calendário académico. | Testado em SQL Server (`dim_tempo` = 3 652, `dim_calendario_academico` = 66 sem lacunas/sobreposições, `dim_origem` = 2). |
| Pipeline ETL em Python e idempotência | Programar extração MySQL + CSV (como texto), conversão `g -> kg` em `Decimal`, quarentena sem escolhas arbitrárias, carga transacional via `#fact_novo` + `MERGE` e relatórios CSV fora da BD. | Executado 2 vezes seguidas no SQL Server: 1.ª carga = 27 441 inseridos; 2.ª carga = 0 inseridos e 27 441 inalterados. |
| Consultas SQL de referência, utilizador de leitura e armazenamento | Escrever queries dos 7 indicadores com `NULLIF`, 8 testes de integridade, login `campus_leitura` apenas com `SELECT` em `dw` e medição via DMVs + projeção a 5 anos. | Valores conferidos contra cálculo independente em Python (`Decimal`) e medidos no servidor (5,90 MB atuais; ~14 MB a 5 anos). |
| API FastAPI e infraestrutura de geração para o Ollama | Implementar endpoints `/api/filtros`, `/api/indicadores`, `/api/evolucao`, `/api/comparacao` e `/api/saude` com queries parametrizadas (`?`), biblioteca `comum.js` e script `gerar_dashboards.py`. | Validados 40 testes automáticos (comparação API vs SQL, rejeição HTTP 422 de filtros inválidos e tentativas de SQL injection). |

### A.3 Prompts utilizados com o Ollama (`qwen2.5-coder:7b`) e revisões efetuadas
*(Colar aqui na íntegra o conteúdo gerado automaticamente em `docs/anexo_A_prompts_ollama.md`, cujos pedidos e respostas completos constam da pasta `webapp/ollama/registo/`, acrescentando a nota abaixo sobre as correções de revisão feitas pelo grupo.)*

*(Nota de revisão do código gerado pelo Ollama: todo o código HTML/JS devolvido pelo modelo `qwen2.5-coder:7b` foi inspecionado pelo grupo face a `webapp/CONTRATO_API.md` e `webapp/static/comum.js`, registando-se abaixo eventuais ajustes manuais realizados após a geração — ver secção final de `docs/anexo_A_prompts_ollama.md`.)*

### A.4 Registo de interações principais – Antigravity / Gemini (Elemento B)

| Finalidade | Prompt / Instrução principal | Resultado e revisão pelo grupo |
|---|---|---|
| Compreensão integral da arquitetura, modelo em estrela e ETL | *"Analisa o que já está feito do projeto e o que falta passo a passo; analisa o modelo em estrela e explica o porquê da 5.ª dimensão; analisa o código já feito."* | Revisão cruzada de todo o repositório (`sql/`, `etl/`, `webapp/`) para domínio completo por ambos os elementos na defesa. |
| Auditoria das páginas geradas pelo Ollama (`qwen2.5-coder:7b`) | Execução de `gerar_dashboards.py --modelo qwen2.5-coder:7b` e verificação de conformidade de cada página com o contrato JSON da API, regras de ordenação, tratamento de `null` ("n/a") e gráficos Chart.js. | Identificação e correção de pequenos desvios do LLM local (ex.: nome do link `previsao.html` e propagação da query string de filtros). |
| Estruturação das secções de negócio, indicadores, 3 conclusões e reflexão | Redigir as secções de contexto, decisor, especificação formal dos 7 indicadores e metas, 3 conclusões a partir de `docs/achados_para_conclusoes.md` e reflexão crítica. | Texto e números conferidos pelo grupo contra `docs/valores_esperados.md` e consultas SQL de referência. |

---

## Anexo B – Matriz de Distribuição de Tarefas e Participação Individual

*(Preencher os nomes completos e números mecanográficos dos dois elementos do grupo antes de exportar para PDF.)*

| Elemento do Grupo | N.º de Aluno | Frente Principal | Percentagem Global |
|---|---|---|---|
| **[Nome Completo do Elemento A]** | `[Número 1]` | Frente A – Modelação Dimensional, SQL Server, ETL e API Backend | **50 %** |
| **[Nome Completo do Elemento B – Micael Santos]** | `[Número 2]` | Frente B – Dashboards Web (Ollama), Análise de Negócio, Validação Visual e Comunicação | **50 %** |
| **Total** | | | **100 %** |

### Detalhe por componente do projeto

| Componente / Tarefa | `[Nome Elemento A]` | `[Nome Elemento B]` | Observações |
|---|---|---|---|
| 1. Formulação do problema, perfil do decisor, pergunta de negócio, indicadores e metas | 40 % | 60 % | Definição conjunta; formalização final e enquadramento de negócio pelo Elemento B |
| 2. Conceção do modelo em estrela (5 dimensões + `fact_servico`) e scripts SQL Server | 80 % | 20 % | Implementação e carga pelo Elemento A; revisão concetual conjunta |
| 3. Desenvolvimento do pipeline ETL em Python, tratamento de anomalias e estimativa de armazenamento | 85 % | 15 % | Implementação e testes de idempotência/reconciliação pelo Elemento A |
| 4. Consultas SQL de referência, login só de leitura (`campus_leitura`) e API FastAPI | 80 % | 20 % | Implementação e contrato JSON pelo Elemento A; revisão pelo Elemento B |
| 5. Geração das 4 páginas web com Ollama (`qwen2.5-coder:7b`), revisão HTML/JS e validação de filtros | 20 % | 80 % | Infraestrutura base por A; geração, revisão do código das páginas e validação por B |
| 6. Exploração analítica, redação das 3 conclusões para o decisor, limitações e reflexão | 20 % | 80 % | Levantamento de achados base + redação analítica e interpretação para decisão por B |
| 7. Redação final do relatório, organização dos Anexos A/B/C e preparação da apresentação/demonstração | 30 % | 70 % | Secções técnicas por A; secções de negócio, apresentação e revisão integrada a dois |
| **Média ponderada global** | **50 %** | **50 %** | **Total = 100 %** |

---

## Anexo C – Declaração de Autoria e Responsabilidade

Nós, abaixo assinados, estudantes da unidade curricular de **Sistemas de Informação II** (ano letivo **2026/2027**) da Licenciatura em Engenharia Informática do **Instituto Superior de Engenharia de Coimbra (ISEC)**, declaramos sob compromisso de honra que:

1. O presente trabalho prático, intitulado **«Data mart para a gestão de refeições e desperdício alimentar – Campus Alimentar UPCoimbra»**, incluindo o relatório, o modelo dimensional, os scripts SQL, o pipeline ETL em Python, a API e os dashboards web entregues, é resultado do nosso próprio trabalho académico de grupo;
2. Todas as ferramentas de Inteligência Artificial generativa utilizadas como apoio durante o desenvolvimento (incluindo os modelos e prompts respetivos) se encontram devidamente identificadas e documentadas no **Anexo A**, e todos os recursos ou bibliotecas de terceiros (como Chart.js, FastAPI, PyODBC e PyMySQL) estão identificados e respeitam as respetivas licenças de utilização;
3. Todo o código, modelo de dados, consultas analíticas e texto produzidos — com ou sem apoio de ferramentas de IA — foram integralmente analisados, revistos, testados, validados e compreendidos por todos os elementos do grupo, assumindo todos plena responsabilidade técnica e académica pela solução entregue e pela sua explicação completa em sede de apresentação e defesa individual.

Coimbra, 9 de dezembro de 2026.

<br>

| Nome Completo | N.º de Estudante | Assinatura |
|---|---|---|
| `[Nome Completo do Elemento A]` | `[Número 1]` | _________________________________________ |
| `Micael Santos` *(confirmar nome completo)* | `[Número 2]` | _________________________________________ |

# Relatório – Secções de Negócio, Indicadores, Conclusões e Reflexão (Elemento B)

Texto pronto a integrar no relatório final em conjunto com `docs/relatorio_seccoes_tecnicas.md` (Elemento A). Todos os valores numéricos correspondem exatamente aos 27 441 serviços concluídos e válidos carregados no data mart (`docs/valores_esperados.md` e `docs/achados_para_conclusoes.md`).

---

## 1. Contexto e Problema de Gestão

### 1.1 Contexto organizacional e operacional
A **Campus Alimentar UPCoimbra** gere uma rede de **16 unidades de alimentação universitária** distribuídas por **8 campus** de ensino superior em Portugal continental (Braga, Porto, Aveiro, Coimbra, Leiria, Lisboa, Évora e Faro), abrangendo três tipologias funcionais com perfis operacionais distintos:
- **Cantinas centrais (`CENTRAL`, 8 unidades):** unidades de maior capacidade (280 a 340 lugares sentados), com serviço de almoço e jantar nos dias úteis e encerramento nas pausas letivas de Natal e agosto;
- **Refeitórios de polo (`REFEITORIO`, 4 unidades):** unidades de menor dimensão (110 a 140 lugares), vocacionadas para o serviço de almoço em dias úteis durante os períodos de atividade académica;
- **Unidades de residência (`RESIDENCIA`, 4 unidades):** unidades de apoio alojamento (110 a 140 lugares), em funcionamento contínuo ao longo de todo o ano civil (almoço e jantar, incluindo fins de semana e férias letivas).

Do ponto de vista dos sistemas de informação, a operação encontrava-se fragmentada em **duas origens heterogéneas e independentes** (sem sobreposição de serviços):
1. **Sistema central (`MYSQL` – base `campus_alimentar_db`):** regista o cadastro comum das 16 unidades e a operação diária das unidades `U001` a `U015`, expressando massas alimentares em **quilogramas (`kg`, três casas decimais)** e valores monetários em euros (`EUR`);
2. **Aplicação local (`CSV_LOCAL` – ficheiro `servicos_cantina_local.csv`):** utilizada pela unidade **`U016` (Residência Ria Formosa)**, que opera sem ligação permanente à Internet, exportando periodicamente ficheiros CSV com datas em formato `DD/MM/AAAA`, códigos próprios de período (`ALMOCO`/`JANTAR`) e estado (`F`/`C`/`P`), montantes com vírgula decimal e massas registadas em **gramas inteiros (`g`)**, sujeitos a falhas de registo e reexportações repetidas.

### 1.2 Perfil do decisor, problema e decisão apoiada
- **Perfil do decisor:** Coordenador(a) de Planeamento de Produção e Sustentabilidade Alimentar da Campus Alimentar UPCoimbra.
- **Problema de gestão:** Sem uma visão integrada, validada e comparável das duas origens operacionais, a coordenação não conseguia avaliar de forma fiável onde o desajuste entre a previsão de procura e o consumo real estava a gerar excesso de confeção, desperdício alimentar (que atingiu **302 300,708 kg** nos **27 441 serviços válidos** entre janeiro de 2023 e outubro de 2026) e pressão sobre os custos diretos dos géneros alimentares.
- **Decisão operacional e tática apoiada:**
  1. Ajustar o planeamento dos volumes de confeção por **unidade**, **tipologia**, **período de serviço** (almoço vs. jantar) e **época do ano letivo**;
  2. Priorizar ações corretivas concretas — revisão das regras de previsão local e reforço dos circuitos de aproveitamento/doação de sobras — nas unidades com pior desempenho relativo e maior impacto no desperdício global da rede.

### 1.3 Pergunta de negócio principal e critério mensurável de utilidade
- **Pergunta de negócio principal:**
  > *«Em que unidades, tipologias, períodos de serviço e épocas do ano os desvios no planeamento da confeção mais contribuem para o desperdício alimentar, e onde existe maior margem para reduzir perdas e aproveitar excedentes?»*

- **Critério mensurável de utilidade da solução:**
  A solução é considerada útil para o decisor se lhe permitir identificar, **em menos de 2 minutos** através da interface analítica (página *Previsão vs desperdício*) e para qualquer subconjunto filtrado de tempo, campus ou origem, o **Top 3 de unidades com maior ineficiência combinada** — definidas objetivamente como as unidades que, em simultâneo:
  1. Preveem acima das refeições efetivamente servidas ($\text{Desvio percentual da previsão} < 0\%$); e
  2. Apresentam uma taxa de desperdício superior à média da sua própria tipologia ($\text{Taxa de desperdício da unidade} > \text{Taxa de desperdício da tipologia}$), ordenadas pelo excesso em pontos percentuais face à respetiva referência tipológica.

---

## 2. Indicadores Analíticos, Metas e Pressupostos

### 2.1 Especificação dos 7 indicadores (5 obrigatórios + 2 adicionais)
Todos os indicadores incidem exclusivamente sobre o universo integrado de **serviços concluídos e válidos** de ambas as origens (`MYSQL` e `CSV_LOCAL`), após harmonização de códigos e conversão exata de todas as massas para quilogramas (`kg = g / 1000`, mantendo precisão ao grama).

| # | Indicador | Tipo | Fórmula sobre o conjunto filtrado | Unidade | Interpretação e sentido desejável | Comportamento perante nulos / denominador zero |
|---|---|---|---|---|---|---|
| **1** | **Refeições servidas** | Obrigatório | $\sum \text{refeicoes\_servidas}$ | refeições | Volume de atendimento efetivo entregue aos utentes (`0` é um resultado válido num serviço aberto sem utentes). | Soma aditiva; sem divisão. Se não existirem serviços no filtro, devolve `0` / vazio. |
| **2** | **Desperdício alimentar** | Obrigatório | $\sum \text{desperdicio\_kg}$ | kg | Massa total de alimentos preparados e descartados antes de servir (exclui resíduos de preparação, embalagens e restos nos pratos). Menor é melhor. | Soma aditiva em `kg` (3 casas decimais no cálculo). |
| **3** | **Taxa de desperdício** | Obrigatório | $100 \times \dfrac{\sum \text{desperdicio\_kg}}{\sum \text{massa\_preparada\_kg}}$ | % | Peso relativo do desperdício na produção total confecionada; permite comparar justamente unidades de escalas diferentes. Menor é melhor. | Se $\sum \text{massa\_preparada\_kg} = 0$, o SQL (`NULLIF`) devolve `NULL`, apresentado como **"n/a"**. |
| **4** | **Custo direto por refeição servida** | Obrigatório | $\dfrac{\sum \text{custo\_direto\_eur}}{\sum \text{refeicoes\_servidas}}$ | EUR / refeição | Custo médio em géneros alimentares (incluindo comida não servida; exclui pessoal, energia e custos fixos) por refeição entregue. Menor é melhor. | Se $\sum \text{refeicoes\_servidas} = 0$ (ex.: filtro num serviço válido com 0 utentes), devolve `NULL` (**"n/a"**). |
| **5** | **Receita de refeições** | Obrigatório | $\sum \text{receita\_eur}$ | EUR | Faturação nominal da venda de refeições, sem subsídios. *Nota:* $\text{receita} - \text{custo direto}$ não representa o lucro da unidade. | Soma aditiva em `EUR` (2 casas decimais). |
| **6** | **Desvio percentual da previsão** | **Adicional 1** | $100 \times \dfrac{\sum \text{refeicoes\_servidas} - \sum \text{refeicoes\_previstas}}{\sum \text{refeicoes\_previstas}}$ | % | Mede o viés direcional do planeamento: **valor negativo ($< 0$)** significa que se previu mais procura do que a real (sobreprevisão, associada a excesso de produção); positivo significa subprevisão. | Se $\sum \text{refeicoes\_previstas} = 0$, `NULLIF` devolve `NULL` (**"n/a"**). |
| **7** | **Taxa de aproveitamento de excedentes** | **Adicional 2** | $100 \times \dfrac{\sum \text{sobra\_aproveitada\_kg}}{\sum \text{sobra\_aproveitada\_kg} + \sum \text{desperdicio\_kg}}$ | % | Fração dos alimentos preparados e não servidos (excedentes) que foi encaminhada para aproveitamento/doação externa em vez de descartada. Maior é melhor. | Quando não há excedentes ($\text{sobra} + \text{desperdício} = 0$), devolve `NULL` (**"n/a"**). |

**Indicadores complementares de diagnóstico na interface web:** Para enriquecer a leitura do Indicador 6 sem ambiguidade na defesa, a API e as páginas disponibilizam ainda o **Erro absoluto de previsão** ($100 \times \sum |\text{servidas} - \text{previstas}| / \sum \text{previstas}$, em `%`, onde desvios positivos e negativos não se anulam) e o **Desperdício por refeição servida** ($1000 \times \sum \text{desperdicio\_kg} / \sum \text{refeicoes\_servidas}$, em `g/refeição`).

**Regra estrita de agregação:** Em todos os níveis de análise (rede, campus, tipologia, unidade, mês, ano letivo ou período), os rácios e custos unitários (Indicadores 3, 4, 6 e 7) são **sempre calculados a partir da razão das somas filtradas** ($\sum \text{numerador} / \sum \text{denominador}$), e **nunca** pela média aritmética simples das taxas de cada serviço individual. Da mesma forma, os **16 serviços concluídos válidos com zero refeições servidas** não são excluídos: permanecem no data mart para não subestimar custos diretos nem massas preparadas/desperdiçadas, gerando `NULL` ("n/a") apenas quando um indicador de denominador zero é consultado isoladamente sobre esses registos.

### 2.2 Metas analíticas e pressupostos

Com base na distribuição empírica dos dados sintéticos fornecidos (2023–2026), foram formalizadas três metas de referência para semáforos visuais e linhas de corte nos dashboards:

| Indicador avaliado | Valor global da rede | Intervalo entre unidades (melhor – pior) | Meta definida | Justificação analítica |
|---|---|---|---|---|
| **Taxa de desperdício** | **5,50 %** | 2,83 % (`U014`) – 6,88 % (`U015`) | **< 5,00 %** | Exige uma redução de ~0,5 p.p. na média da rede, patamar já comprovadamente atingível por 6 unidades da própria organização. |
| **Aproveitamento de excedentes** | **42,90 %** | 64,22 % (`U014`) – 32,05 % (`U015`) | **≥ 40,00 %** | Garante que pelo menos dois quintos do excedente alimentar evitam o descarte; separa claramente as 6 unidades piores (< 40 %) das restantes. |
| **Erro absoluto de previsão** | **8,12 %** *(desvio c/ sinal: −3,22 %)* | 7,1 % (`U014`) – 8,6 % (`U002`) | **≤ 8,00 %** | Aplicada à magnitude absoluta do erro: no desvio com sinal (−2,40 % a −4,40 %), erros positivos e negativos compensam-se parcialmente, pelo que o limiar de 8 % só discrimina eficazmente as unidades quando medido em erro absoluto. |

**Pressupostos assumidos:**
1. **Calendário académico (`dim_calendario_academico`):** As pausas de Natal (23/12 a 02/01) e de verão (01/08 a 31/08) foram **observadas diretamente nos dados** (zero serviços nas cantinas centrais e refeitórios nesses períodos em todos os anos, operando apenas as residências). Já as datas exatas de transição entre períodos de **Aulas** e de **Exames** não são observáveis nas fontes operacionais e constituem **pressupostos do grupo**, modelados segundo o calendário típico do ensino superior português e explicitamente identificados no atributo `fonte_definicao`.
2. **Cobertura temporal diferenciada:** A análise considera a data real de abertura de cada unidade; em particular, a unidade `U014` (Refeitório Alentejo) só iniciou atividade a `2024-09-02` (477 serviços válidos), pelo que comparações de totais absolutos devem ser sempre acompanhadas por taxas relativas e volume de refeições.
3. **Valores financeiros nominais:** Receitas e custos diretos são analisados a preços correntes de cada ano (sem ajustamento de inflação ou decomposição de IVA), e as sobras aproveitadas saem do circuito do serviço sem reentrar como produção noutro registo.

---

## 3. Análise dos Resultados: Três Conclusões para o Decisor

A exploração integrada dos **27 441 serviços válidos** (9 030 437 refeições servidas e 302 300,708 kg de desperdício) através da aplicação web permite sustentar **três conclusões principais** para apoiar a decisão da coordenação.

### Conclusão 1 – Seis unidades reduziram estruturalmente o desperdício em cerca de 3 p.p. a partir de janeiro de 2025; a prioridade estratégica é replicar essas práticas nas restantes dez
Na visão global por ano civil, a taxa de desperdício da rede desceu de **5,93 % (2023)** e **6,05 % (2024)** para **4,91 % (2025)** e **5,02 % (2026)**. Contudo, ao analisar a série mensal unidade a unidade na página *Evolução temporal* (granularidade *Mês*), descobre-se que esta melhoria da rede não foi generalizada: resultou quase exclusivamente de uma **quebra abrupta e sustentada de cerca de 3 pontos percentuais a partir de janeiro de 2025 em apenas seis unidades**, transversal às três tipologias e às duas origens de dados:

| Unidade | Tipologia (Origem) | Taxa desperdício 2023–24 | Taxa desperdício 2025–26 | Variação | Aproveitamento 2023–24 | Aproveitamento 2025–26 |
|---|---|---|---|---|---|---|
| **U016 – Residência Ria Formosa** | `RESIDENCIA` (`CSV_LOCAL`) | 6,94 % | **3,79 %** | **−3,15 p.p.** | 32,5 % | **50,2 %** |
| **U008 – Residência Mondego** | `RESIDENCIA` (`MYSQL`) | 6,78 % | **3,68 %** | **−3,10 p.p.** | 31,6 % | **50,0 %** |
| **U011 – Cantina Tejo** | `CENTRAL` (`MYSQL`) | 5,68 % | **2,65 %** | **−3,04 p.p.** | 44,5 % | **62,1 %** |
| **U001 – Cantina Minho** | `CENTRAL` (`MYSQL`) | 6,19 % | **3,23 %** | **−2,96 p.p.** | 37,9 % | **56,2 %** |
| **U005 – Cantina Ria** | `CENTRAL` (`MYSQL`) | 5,30 % | **2,37 %** | **−2,93 p.p.** | 49,8 % | **67,8 %** |
| **U014 – Refeitório Alentejo** | `REFEITORIO` (`MYSQL`) | 5,03 % | **2,33 %** | **−2,70 p.p.** | 49,2 % | **68,7 %** |
| *Restantes 10 unidades* | *Todas (`MYSQL`)* | *estável* | *estável* | *−0,52 a +0,62 p.p.* | *estável* | *sem alteração relevante* |

- **Cuidado com o volume e limites dos dados:** Um menor desperdício absoluto numa unidade pequena não prova, por si só, maior eficiência — por exemplo, a `U014` tem apenas 2 185,2 kg de desperdício total porque é um refeitório pequeno e só abriu em setembro de 2024 (477 serviços; 128 885 refeições). Porém, a sua eficiência confirma-se pela **taxa relativa** (2,33 % em 2025–26) e repete-se em cantinas centrais de grande escala como a `U005` (812 310 refeições servidas; 2,37 % em 2025–26).
- **Apoio à decisão:** Como os dados operacionais não registam a causa organizacional desta mudança em janeiro de 2025 (hipótese: introdução piloto de parcerias de doação de excedentes e/ou confeção faseada, visto que o aproveitamento subiu ~18 p.p. em simultâneo), o decisor deve auditar o procedimento adotado nestas 6 unidades — nota-se que sem a integração do CSV a melhoria da `U016` nem sequer seria visível — e **estendê-lo às 10 unidades que permaneceram estagnadas**.

### Conclusão 2 – As intervenções imediatas devem focar-se em cinco unidades acima da meta (`U015`, `U007`, `U002`, `U009` e `U010`), dando prioridade às três cantinas centrais pelo seu peso no volume total
Filtrando os anos mais recentes (**2025 e 2026**) nas páginas *Comparação de unidades* e *Previsão vs desperdício*, identificam-se imediatamente **cinco unidades** que não melhoraram, ultrapassam largamente a meta de 5 % de desperdício e falham também a meta de 40 % de aproveitamento de excedentes (situando-se entre 32 % e 38 %):
1. **`U015` – Cantina Ria Formosa (`CENTRAL`):** **7,21 %** de taxa de desperdício em 2025–26 (6,88 % no acumulado histórico; 826 714 refeições servidas; **34 678,1 kg** desperdiçados);
2. **`U007` – Cantina Mondego (`CENTRAL`):** **6,73 %** em 2025–26 (6,87 % histórico; 863 376 refeições servidas; **36 281,7 kg** desperdiçados);
3. **`U002` – Refeitório Minho (`REFEITORIO`):** **6,61 %** em 2025–26 (6,46 % histórico; 189 888 refeições servidas; 7 525,1 kg desperdiçados);
4. **`U009` – Cantina Pinhal (`CENTRAL`):** **6,53 %** em 2025–26 (6,28 % histórico; 691 298 refeições servidas; **26 640,0 kg** desperdiçados);
5. **`U010` – Refeitório Pinhal (`REFEITORIO`):** **6,23 %** em 2025–26 (6,50 % histórico; 189 346 refeições servidas; 7 529,3 kg desperdiçados).

- **Ponderação entre eficiência relativa e escala operacional:** Embora os refeitórios `U002` e `U010` sejam tão ineficientes em termos percentuais quanto as piores cantinas centrais, cada um representa ~189 mil refeições. Em contraste, as três cantinas centrais **`U015`, `U007` e `U009`** servem entre 691 mil e 863 mil refeições cada e acumulam, só as três, **97 599,8 kg de comida descartada — quase um terço (32,3 %) de todo o desperdício da rede de 16 unidades**.
- **Apoio à decisão:** O plano de intervenção deve atuar em duas vagas: **1.ª prioridade imediata em `U015`, `U007` e `U009`** (onde cada ponto percentual reduzido poupa dezenas de toneladas de alimentos), seguida da **2.ª vaga nos refeitórios `U002` e `U010`** (aplicando o modelo de referência da `U014`).

### Conclusão 3 – A tipologia, o período e o calendário académico quase não explicam o desperdício (exigindo gestão por unidade), e a subida de +24 % no custo por refeição decorre sobretudo de fatores externos ao desperdício
Ao comparar os grandes agregados estruturais no data mart, verifica-se uma estabilidade quase total da taxa de desperdício:
- **Por tipologia:** `REFEITORIO` **5,35 %**, `RESIDENCIA` **5,50 %** e `CENTRAL` **5,52 %** (amplitude de apenas 0,17 p.p.);
- **Por período de serviço:** Almoço (`ALM`) **5,53 %** vs. Jantar (`JAN`) **5,45 %** (diferença de 0,08 p.p.);
- **Por fase do calendário académico:** Aulas **5,53 %**, Exames **5,45 %** e Férias **5,47 %** (diferença máxima de 0,08 p.p., devendo ainda ter-se em conta o *efeito de composição*: nas férias encerram cantinas centrais e refeitórios, pelo que o indicador reflete apenas residências).
- Em paralelo, o **desvio da previsão é sistematicamente negativo em toda a rede (−3,22 %, com erro absoluto de 8,12 %)**, mostrando uma tendência estrutural para prever e confecionar acima das refeições servidas em todas as unidades (de −2,40 % na `U006` a −4,40 % na `U014`). Curiosamente, unidades como a `U014` (−4,40 %) e a `U005` (−3,88 %) têm desvios negativos acima da média e, mesmo assim, alcançam as **menores taxas de desperdício da rede** graças ao elevado aproveitamento de sobras (> 56 %).

Finalmente, o cruzamento financeiro revela um facto crítico para o controlo orçamental: o **custo direto por refeição servida aumentou +24,2 % entre 2023 e 2026** — subindo continuamente de **2,28 € (2023)** para **2,48 € (2024)**, **2,63 € (2025)** e **2,83 € (2026)** — **mesmo depois de a taxa de desperdício da rede ter caído mais de 1 p.p. em 2025–2026**.
- **Apoio à decisão:**
  1. Não aplicar cortes percentuais uniformes por época académica, tipologia ou refeição: **as metas e correções de confeção têm de ser geridas ao nível individual de cada unidade**;
  2. Separar, na avaliação de desempenho dos gestores locais, as metas físicas de desperdício (em `%` e `kg`) da evolução do custo unitário em euros, pois este último é dominado por fatores exógenos (como a inflação dos géneros alimentares) que a redução do desperdício, isoladamente, não consegue neutralizar.

---

## 4. Limitações de Negócio e Reflexão Crítica do Grupo

### 4.1 Limitações analíticas dos dados e do modelo
Para além das notas técnicas descritas pelo Elemento A (dados sintéticos, extração completa em lote e código frontend gerado com apoio de LLM local e revisto pelo grupo), o decisor deve considerar quatro limitações de interpretação:
1. **Refeições servidas ≠ procura potencial total:** Quando uma cantina esgota um prato ou atinge o limite operacional, a **procura não satisfeita (rutura)** não fica registada. Assim, um desvio de previsão próximo de zero não garante planeamento perfeito se tiver ocorrido esgotamento de refeições.
2. **Pressupostos no calendário académico e efeito de composição:** Apenas as férias de Natal e de agosto foram observadas empiricamente nos dados; a fronteira entre aulas e exames é um pressuposto do grupo. Além disso, comparar *Férias* com *Aulas* sem filtrar `tipologia = RESIDENCIA` mistura tipologias distintas, pois cantinas e refeitórios fecham nas férias.
3. **Ausência de detalhe por ementa, prato ou causa operacional:** A granularidade é o serviço completo (unidade × data × período), não permitindo distinguir se o desperdício provém de sopa, prato principal ou acompanhamento, nem identificar nos dados a causa concreta da melhoria observada em 6 unidades em janeiro de 2025.
4. **Âmbito estrito do desperdício e das margens financeiras:** O desperdício medido restringe-se a alimentos confecionados não servidos e descartados (excluindo restos deixados nos pratos pelos estudantes e perdas de preparação), e a diferença entre receita e custo direto exclui subsídios sociais, pessoal, água, gás/eletricidade e amortizações, não podendo ser lida como lucro ou prejuízo da unidade.

### 4.2 Reflexão sobre dificuldades, decisões revistas e aprendizagens
- **Principais dificuldades sentidas:**
  - Garantir uma harmonização sem perda de precisão nem escolhas arbitrárias no ficheiro CSV da unidade `U016`, que continha 15 tipos distintos de anomalias deliberadas (datas impossíveis como `31/02/2025`, valores com espaços, contagens decimais, balanços de massa fora da tolerância de 10 g e pares de registos com o mesmo identificador mas receitas contraditórias);
  - Alinhar rigorosamente os nomes dos campos JSON, o tratamento de valores `NULL` ("não aplicável") e a agregação a partir dos totais filtrados entre as consultas SQL Server, a API FastAPI e o código JavaScript/Chart.js gerado pelo modelo local no Ollama.
- **Decisões revistas ao longo do projeto:**
  1. **Inclusão da 5.ª dimensão (`dw.dim_calendario_academico`):** Inicialmente a análise temporal apoiava-se apenas no calendário civil (`dim_tempo`). Após o acompanhamento em aula, revimos o modelo em estrela para separar o calendário académico numa dimensão própria (devido ao ano letivo cruzar dois anos civis e ter granularidade ao período), documentando explicitamente em `fonte_definicao` o que foi observado nos dados versus pressuposto;
  2. **Rastreabilidade do ETL fora do esquema analítico:** Numa primeira versão existiam tabelas de controlo na própria base de dados; decidimos movê-las para ficheiros auditáveis (`etl/saida/execucoes.csv` e `rejeitados_<data>.csv`) para manter a base `CampusAlimentarDM` exclusivamente dedicada às 6 tabelas do modelo em estrela;
  3. **Reformulação da meta de previsão e mudança para a Modalidade B (Web App + API):** Ao verificar nos dados que o desvio médio com sinal (−3,22 %) ocultava erros de sinais opostos e já ficava abaixo de 8 % em todas as unidades, passámos a avaliar a meta de `≤ 8 %` sobre o **erro absoluto de previsão** (8,12 % na rede). Optámos também pela aplicação web com FastAPI e geração assistida por Ollama, revendo manualmente o código gerado para assegurar conformidade total com as consultas SQL de referência.
- **Principais aprendizagens:**
  O projeto consolidou na prática como a qualidade de um sistema de apoio à decisão depende da defesa em profundidade: regras de validação e quarentena explícitas no ETL, tipos exatos (`DECIMAL`) e restrições de unicidade (`UK1` por origem+id e `UK2` por unidade+data+período) no modelo em estrela, cálculo de rácios sempre sobre somas filtradas (`NULLIF`), princípio do menor privilégio na API (`campus_leitura` apenas com `SELECT`) e revisão crítica humana sobre qualquer artefacto gerado por ferramentas de Inteligência Artificial.

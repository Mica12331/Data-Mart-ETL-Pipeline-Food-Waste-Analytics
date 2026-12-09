# Anexo A – Prompts utilizados com o Ollama (geração das páginas web)

Ferramenta: **Ollama** (modelo local). Cada pedido enviou ao modelo, como mensagem de sistema, a especificação comum (`webapp/ollama/especificacao_comum.md`: regras, esqueleto HTML, funções da biblioteca `comum.js` e contrato da API com exemplos de JSON reais) e, como mensagem do utilizador, o prompt da página indicado abaixo. Os pedidos e as respostas completos estão em `webapp/ollama/registo/`.

Todo o código gerado foi revisto e testado pelo grupo; as correções manuais estão assinaladas no relatório.

## 2026-12-09 18:18 · index · modelo `qwen2.5-coder:7b`

- **Finalidade:** Gerar a página inicial (7 indicadores e unidades onde agir primeiro)
- **Duração:** 833 s
- **Ficheiros:** `webapp/ollama/registo/20261209_180437_index_pedido.json`, `webapp/ollama/registo/20261209_180437_index_resposta.md`
- **Verificação automática:** sem avisos

Prompt da página:

```text
Ficheiro: index.html
Título da página: Início

Objetivo: página inicial. Mostra num relance os 7 indicadores para os filtros escolhidos e aponta as unidades onde agir primeiro.

Conteúdo, por esta ordem, dentro de <main> (depois do <div id="filtros">):
1. <div class="caixa"> com 3 linhas de texto fixo: o decisor ("Coordenador(a) de Planeamento de Produção e Sustentabilidade Alimentar"), a decisão ("ajustar os volumes de confeção por unidade, tipologia, período e época do ano") e a pergunta de negócio (ver especificação).
2. <h2>Indicadores</h2> e <div id="cartoes"></div>: chamar Campus.api("/api/indicadores", filtros) e Campus.cartoes(document.getElementById("cartoes"), resposta.indicadores). Por baixo, <p class="nota" id="n-servicos"> com o texto "Calculado sobre N serviços concluídos e válidos.", onde N = resposta.indicadores.servicos formatado com Campus.num.
3. <h2>Onde agir primeiro</h2> e uma <table class="dados" id="top"> dentro de <div class="tabela-scroll">: chamar Campus.api("/api/comparacao", {...filtros, dimensao: "unidade"}); ordenar os grupos por taxa_desperdicio_pct decrescente (null no fim) e mostrar as 5 primeiras unidades. Colunas: Unidade (chave + " – " + rotulo), Tipologia, Taxa de desperdício, Desvio da previsão, Aproveitamento de excedentes, Refeições servidas. Formatar com Campus.formatar(campo, valor). Marcar com class="realce" as linhas com taxa_desperdicio_pct acima da taxa da rede (resposta do ponto 2).
4. <h2>Como usar</h2> e uma lista <ul> com uma linha por página do menu: Evolução temporal (tendência ao longo do tempo), Comparação de unidades (ranking por qualquer indicador), Previsão vs desperdício (unidades que preveem pior e desperdiçam mais). Os links mantêm os filtros: usar Campus.PAGINAS e window.location.search.

Os pedidos dos pontos 2 e 3 são feitos dentro de atualizar(filtros), cada um com o seu try/catch.
```

## 2026-12-09 18:42 · evolucao · modelo `qwen2.5-coder:7b`

- **Finalidade:** Gerar a página de evolução temporal dos indicadores
- **Duração:** 1466 s
- **Ficheiros:** `webapp/ollama/registo/20261209_181830_evolucao_pedido.json`, `webapp/ollama/registo/20261209_181830_evolucao_resposta.md`
- **Verificação automática:** sem avisos

Prompt da página:

```text
Ficheiro: evolucao.html
Título da página: Evolução temporal

Objetivo: mostrar como os indicadores evoluem no tempo, para ver tendências e épocas do ano com mais desperdício.

Conteúdo, por esta ordem, dentro de <main> (depois do <div id="filtros">):
1. <div class="controlo"> com um <select id="granularidade"> com as opções: mes ("Mês", selecionada), semestre ("Semestre"), ano ("Ano civil"), ano_letivo ("Ano letivo"), dia ("Dia"). Quando muda, volta a desenhar com os filtros atuais (guardar os últimos filtros numa variável).
2. <div class="grelha-2"> com 2 painéis (<div class="painel"><h3>…</h3><div class="grafico"><canvas id="…"></canvas></div></div>):
   a. "Taxa de desperdício e aproveitamento de excedentes (%)": gráfico de linhas com 2 séries (taxa_desperdicio_pct e aproveitamento_excedentes_pct) e 2 eixos y (y à esquerda para a taxa, y1 à direita para o aproveitamento). Linha horizontal tracejada da meta de 5 % no eixo y (dataset extra com o valor 5 em todos os pontos, borderDash [6,4], sem pontos).
   b. "Desvio da previsão (%)": gráfico de barras de desvio_previsao_pct; barras negativas a vermelho (#c53030), positivas a verde (#2f855a). Título do eixo y: "% (negativo = previu-se a mais)".
3. Um painel largo "Refeições servidas e desperdício (kg)": gráfico de barras refeicoes_servidas (eixo y) com uma linha desperdicio_kg (eixo y1 à direita).
4. <h2>Valores</h2> e uma tabela <table class="dados"> dentro de <div class="tabela-scroll"> com uma linha por período e as colunas: Período, Serviços, e os 7 indicadores (usar Campus.INDICADORES para os cabeçalhos e Campus.formatar para os valores).

Dados: um só pedido Campus.api("/api/evolucao", {...filtros, granularidade: valor do select}). O eixo x usa o campo "periodo" de cada elemento de "series". Valores null aparecem como falhas no gráfico (Chart.js já trata null) e "n/a" na tabela.
Nos tooltips, formatar com Campus.formatar(campo, valor).
```

## 2026-12-09 18:58 · comparacao · modelo `qwen2.5-coder:7b`

- **Finalidade:** Gerar a página de comparação de unidades e outros grupos
- **Duração:** 936 s
- **Ficheiros:** `webapp/ollama/registo/20261209_184255_comparacao_pedido.json`, `webapp/ollama/registo/20261209_184255_comparacao_resposta.md`
- **Verificação automática:** sem avisos

Prompt da página:

```text
Ficheiro: comparacao.html
Título da página: Comparação de unidades

Objetivo: comparar unidades (ou tipologias, campus, períodos, origens, fases académicas) num indicador escolhido e ver quem está acima ou abaixo da média da rede.

Conteúdo, por esta ordem, dentro de <main> (depois do <div id="filtros">):
1. <div class="controlo"> com dois selects:
   a. <select id="dimensao">: unidade ("Unidade", selecionada), tipologia ("Tipologia"), campus ("Campus"), periodo ("Período"), origem ("Origem"), fase_academica ("Fase académica"), periodo_academico ("Período académico"), estacao ("Estação do ano"), dia_semana ("Dia da semana").
   b. <select id="indicador">: um <option> por cada elemento de Campus.TODOS (value = campo, texto = nome); selecionado por omissão: taxa_desperdicio_pct.
   Quando qualquer um muda, voltar a desenhar com os últimos filtros.
2. <div class="caixa" id="media"> com o texto "Valor da rede com estes filtros: X", com X = indicadores[indicador] de Campus.api("/api/indicadores", filtros), formatado.
3. Um painel <div class="painel"><h3 id="titulo-grafico"></h3><div class="grafico alto"><canvas id="ranking"></canvas></div></div>: gráfico de barras HORIZONTAIS (indexAxis: "y") com um grupo por barra, ordenado do pior para o melhor segundo Campus.indicador(campo).melhor ("menor" = maior valor primeiro; "maior" = menor valor primeiro; null = ordem decrescente). Rótulo de cada barra: chave + " – " + rotulo (para unidades) ou rotulo (restantes). Barras acima da média da rede a #c8553d e as restantes a #1f4e6b quando melhor = "menor"; inverso quando melhor = "maior"; quando melhor = null, todas #1f4e6b. Linha de referência da média: dataset do tipo "line" não é adequado em barras horizontais, por isso indicar a média só na caixa do ponto 2 e na legenda do título. Grupos com valor null ficam no fim, sem barra.
4. <h2>Todos os indicadores</h2> e tabela <table class="dados"> dentro de <div class="tabela-scroll">: uma linha por grupo (mesma ordem do gráfico), colunas: Grupo, Serviços e os 7 indicadores (Campus.INDICADORES) mais os 2 complementares (Campus.COMPLEMENTARES), formatados com Campus.formatar. Linhas com o indicador escolhido pior que a média da rede: class="realce".

Dados: Campus.api("/api/comparacao", {...filtros, dimensao}) e Campus.api("/api/indicadores", filtros), pedidos em paralelo com Promise.all.
```

## 2026-12-09 19:18 · previsao e revisão integral do código gerado (`qwen2.5-coder:7b`)

- **Pedido enviado:** `webapp/ollama/registo/20261209_185831_previsao_pedido.json` (`webapp/ollama/paginas/4_previsao.md`).
- **Nota de execução e revisão manual pelo grupo (conforme Secção 7 do Enunciado):**
  1. As páginas `index.html`, `evolucao.html` e `comparacao.html` foram geradas localmente pelo modelo `qwen2.5-coder:7b` (respostas originais preservadas em `webapp/ollama/registo/*_resposta.md`) e posteriormente revistas e corrigidas pelo grupo:
     - Em `index.html`: corrigido o link `previsao_desperdicio.html` para `previsao.html`, garantida a propagação da *query string* de filtros nos links e separados os blocos `try/catch` de indicadores e tabela;
     - Em `evolucao.html`: integrada a linha tracejada da meta de 5 % como 3.º *dataset* do próprio gráfico (o modelo invocava `Campus.novoGrafico` duas vezes no mesmo `<canvas>`, substituindo as séries) e corrigidos os nomes de campos passados a `Campus.formatar`;
     - Em `comparacao.html`: corrigido o acesso a `respInd.indicadores[campo]`, removido o acesso inválido `Campus.indicador(dimensao).rotulo`, adicionados os *listeners* de alteração dos seletores e aplicada a ordenação do pior para o melhor com `null` no final.
  2. A geração local em CPU de `previsao.html` (iniciada às 18:58) foi interrompida aos ~20 minutos por restrição de bateria do portátil, tendo a página `previsao.html` sido concluída e validada manualmente a partir da mesma especificação (`4_previsao.md` e `especificacao_comum.md`), cumprindo integralmente todas as verificações automáticas (`sem avisos`).

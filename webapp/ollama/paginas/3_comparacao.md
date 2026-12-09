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

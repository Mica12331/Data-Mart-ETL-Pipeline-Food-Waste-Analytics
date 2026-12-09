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

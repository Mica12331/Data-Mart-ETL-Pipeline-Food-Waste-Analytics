Ficheiro: index.html
Título da página: Início

Objetivo: página inicial. Mostra num relance os 7 indicadores para os filtros escolhidos e aponta as unidades onde agir primeiro.

Conteúdo, por esta ordem, dentro de <main> (depois do <div id="filtros">):
1. <div class="caixa"> com 3 linhas de texto fixo: o decisor ("Coordenador(a) de Planeamento de Produção e Sustentabilidade Alimentar"), a decisão ("ajustar os volumes de confeção por unidade, tipologia, período e época do ano") e a pergunta de negócio (ver especificação).
2. <h2>Indicadores</h2> e <div id="cartoes"></div>: chamar Campus.api("/api/indicadores", filtros) e Campus.cartoes(document.getElementById("cartoes"), resposta.indicadores). Por baixo, <p class="nota" id="n-servicos"> com o texto "Calculado sobre N serviços concluídos e válidos.", onde N = resposta.indicadores.servicos formatado com Campus.num.
3. <h2>Onde agir primeiro</h2> e uma <table class="dados" id="top"> dentro de <div class="tabela-scroll">: chamar Campus.api("/api/comparacao", {...filtros, dimensao: "unidade"}); ordenar os grupos por taxa_desperdicio_pct decrescente (null no fim) e mostrar as 5 primeiras unidades. Colunas: Unidade (chave + " – " + rotulo), Tipologia, Taxa de desperdício, Desvio da previsão, Aproveitamento de excedentes, Refeições servidas. Formatar com Campus.formatar(campo, valor). Marcar com class="realce" as linhas com taxa_desperdicio_pct acima da taxa da rede (resposta do ponto 2).
4. <h2>Como usar</h2> e uma lista <ul> com uma linha por página do menu: Evolução temporal (tendência ao longo do tempo), Comparação de unidades (ranking por qualquer indicador), Previsão vs desperdício (unidades que preveem pior e desperdiçam mais). Os links mantêm os filtros: usar Campus.PAGINAS e window.location.search.

Os pedidos dos pontos 2 e 3 são feitos dentro de atualizar(filtros), cada um com o seu try/catch.

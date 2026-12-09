```html
<!DOCTYPE html>
<html lang="pt">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Comparação de unidades · Campus Alimentar</title>
  <link rel="stylesheet" href="comum.css">
  <script src="lib/chart.umd.min.js"></script>
  <script src="comum.js"></script>
</head>
<body>
  <div id="topo"></div>
  <main>
    <h2>Comparação de unidades</h2>
    <p class="nota">Compara unidades (ou tipologias, campus, períodos, origens, fases académicas) num indicador escolhido e veja quem está acima ou abaixo da média da rede.</p>
    <div id="filtros"></div>
    <div class="controlo">
      <label>Dimensão: <select id="dimensao">
        <option value="unidade">Unidade</option>
        <option value="tipologia">Tipologia</option>
        <option value="campus">Campus</option>
        <option value="periodo">Período</option>
        <option value="origem">Origem</option>
        <option value="fase_academica">Fase académica</option>
        <option value="periodo_academico">Período académico</option>
        <option value="estacao">Estação do ano</option>
        <option value="dia_semana">Dia da semana</option>
      </select></label>
      <label>Indicador: <select id="indicador">
        <option value="taxa_desperdicio_pct">Taxa de desperdício (%)</option>
        <option value="aproveitamento_excedentes_pct">Aproveitamento de excedentes (%)</option>
        <option value="erro_abs_previsao_pct">Erro absoluto de previsão (%)</option>
        <option value="desperdicio_kg">Desperdício (kg)</option>
        <option value="refeicoes_servidas">Refeições servidas</option>
        <option value="custo_direto_eur">Custo direto (€)</option>
        <option value="receita_eur">Receita (€)</option>
        <option value="desvio_previsao_pct">Desvio previsão (%)</option>
        <option value="aproveitamento_excedentes_pct">Aproveitamento de excedentes (%)</option>
      </select></label>
    </div>
    <div class="caixa" id="media"></div>
    <div class="painel">
      <h3 id="titulo-grafico"></h3>
      <div class="grafico alto">
        <canvas id="ranking"></canvas>
      </div>
    </div>
    <h2>Todos os indicadores</h2>
    <div class="tabela-scroll">
      <table class="dados">
        <thead>
          <tr>
            <th>Grupo</th>
            <th>Serviços</th>
            <th>Taxa de desperdício (%)</th>
            <th>Aproveitamento de excedentes (%)</th>
            <th>Erro absoluto de previsão (%)</th>
            <th>Desperdício (kg)</th>
            <th>Refeições servidas</th>
            <th>Custo direto (€)</th>
            <th>Receita (€)</th>
            <th>Desvio previsão (%)</th>
            <th>Aproveitamento de excedentes (%)</th>
          </tr>
        </thead>
        <tbody id="tabela-dados"></tbody>
      </table>
    </div>
  </main>
  <div class="rodape">SI2 2026/2027 · dados: data mart CampusAlimentarDM</div>
  <script>
    Campus.criarMenu(document.getElementById("topo"), "comparacao.html");
    Campus.criarFiltros(document.getElementById("filtros"), atualizar);

    async function atualizar(filtros) {
      try {
        const [comparacao, indicadores] = await Promise.all([
          Campus.api("/api/comparacao", { ...filtros, dimensao: document.getElementById("dimensao").value }),
          Campus.api("/api/indicadores", filtros)
        ]);

        const indicadorSelecionado = document.getElementById("indicador").value;
        const media = indicadores[indicadorSelecionado];
        document.getElementById("media").innerText = `Valor da rede com estes filtros: ${Campus.formatar(indicadorSelecionado, media)}`;

        const dimensao = document.getElementById("dimensao").value;
        const dimensaoRotulo = Campus.indicador(dimensao).rotulo;
        document.getElementById("titulo-grafico").innerText = `Ranking de ${dimensaoRotulo} por ${Campus.indicador(indicadorSelecionado).nome}`;

        const dadosGrafico = comparacao.grupos.map(grupo => ({
          chave: grupo.chave,
          rotulo: dimensao === "unidade" ? `${grupo.chave} – ${grupo.rotulo}` : grupo.rotulo,
          valor: grupo[indicadorSelecionado]
        }));

        const melhor = Campus.indicador(indicadorSelecionado).melhor;
        const cores = dadosGrafico.map(grupo => grupo.valor === null ? Campus.CORES[2] : melhor === "menor" ? (grupo.valor > media ? Campus.CORES[0] : Campus.CORES[1]) : (grupo.valor < media ? Campus.CORES[0] : Campus.CORES[1]));

        const configGrafico = {
          type: 'bar',
          indexAxis: 'y',
          data: {
            labels: dadosGrafico.map(grupo => grupo.rotulo),
            datasets: [{
              label: Campus.indicador(indicadorSelecionado).nome,
              data: dadosGrafico.map(grupo => grupo.valor),
              backgroundColor: cores
            }]
          },
          options: {
            scales: {
              x: {
                beginAtZero: true
              }
            },
            plugins: {
              legend: {
                display: false
              }
            }
          }
        };

        Campus.novoGrafico(document.getElementById("ranking"), configGrafico);

        const tabelaDados = document.getElementById("tabela-dados");
        tabelaDados.innerHTML = "";
        comparacao.grupos.forEach(grupo => {
          const tr = document.createElement("tr");
          tr.innerHTML = `
            <td>${grupo.chave} – ${grupo.rotulo}</td>
            <td>${Campus.formatar("servicos", grupo.servicos)}</td>
            <td>${Campus.formatar("taxa_desperdicio_pct", grupo.taxa_desperdicio_pct)}</td>
            <td>${Campus.formatar("aproveitamento_excedentes_pct", grupo.aproveitamento_excedentes_pct)}</td>
            <td>${Campus.formatar("erro_abs_previsao_pct", grupo.erro_abs_previsao_pct)}</td>
            <td>${Campus.formatar("desperdicio_kg", grupo.desperdicio_kg)}</td>
            <td>${Campus.formatar("refeicoes_servidas", grupo.refeicoes_servidas)}</td>
            <td>${Campus.formatar("custo_direto_eur", grupo.custo_direto_eur)}</td>
            <td>${Campus.formatar("receita_eur", grupo.receita_eur)}</td>
            <td>${Campus.formatar("desvio_previsao_pct", grupo.desvio_previsao_pct)}</td>
            <td>${Campus.formatar("aproveitamento_excedentes_pct", grupo.aproveitamento_excedentes_pct)}</td>
          `;
          if (grupo[indicadorSelecionado] < media) {
            tr.classList.add("realce");
          }
          tabelaDados.appendChild(tr);
        });
      } catch (erro) {
        Campus.mostrarErro(document.getElementById("filtros"), erro);
      }
    }
  </script>
</body>
</html>
```
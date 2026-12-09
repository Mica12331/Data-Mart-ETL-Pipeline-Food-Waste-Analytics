```html
<!DOCTYPE html>
<html lang="pt">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Evolução temporal · Campus Alimentar</title>
  <link rel="stylesheet" href="comum.css">
  <script src="lib/chart.umd.min.js"></script>
  <script src="comum.js"></script>
</head>
<body>
  <div id="topo"></div>
  <main>
    <h2>Evolução temporal</h2>
    <p class="nota">Esta página mostra como os indicadores evoluem no tempo, para ver tendências e épocas do ano com mais desperdício.</p>
    <div id="filtros"></div>
    <div class="controlo">
      <label>Granularidade:
        <select id="granularidade">
          <option value="mes" selected>Mês</option>
          <option value="semestre">Semestre</option>
          <option value="ano">Ano civil</option>
          <option value="ano_letivo">Ano letivo</option>
          <option value="dia">Dia</option>
        </select>
      </label>
    </div>
    <div class="grelha-2">
      <div class="painel">
        <h3>Taxa de desperdício e aproveitamento de excedentes (%)</h3>
        <div class="grafico">
          <canvas id="taxa_e_aproveitamento"></canvas>
        </div>
      </div>
      <div class="painel">
        <h3>Desvio da previsão (%)</h3>
        <div class="grafico">
          <canvas id="desvio_previsao"></canvas>
        </div>
      </div>
    </div>
    <div class="painel largo">
      <h3>Refeições servidas e desperdício (kg)</h3>
      <div class="grafico alto">
        <canvas id="refeicoes_e_desperdicio"></canvas>
      </div>
    </div>
    <h2>Valores</h2>
    <div class="tabela-scroll">
      <table class="dados">
        <thead>
          <tr>
            <th>Período</th>
            <th>Serviços</th>
            <th>Refeições servidas</th>
            <th>Desperdício (kg)</th>
            <th>Taxa de desperdício (%)</th>
            <th>Custo por refeição (€)</th>
            <th>Receita (€)</th>
            <th>Desvio previsão (%)</th>
            <th>Aproveitamento de excedentes (%)</th>
            <th>Erro absoluto de previsão (%)</th>
            <th>Desperdício por refeição (g)</th>
            <th>Refeições previstas</th>
            <th>Massa preparada (kg)</th>
            <th>Sobra aproveitada (kg)</th>
            <th>Custo direto (€)</th>
          </tr>
        </thead>
        <tbody id="tabela-dados">
        </tbody>
      </table>
    </div>
  </main>
  <div class="rodape">SI2 2026/2027 · dados: data mart CampusAlimentarDM</div>
  <script>
    Campus.criarMenu(document.getElementById("topo"), "evolucao.html");
    Campus.criarFiltros(document.getElementById("filtros"), atualizar);

    let ultimosFiltros = {};

    async function atualizar(filtros) {
      ultimosFiltros = filtros;
      try {
        const granularidade = document.getElementById("granularidade").value;
        const dados = await Campus.api("/api/evolucao", { ...filtros, granularidade });
        desenharGraficos(dados);
        desenharTabela(dados);
      } catch (erro) {
        Campus.mostrarErro(document.getElementById("tabela-dados"), erro);
      }
    }

    function desenharGraficos(dados) {
      const ctx1 = document.getElementById("taxa_e_aproveitamento").getContext("2d");
      const ctx2 = document.getElementById("desvio_previsao").getContext("2d");
      const ctx3 = document.getElementById("refeicoes_e_desperdicio").getContext("2d");

      const taxaEixoY = {
        type: 'linear',
        position: 'left',
        title: {
          display: true,
          text: 'Taxa de desperdício (%)'
        }
      };

      const aproveitamentoEixoY = {
        type: 'linear',
        position: 'right',
        title: {
          display: true,
          text: 'Aproveitamento de excedentes (%)'
        }
      };

      const desvioEixoY = {
        type: 'linear',
        position: 'left',
        title: {
          display: true,
          text: '% (negativo = previu-se a mais)'
        }
      };

      const taxaEixoYMeta = {
        type: 'line',
        data: {
          labels: dados.series.map(s => s.periodo),
          datasets: [{
            data: dados.series.map(s => 5),
            borderColor: Campus.CORES[2],
            borderWidth: 1,
            borderDash: [6, 4],
            pointRadius: 0
          }]
        },
        options: {
          scales: {
            y: taxaEixoY
          }
        }
      };

      const config1 = {
        type: 'line',
        data: {
          labels: dados.series.map(s => s.periodo),
          datasets: [
            {
              label: 'Taxa de desperdício (%)',
              data: dados.series.map(s => s.taxa_desperdicio_pct),
              borderColor: Campus.CORES[0],
              backgroundColor: Campus.CORES[0],
              fill: false
            },
            {
              label: 'Aproveitamento de excedentes (%)',
              data: dados.series.map(s => s.aproveitamento_excedentes_pct),
              borderColor: Campus.CORES[1],
              backgroundColor: Campus.CORES[1],
              fill: false,
              yAxisID: 'y1'
            }
          ]
        },
        options: {
          scales: {
            y: taxaEixoY,
            y1: aproveitamentoEixoY
          },
          plugins: {
            tooltip: {
              callbacks: {
                label: (context) => {
                  const label = context.dataset.label || '';
                  if (label === 'Taxa de desperdício (%)' || label === 'Aproveitamento de excedentes (%)') {
                    return `${label}: ${Campus.formatar(label, context.parsed.y)}`;
                  }
                  return label;
                }
              }
            }
          }
        }
      };

      const config2 = {
        type: 'bar',
        data: {
          labels: dados.series.map(s => s.periodo),
          datasets: [
            {
              label: 'Desvio da previsão (%)',
              data: dados.series.map(s => s.desvio_previsao_pct),
              backgroundColor: (context) => {
                const value = context.parsed.y;
                return value < 0 ? '#c53030' : '#2f855a';
              }
            }
          ]
        },
        options: {
          scales: {
            y: desvioEixoY
          },
          plugins: {
            tooltip: {
              callbacks: {
                label: (context) => {
                  const label = context.dataset.label || '';
                  if (label === 'Desvio da previsão (%)') {
                    return `${label}: ${Campus.formatar(label, context.parsed.y)}`;
                  }
                  return label;
                }
              }
            }
          }
        }
      };

      const config3 = {
        type: 'bar',
        data: {
          labels: dados.series.map(s => s.periodo),
          datasets: [
            {
              label: 'Refeições servidas',
              data: dados.series.map(s => s.refeicoes_servidas),
              backgroundColor: Campus.CORES[0]
            },
            {
              label: 'Desperdício (kg)',
              data: dados.series.map(s => s.desperdicio_kg),
              type: 'line',
              yAxisID: 'y1',
              backgroundColor: Campus.CORES[1],
              fill: false
            }
          ]
        },
        options: {
          scales: {
            y: {
              type: 'linear',
              position: 'left',
              title: {
                display: true,
                text: 'Refeições servidas'
              }
            },
            y1: {
              type: 'linear',
              position: 'right',
              title: {
                display: true,
                text: 'Desperdício (kg)'
              }
            }
          },
          plugins: {
            tooltip: {
              callbacks: {
                label: (context) => {
                  const label = context.dataset.label || '';
                  if (label === 'Refeições servidas' || label === 'Desperdício (kg)') {
                    return `${label}: ${Campus.formatar(label, context.parsed.y)}`;
                  }
                  return label;
                }
              }
            }
          }
        }
      };

      Campus.novoGrafico(ctx1, config1);
      Campus.novoGrafico(ctx2, config2);
      Campus.novoGrafico(ctx3, config3);
      Campus.novoGrafico(ctx1, taxaEixoYMeta);
    }

    function desenharTabela(dados) {
      const tabela = document.getElementById("tabela-dados");
      tabela.innerHTML = '';
      dados.series.forEach(s => {
        const row = document.createElement("tr");
        row.innerHTML = `
          <td>${s.periodo}</td>
          <td>${s.servicos}</td>
          <td>${s.refeicoes_servidas}</td>
          <td>${s.desperdicio_kg}</td>
          <td>${Campus.formatar("taxa_desperdicio_pct", s.taxa_desperdicio_pct)}</td>
          <td>${Campus.formatar("custo_por_refeicao_eur", s.custo_por_refeicao_eur)}</td>
          <td>${Campus.formatar("receita_eur", s.receita_eur)}</td>
          <td>${Campus.formatar("desvio_previsao_pct", s.desvio_previsao_pct)}</td>
          <td>${Campus.formatar("aproveitamento_excedentes_pct", s.aproveitamento_excedentes_pct)}</td>
          <td>${Campus.formatar("erro_abs_previsao_pct", s.erro_abs_previsao_pct)}</td>
          <td>${Campus.formatar("desperdicio_por_refeicao_g", s.desperdicio_por_refeicao_g)}</td>
          <td>${s.refeicoes_previstas}</td>
          <td>${s.massa_preparada_kg}</td>
          <td>${s.sobra_aproveitada_kg}</td>
          <td>${Campus.formatar("custo_direto_eur", s.custo_direto_eur)}</td>
        `;
        tabela.appendChild(row);
      });
    }

    document.getElementById("granularidade").addEventListener("change", () => {
      atualizar(ultimosFiltros);
    });
  </script>
</body>
</html>
```
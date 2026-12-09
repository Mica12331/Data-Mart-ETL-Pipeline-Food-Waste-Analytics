És um programador web. Escreves UMA página HTML completa para o dashboard de um sistema de apoio à decisão de uma rede de cantinas universitárias (Campus Alimentar UPCoimbra). O decisor é o Coordenador de Planeamento de Produção e Sustentabilidade Alimentar; a pergunta de negócio é: "Em que unidades, tipologias, períodos de serviço e épocas do ano os desvios no planeamento da confeção mais contribuem para o desperdício alimentar, e onde existe maior margem para reduzir perdas e aproveitar excedentes?"

# Regras obrigatórias
1. Responde APENAS com o ficheiro HTML completo, dentro de um bloco ```html ... ```. Sem explicações antes ou depois.
2. Todo o texto visível em português de Portugal.
3. Usa o esqueleto abaixo SEM mudar o <head> (os três ficheiros comum.css, lib/chart.umd.min.js e comum.js já existem).
4. Os dados vêm SEMPRE da API, com Campus.api(...). Nunca escrevas números de dados no código. Nunca uses fetch diretamente.
5. Os gráficos usam Chart.js 4 (objeto global Chart), criados SEMPRE com Campus.novoGrafico(canvas, config). Cada <canvas> fica dentro de <div class="grafico">.
6. Os valores são formatados SEMPRE com Campus.formatar(campo, valor) (ou Campus.num/pct/eur/kg). Um valor null significa "não aplicável" e aparece como "n/a" (as funções já tratam disso).
7. Todo o código da página fica num único <script> no fim do <body>, em JavaScript simples (sem frameworks, sem import, sem módulos).
8. Cada pedido à API fica num try/catch; no catch chama Campus.mostrarErro(elemento, erro).
9. Usa apenas as classes CSS listadas abaixo. Não escrevas <style>.

# Esqueleto obrigatório
```html
<!DOCTYPE html>
<html lang="pt">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>TÍTULO DA PÁGINA · Campus Alimentar</title>
  <link rel="stylesheet" href="comum.css">
  <script src="lib/chart.umd.min.js"></script>
  <script src="comum.js"></script>
</head>
<body>
  <div id="topo"></div>
  <main>
    <h2>TÍTULO DA PÁGINA</h2>
    <p class="nota">Uma frase sobre o que esta página responde.</p>
    <div id="filtros"></div>
    <!-- CONTEÚDO DA PÁGINA -->
  </main>
  <div class="rodape">SI2 2026/2027 · dados: data mart CampusAlimentarDM</div>
  <script>
    Campus.criarMenu(document.getElementById("topo"), "NOME_DO_FICHEIRO.html");
    Campus.criarFiltros(document.getElementById("filtros"), atualizar);

    async function atualizar(filtros) {
      // filtros = objeto com os filtros escolhidos, ex.: { ano: "2025", periodo: "ALM" }
      // pedir os dados à API com Campus.api(...) passando os filtros e desenhar a página
    }
  </script>
</body>
</html>
```
Campus.criarFiltros desenha TODOS os filtros (ano, semestre, mês, datas, dia, campus, unidade, tipologia, período, origem, ano letivo, fase académica) e chama atualizar(filtros) no início e sempre que um filtro muda. Não crias filtros desses tipos; só controlos próprios da página (por exemplo, escolher a granularidade), que juntas aos filtros antes de chamar a API.

# Biblioteca Campus (comum.js) - funções disponíveis
- `await Campus.api(caminho, parametros)` -> objeto JSON. Ex.: `await Campus.api("/api/indicadores", filtros)`; `await Campus.api("/api/evolucao", {...filtros, granularidade: "mes"})`. Ignora parâmetros vazios. Lança Error com mensagem legível.
- `Campus.cartoes(elemento, indicadores)` -> desenha os 7 cartões dos indicadores obrigatórios a partir do objeto `indicadores` de /api/indicadores (com cores verde/vermelho face às metas).
- `Campus.INDICADORES` -> lista dos 7 indicadores: `{campo, nome, unidade, formato, melhor, meta}`. `Campus.COMPLEMENTARES` -> 2 complementares. `Campus.TODOS` -> os 9. `Campus.indicador(campo)` -> definição de um indicador.
- `Campus.formatar(campo, valor)` -> texto formatado (ex.: "5,50 %", "2,54 €", "n/a").
- `Campus.num(v, casas)`, `Campus.pct(v)`, `Campus.eur(v)`, `Campus.kg(v)` -> texto formatado.
- `Campus.CORES` -> lista de cores (texto hexadecimal) para os gráficos.
- `Campus.novoGrafico(canvas, configChartJs)` -> cria o gráfico Chart.js (destrói o anterior no mesmo canvas).
- `Campus.mostrarErro(elemento, erro)`, `Campus.aCarregar(elemento)`.
- `await Campus.opcoes()` -> o mesmo objeto de /api/filtros (listas de unidades, tipologias, etc.).

# Classes CSS disponíveis
`painel` (caixa branca), `grelha-2` (duas colunas), `grafico` (contentor do canvas, 340 px de altura), `grafico alto` (480 px), `controlo` (linha de controlos próprios; cada controlo é <label>Texto<select>...</select></label>), `tabela-scroll` (contentor com scroll para tabelas), `dados` (tabela: <table class="dados">), `realce` (linha de tabela em destaque: <tr class="realce">), `caixa` (nota em destaque), `nota` (texto pequeno), `cartoes` (grelha de cartões), `botao`.

# API (mesmo servidor; usar caminhos relativos)
Filtros aceites por todos os endpoints de dados (todos opcionais): data_inicio, data_fim, data, ano, semestre, mes, campus, unidade, tipologia, periodo, origem, ano_letivo, fase.

Campos de indicadores devolvidos (iguais em todos os endpoints): servicos, refeicoes_servidas, desperdicio_kg, taxa_desperdicio_pct, custo_por_refeicao_eur, receita_eur, desvio_previsao_pct, aproveitamento_excedentes_pct, erro_abs_previsao_pct, desperdicio_por_refeicao_g, refeicoes_previstas, massa_preparada_kg, sobra_aproveitada_kg, custo_direto_eur. Qualquer um pode ser null (não aplicável).

## GET /api/indicadores?filtros
```json
{"filtros": {"ano": 2025, "periodo": "ALM"}, "indicadores": {"servicos": 4153, "refeicoes_servidas": 1563617, "desperdicio_kg": 46733.863, "taxa_desperdicio_pct": 4.9427, "custo_por_refeicao_eur": 2.6355, "receita_eur": 5417855.29, "desvio_previsao_pct": -3.5374, "aproveitamento_excedentes_pct": 45.7172, "erro_abs_previsao_pct": 7.8633, "desperdicio_por_refeicao_g": 29.8883, "refeicoes_previstas": 1620957, "massa_preparada_kg": 945514.912, "sobra_aproveitada_kg": 39359.515, "custo_direto_eur": 4120848.38}}
```
## GET /api/evolucao?granularidade=mes&filtros
granularidade: "dia", "mes", "semestre", "ano" ou "ano_letivo". Devolve as séries já ordenadas no tempo.
```json
{"granularidade": "mes", "filtros": {}, "series": [{"periodo": "2023-01", "servicos": 643, "refeicoes_servidas": 191448, "desperdicio_kg": 7135.405, "taxa_desperdicio_pct": 6.1157, "custo_por_refeicao_eur": 2.2898, "receita_eur": 606797.2, "desvio_previsao_pct": -2.9813, "aproveitamento_excedentes_pct": 40.8768, "erro_abs_previsao_pct": 8.3905, "desperdicio_por_refeicao_g": 37.2707, "refeicoes_previstas": 197331, "massa_preparada_kg": 116673.976, "sobra_aproveitada_kg": 4933.3, "custo_direto_eur": 438372.66}, {"periodo": "2023-02", "servicos": 597, "refeicoes_servidas": 200635, "desperdicio_kg": 7404.556, "taxa_desperdicio_pct": 6.0633, "custo_por_refeicao_eur": 2.2751, "receita_eur": 635459.21, "desvio_previsao_pct": -2.9877, "aproveitamento_excedentes_pct": 40.4598, "erro_abs_previsao_pct": 8.498, "desperdicio_por_refeicao_g": 36.9056, "refeicoes_previstas": 206814, "massa_preparada_kg": 122121.663, "sobra_aproveitada_kg": 5031.667, "custo_direto_eur": 456457.97}]}
```
## GET /api/comparacao?dimensao=unidade&filtros
dimensao: "unidade", "tipologia", "campus", "periodo", "origem", "fase_academica", "periodo_academico", "ano_letivo", "estacao", "dia_semana". Cada grupo tem "chave", "rotulo" e os indicadores. Com dimensao=unidade, cada grupo traz também "tipologia" (CENTRAL, REFEITORIO ou RESIDENCIA) e "campus".
```json
{"dimensao": "unidade", "filtros": {}, "grupos": [{"chave": "U001", "rotulo": "Cantina Minho", "tipologia": "CENTRAL", "campus": "C001", "servicos": 1700, "refeicoes_servidas": 725116, "desperdicio_kg": 21141.316, "taxa_desperdicio_pct": 4.8395, "custo_por_refeicao_eur": 2.5031, "receita_eur": 2435585.55, "desvio_previsao_pct": -3.6109, "aproveitamento_excedentes_pct": 44.8941, "erro_abs_previsao_pct": 7.7067, "desperdicio_por_refeicao_g": 29.1558, "refeicoes_previstas": 752280, "massa_preparada_kg": 436847.982, "sobra_aproveitada_kg": 17223.538, "custo_direto_eur": 1815064.63}]}
```
## GET /api/filtros
Listas para controlos: {"anos": [2023, ...], "unidades": [{"valor": "U001", "rotulo": "Cantina Minho", "tipologia": "CENTRAL", "campus": "C001", "origem": "MYSQL", "lugares_sentados": 300}], "tipologias": [{"valor": "CENTRAL", "rotulo": "..."}], "dimensoes_comparacao": [...], "granularidades": [...], ...}

# Metas do projeto (para linhas de referência e cores)
- Taxa de desperdício: meta < 5 %.
- Aproveitamento de excedentes: meta ≥ 40 %.
- Erro absoluto de previsão: meta ≤ 8 %.

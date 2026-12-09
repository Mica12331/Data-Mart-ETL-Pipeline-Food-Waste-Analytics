/*
 * comum.js - funções partilhadas pelas páginas do dashboard (SI2 2026/2027)
 *
 * Expõe um único objeto global: Campus.
 * As páginas (geradas com o Ollama) usam estas funções para:
 *   - pedir dados à API (Campus.api)
 *   - montar o menu e a barra de filtros (Campus.criarMenu, Campus.criarFiltros)
 *   - formatar números em português (Campus.formatar, Campus.pct, Campus.eur, ...)
 *   - desenhar os 7 cartões de indicadores (Campus.cartoes)
 * Os dados vêm SEMPRE da API (nada fixo no código).
 */
(function () {
  "use strict";

  /* ---------------- pedidos à API ---------------- */
  // Remove parâmetros vazios e devolve o JSON. Lança Error com a mensagem da API em caso de erro.
  async function api(caminho, params) {
    const qs = new URLSearchParams();
    Object.entries(params || {}).forEach(([k, v]) => {
      if (v !== null && v !== undefined && String(v).trim() !== "") qs.append(k, v);
    });
    const url = caminho + (qs.toString() ? "?" + qs.toString() : "");
    const resp = await fetch(url);
    let corpo = null;
    try { corpo = await resp.json(); } catch (e) { /* resposta sem JSON */ }
    if (!resp.ok) {
      const d = corpo && corpo.detail;
      const msg = d && d.erro ? `Filtro "${d.campo}": ${d.erro}` : (corpo && corpo.erro) || `Erro ${resp.status} ao pedir ${caminho}`;
      throw new Error(msg);
    }
    return corpo;
  }

  /* ---------------- formatação (pt-PT) ---------------- */
  function num(v, casas) {
    if (v === null || v === undefined || Number.isNaN(v)) return "n/a";
    return Number(v).toLocaleString("pt-PT", { minimumFractionDigits: casas || 0, maximumFractionDigits: casas || 0 });
  }
  const pct = (v, casas = 2) => (v === null || v === undefined ? "n/a" : num(v, casas) + " %");
  const eur = (v, casas = 2) => (v === null || v === undefined ? "n/a" : num(v, casas) + " €");
  const kg = (v, casas = 1) => (v === null || v === undefined ? "n/a" : num(v, casas) + " kg");

  // Os 7 indicadores obrigatórios + 2 complementares (nomes dos campos = contrato da API).
  // melhor: "maior" ou "menor" = sentido em que o indicador é melhor (para cores).
  const INDICADORES = [
    { campo: "refeicoes_servidas", nome: "Refeições servidas", unidade: "refeições", formato: v => num(v, 0), melhor: null },
    { campo: "desperdicio_kg", nome: "Desperdício", unidade: "kg", formato: v => kg(v, 1), melhor: "menor" },
    { campo: "taxa_desperdicio_pct", nome: "Taxa de desperdício", unidade: "%", formato: v => pct(v), melhor: "menor", meta: 5 },
    { campo: "custo_por_refeicao_eur", nome: "Custo direto por refeição", unidade: "€", formato: v => eur(v), melhor: "menor" },
    { campo: "receita_eur", nome: "Receita", unidade: "€", formato: v => eur(v, 0), melhor: null },
    { campo: "desvio_previsao_pct", nome: "Desvio da previsão", unidade: "%", formato: v => pct(v), melhor: null,
      ajuda: "negativo = previu-se mais do que se serviu" },
    { campo: "aproveitamento_excedentes_pct", nome: "Aproveitamento de excedentes", unidade: "%", formato: v => pct(v), melhor: "maior", meta: 40 },
  ];
  const COMPLEMENTARES = [
    { campo: "erro_abs_previsao_pct", nome: "Erro absoluto de previsão", unidade: "%", formato: v => pct(v), melhor: "menor" },
    { campo: "desperdicio_por_refeicao_g", nome: "Desperdício por refeição", unidade: "g", formato: v => num(v, 1) + " g", melhor: "menor" },
  ];
  const TODOS = INDICADORES.concat(COMPLEMENTARES);
  const indicador = campo => TODOS.find(i => i.campo === campo);
  function formatar(campo, valor) {
    const i = indicador(campo);
    return i ? i.formato(valor) : num(valor, 2);
  }

  // Paleta para os gráficos (Chart.js)
  const CORES = ["#1f4e6b", "#c8553d", "#2f855a", "#f2b134", "#6b5ca5", "#3a8fb7", "#8c6d46", "#d17ca6",
                 "#4f7942", "#a23b72", "#2e86ab", "#e07a5f", "#3d405b", "#81b29a", "#f4a261", "#264653"];

  /* ---------------- menu ---------------- */
  const PAGINAS = [
    { ficheiro: "index.html", titulo: "Início" },
    { ficheiro: "evolucao.html", titulo: "Evolução temporal" },
    { ficheiro: "comparacao.html", titulo: "Comparação de unidades" },
    { ficheiro: "previsao.html", titulo: "Previsão vs desperdício" },
  ];
  // Desenha o cabeçalho + menu. Os links mantêm os filtros atuais (query string).
  function criarMenu(elemento, paginaAtual) {
    const qs = window.location.search;
    elemento.innerHTML =
      `<header class="cabecalho"><h1>Campus Alimentar UPCoimbra · Refeições e desperdício</h1>` +
      `<p>Apoio ao planeamento da produção · dados do data mart CampusAlimentarDM</p></header>` +
      `<nav class="menu">` +
      PAGINAS.map(p => `<a href="${p.ficheiro}${qs}" class="${p.ficheiro === paginaAtual ? "ativo" : ""}">${p.titulo}</a>`).join("") +
      `</nav>`;
  }

  /* ---------------- filtros ---------------- */
  const CAMPOS_FILTRO = ["ano", "semestre", "mes", "data_inicio", "data_fim", "data", "campus", "unidade",
                         "tipologia", "periodo", "origem", "ano_letivo", "fase"];
  let opcoesCache = null;

  function filtrosAtuais() {
    const p = new URLSearchParams(window.location.search);
    const f = {};
    CAMPOS_FILTRO.forEach(c => { if (p.get(c)) f[c] = p.get(c); });
    return f;
  }

  function guardarNoURL(f) {
    const p = new URLSearchParams();
    Object.entries(f).forEach(([k, v]) => { if (v) p.set(k, v); });
    history.replaceState(null, "", window.location.pathname + (p.toString() ? "?" + p : ""));
    // atualizar os links do menu para manterem os filtros
    document.querySelectorAll(".menu a").forEach(a => {
      a.href = a.getAttribute("href").split("?")[0] + (p.toString() ? "?" + p : "");
    });
  }

  const opt = (valor, rotulo, sel) => `<option value="${valor}"${String(sel) === String(valor) ? " selected" : ""}>${rotulo}</option>`;
  const select = (nome, rotulo, opcoes, sel) =>
    `<label>${rotulo}<select data-filtro="${nome}">${opt("", "Todos", sel)}${opcoes.map(o => opt(o.valor, o.rotulo, sel)).join("")}</select></label>`;

  // Desenha a barra de filtros no elemento e chama aoMudar(filtros) no início e sempre que um filtro muda.
  async function criarFiltros(elemento, aoMudar) {
    elemento.classList.add("filtros");
    elemento.innerHTML = `<span class="a-carregar">A carregar filtros…</span>`;
    try {
      opcoesCache = opcoesCache || await api("/api/filtros");
    } catch (e) {
      mostrarErro(elemento, e);
      return;
    }
    const o = opcoesCache, f = filtrosAtuais();
    elemento.innerHTML =
      select("ano", "Ano", o.anos.map(a => ({ valor: a, rotulo: a })), f.ano) +
      select("semestre", "Semestre", o.semestres, f.semestre) +
      select("mes", "Mês", o.meses, f.mes) +
      `<label>De (data)<input type="date" data-filtro="data_inicio" min="${o.datas.minima}" max="${o.datas.maxima}" value="${f.data_inicio || ""}"></label>` +
      `<label>Até (data)<input type="date" data-filtro="data_fim" min="${o.datas.minima}" max="${o.datas.maxima}" value="${f.data_fim || ""}"></label>` +
      `<label>Dia<input type="date" data-filtro="data" min="${o.datas.minima}" max="${o.datas.maxima}" value="${f.data || ""}"></label>` +
      select("campus", "Campus", o.campus, f.campus) +
      select("unidade", "Unidade", o.unidades.map(u => ({ valor: u.valor, rotulo: `${u.valor} – ${u.rotulo}` })), f.unidade) +
      select("tipologia", "Tipologia", o.tipologias, f.tipologia) +
      select("periodo", "Período", o.periodos, f.periodo) +
      select("origem", "Origem", o.origens.map(x => ({ valor: x.valor, rotulo: x.valor })), f.origem) +
      select("ano_letivo", "Ano letivo", o.anos_letivos.map(a => ({ valor: a, rotulo: a })), f.ano_letivo) +
      select("fase", "Fase académica", o.fases.map(a => ({ valor: a, rotulo: a })), f.fase) +
      `<label>&nbsp;<button type="button" data-limpar>Limpar filtros</button></label>` +
      `<div class="resumo" data-resumo></div>`;

    const ler = () => {
      const r = {};
      elemento.querySelectorAll("[data-filtro]").forEach(el => { if (el.value) r[el.dataset.filtro] = el.value; });
      return r;
    };
    const resumo = r => {
      const n = Object.keys(r).length;
      elemento.querySelector("[data-resumo]").textContent = n ? `${n} filtro(s) aplicado(s): ` +
        Object.entries(r).map(([k, v]) => `${k} = ${v}`).join(" · ") : "Sem filtros: toda a rede, todo o período.";
    };
    const mudou = () => { const r = ler(); guardarNoURL(r); resumo(r); aoMudar(r); };
    elemento.querySelectorAll("[data-filtro]").forEach(el => el.addEventListener("change", mudou));
    elemento.querySelector("[data-limpar]").addEventListener("click", () => {
      elemento.querySelectorAll("[data-filtro]").forEach(el => { el.value = ""; });
      mudou();
    });
    const r = ler(); resumo(r); aoMudar(r);
  }

  // Opções de /api/filtros já carregadas (ou carrega-as).
  async function opcoes() { opcoesCache = opcoesCache || await api("/api/filtros"); return opcoesCache; }

  /* ---------------- cartões dos indicadores ---------------- */
  // Desenha os 7 cartões a partir do objeto "indicadores" devolvido por /api/indicadores.
  function cartoes(elemento, ind, lista) {
    elemento.classList.add("cartoes");
    elemento.innerHTML = (lista || INDICADORES).map(i => {
      const v = ind[i.campo];
      let estado = "";
      if (i.meta !== undefined && v !== null && v !== undefined) {
        estado = (i.melhor === "menor" ? v < i.meta : v >= i.meta) ? "bom" : "mau";
      }
      const detalhe = i.meta !== undefined ? `meta: ${i.melhor === "menor" ? "<" : "≥"} ${i.meta} %` : (i.ajuda || i.unidade);
      return `<div class="cartao ${estado}"><div class="rotulo">${i.nome}</div><div class="valor">${i.formato(v)}</div>` +
             `<div class="detalhe">${detalhe}</div></div>`;
    }).join("");
  }

  /* ---------------- mensagens ---------------- */
  function mostrarErro(elemento, erro) {
    elemento.innerHTML = `<div class="erro">Não foi possível obter os dados: ${erro.message || erro}</div>`;
  }
  function aCarregar(elemento) { elemento.innerHTML = `<div class="a-carregar">A carregar…</div>`; }

  // Destrói um gráfico Chart.js anterior no mesmo canvas (evita "Canvas is already in use").
  // Aplica sempre: ocupar o contentor .grafico (altura fixa) e números em pt-PT nos eixos e tooltips.
  function novoGrafico(canvas, config) {
    const anterior = Chart.getChart(canvas);
    if (anterior) anterior.destroy();
    config.options = Object.assign({ responsive: true, maintainAspectRatio: false, locale: "pt-PT" }, config.options || {});
    return new Chart(canvas, config);
  }
  if (window.Chart) {
    Chart.defaults.locale = "pt-PT";
    Chart.defaults.font.family = getComputedStyle(document.documentElement).fontFamily;
    Chart.defaults.color = "#3a4754";
  }

  window.Campus = { api, num, pct, eur, kg, formatar, indicador, INDICADORES, COMPLEMENTARES, TODOS, CORES,
                    PAGINAS, criarMenu, criarFiltros, filtrosAtuais, opcoes, cartoes, mostrarErro, aCarregar, novoGrafico };
})();

"""
Gera as páginas do dashboard com um modelo local do Ollama (SI2 2026/2027, Modalidade B).

O LLM só é usado AQUI, durante o desenvolvimento, para escrever o código HTML/JS das páginas.
A aplicação final não usa o LLM: as páginas geradas ficam em ../static e pedem os dados à API.

Para cada página:
  prompt = especificacao_comum.md (regras, esqueleto, biblioteca Campus, contrato da API)
         + paginas/<n>_<pagina>.md (o que a página mostra)
  -> Ollama (/api/chat) -> extrai o bloco ```html``` -> grava ../static/<ficheiro>.html
Cada pedido e cada resposta ficam registados em registo/ e resumidos em
../../docs/anexo_A_prompts_ollama.md (prompts por ferramenta e finalidade, para o Anexo A).

Utilização (com o Ollama a correr e o modelo descarregado):
    python gerar_dashboards.py                         # gera as 4 páginas
    python gerar_dashboards.py --pagina evolucao       # gera só uma
    python gerar_dashboards.py --pagina evolucao --corrigir "o gráfico não aparece; consola: TypeError ..."
    python gerar_dashboards.py --modelo qwen2.5-coder:7b
Só usa a biblioteca padrão do Python (não precisa de pip install).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent
STATIC = PASTA.parent / "static"
REGISTO = PASTA / "registo"
ANEXO = PASTA.parent.parent / "docs" / "anexo_A_prompts_ollama.md"

FINALIDADES = {
    "index": "Gerar a página inicial (7 indicadores e unidades onde agir primeiro)",
    "evolucao": "Gerar a página de evolução temporal dos indicadores",
    "comparacao": "Gerar a página de comparação de unidades e outros grupos",
    "previsao": "Gerar a página previsão vs desperdício (Top 3 de ineficiência combinada)",
}


def paginas_disponiveis() -> dict[str, Path]:
    r = {}
    for f in sorted((PASTA / "paginas").glob("*.md")):
        nome = f.stem.split("_", 1)[1]          # 1_index -> index
        r[nome] = f
    return r


def chamar_ollama(url: str, modelo: str, mensagens: list[dict], num_ctx: int, temperatura: float, timeout: int) -> tuple[str, dict]:
    corpo = json.dumps({"model": modelo, "messages": mensagens, "stream": False,
                        "options": {"num_ctx": num_ctx, "temperature": temperatura}}).encode("utf-8")
    pedido = urllib.request.Request(url.rstrip("/") + "/api/chat", data=corpo, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        sys.exit(f"Não foi possível contactar o Ollama em {url} ({e}). O Ollama está a correr? O modelo '{modelo}' está instalado (ollama list)?")
    return dados["message"]["content"], dados


def extrair_html(texto: str) -> str | None:
    m = re.search(r"```html\s*(.*?)```", texto, flags=re.S | re.I)
    if m:
        return m.group(1).strip()
    m = re.search(r"(<!DOCTYPE html.*?</html>)", texto, flags=re.S | re.I)
    return m.group(1).strip() if m else None


def verificar(html: str, ficheiro: str) -> list[str]:
    """Verificações simples do código gerado (não substituem testar no browser)."""
    avisos = []
    for obrig in ("comum.css", "lib/chart.umd.min.js", "comum.js", "Campus.criarFiltros", "Campus.criarMenu", "Campus.api"):
        if obrig not in html:
            avisos.append(f"falta '{obrig}'")
    if f'"{ficheiro}"' not in html and f"'{ficheiro}'" not in html:
        avisos.append(f"o menu não indica a página '{ficheiro}' como ativa")
    if re.search(r"\bfetch\s*\(", html):
        avisos.append("usa fetch() diretamente (devia usar Campus.api)")
    if "new Chart(" in html:
        avisos.append("usa new Chart() (devia usar Campus.novoGrafico)")
    if "<style" in html.lower():
        avisos.append("tem <style> próprio")
    if "localhost" in html:
        avisos.append("tem endereços fixos (localhost)")
    return avisos


def registar(pagina: str, modelo: str, finalidade: str, prompt_pagina: str, ficheiro_prompt: Path,
             ficheiro_resposta: Path, segundos: float, avisos: list[str], correcao: str | None) -> None:
    ANEXO.parent.mkdir(parents=True, exist_ok=True)
    novo = not ANEXO.exists()
    with open(ANEXO, "a", encoding="utf-8") as f:
        if novo:
            f.write("# Anexo A – Prompts utilizados com o Ollama (geração das páginas web)\n\n"
                    "Ferramenta: **Ollama** (modelo local). Cada pedido enviou ao modelo, como mensagem de sistema, "
                    "a especificação comum (`webapp/ollama/especificacao_comum.md`: regras, esqueleto HTML, funções "
                    "da biblioteca `comum.js` e contrato da API com exemplos de JSON reais) e, como mensagem do utilizador, "
                    "o prompt da página indicado abaixo. Os pedidos e as respostas completos estão em `webapp/ollama/registo/`.\n\n"
                    "Todo o código gerado foi revisto e testado pelo grupo; as correções manuais estão assinaladas no relatório.\n")
        f.write(f"\n## {datetime.now():%Y-%m-%d %H:%M} · {pagina} · modelo `{modelo}`\n\n")
        f.write(f"- **Finalidade:** {finalidade}\n")
        f.write(f"- **Duração:** {segundos:.0f} s\n")
        f.write(f"- **Ficheiros:** `{ficheiro_prompt.relative_to(PASTA.parent.parent).as_posix()}`, "
                f"`{ficheiro_resposta.relative_to(PASTA.parent.parent).as_posix()}`\n")
        f.write(f"- **Verificação automática:** {'sem avisos' if not avisos else '; '.join(avisos)}\n\n")
        if correcao:
            f.write(f"Prompt de correção:\n\n```text\n{correcao}\n```\n")
        else:
            f.write(f"Prompt da página:\n\n```text\n{prompt_pagina.strip()}\n```\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="Gera as páginas do dashboard com o Ollama")
    ap.add_argument("--pagina", help="index, evolucao, comparacao ou previsao (omissão: todas)")
    ap.add_argument("--modelo", default="gpt-oss:20b", help="modelo do Ollama (ver 'ollama list')")
    ap.add_argument("--url", default="http://localhost:11434", help="endereço do Ollama")
    ap.add_argument("--num-ctx", type=int, default=16384, help="janela de contexto pedida ao modelo")
    ap.add_argument("--temperatura", type=float, default=0.2)
    ap.add_argument("--timeout", type=int, default=1800, help="segundos máximos por página")
    ap.add_argument("--corrigir", help="descrição do erro: envia a página atual + esta descrição e pede a versão corrigida")
    args = ap.parse_args()

    paginas = paginas_disponiveis()
    alvo = [args.pagina] if args.pagina else list(paginas)
    for p in alvo:
        if p not in paginas:
            sys.exit(f"Página desconhecida: {p}. Disponíveis: {', '.join(paginas)}")
    if args.corrigir and len(alvo) != 1:
        sys.exit("--corrigir exige --pagina")

    sistema = (PASTA / "especificacao_comum.md").read_text(encoding="utf-8")
    REGISTO.mkdir(exist_ok=True)
    STATIC.mkdir(exist_ok=True)

    for pagina in alvo:
        prompt_pagina = paginas[pagina].read_text(encoding="utf-8")
        ficheiro = re.search(r"Ficheiro:\s*(\S+)", prompt_pagina).group(1)
        destino = STATIC / ficheiro
        mensagens = [{"role": "system", "content": sistema}, {"role": "user", "content": prompt_pagina}]
        finalidade = FINALIDADES.get(pagina, f"Gerar a página {pagina}")
        if args.corrigir:
            if not destino.exists():
                sys.exit(f"{destino} não existe: gere a página primeiro")
            atual = destino.read_text(encoding="utf-8")
            mensagens.append({"role": "assistant", "content": f"```html\n{atual}\n```"})
            mensagens.append({"role": "user", "content": "A página acima tem este problema:\n" + args.corrigir +
                              "\nCorrige-a e devolve o ficheiro HTML completo, cumprindo todas as regras da especificação."})
            finalidade = f"Corrigir a página {ficheiro}: {args.corrigir}"

        marca = f"{datetime.now():%Y%m%d_%H%M%S}_{pagina}{'_correcao' if args.corrigir else ''}"
        f_prompt = REGISTO / f"{marca}_pedido.json"
        f_prompt.write_text(json.dumps({"modelo": args.modelo, "opcoes": {"num_ctx": args.num_ctx, "temperature": args.temperatura},
                                        "mensagens": mensagens}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{pagina}] a pedir ao modelo {args.modelo}… (pode demorar vários minutos)")
        t0 = time.time()
        resposta, bruto = chamar_ollama(args.url, args.modelo, mensagens, args.num_ctx, args.temperatura, args.timeout)
        segundos = time.time() - t0
        f_resp = REGISTO / f"{marca}_resposta.md"
        f_resp.write_text(resposta, encoding="utf-8")

        html = extrair_html(resposta)
        if not html:
            print(f"[{pagina}] ERRO: a resposta não tem um bloco HTML. Ver {f_resp}")
            registar(pagina, args.modelo, finalidade, prompt_pagina, f_prompt, f_resp, segundos, ["resposta sem HTML"], args.corrigir)
            continue
        if destino.exists():
            copia = STATIC / "_anteriores"
            copia.mkdir(exist_ok=True)
            shutil.copy2(destino, copia / f"{destino.stem}_{datetime.now():%Y%m%d_%H%M%S}.html")
        destino.write_text(html, encoding="utf-8")
        avisos = verificar(html, ficheiro)
        registar(pagina, args.modelo, finalidade, prompt_pagina, f_prompt, f_resp, segundos, avisos, args.corrigir)
        print(f"[{pagina}] gravada em {destino} ({segundos:.0f} s)" + (f" | AVISOS: {'; '.join(avisos)}" if avisos else ""))

    print(f"\nRegisto para o Anexo A: {ANEXO}")
    print("Testar: python ../api/app.py e abrir http://localhost:8000 (F12 > Consola para ver erros).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

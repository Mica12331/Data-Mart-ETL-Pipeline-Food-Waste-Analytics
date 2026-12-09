# Aplicação web (Modalidade B) – instalação e execução

```
webapp/
  api/app.py              API FastAPI: única peça que acede ao SQL Server (só leitura)
  api/config.example.ini  exemplo de configuração (copiar para config.ini; não entregar o config.ini)
  static/                 páginas servidas pela API: comum.js, comum.css, lib/chart.umd.min.js e as 4 páginas geradas
  ollama/                 geração das páginas com o Ollama (especificação, prompts por página, script, registo)
  CONTRATO_API.md         endpoints, filtros, nomes dos campos e exemplos de JSON
```

## 1. Pré-requisitos
- Data mart criado e carregado (`sql/01_criar_datamart.sql` + ETL).
- Utilizador só de leitura criado (`sql/03_utilizador_leitura.sql`), com a autenticação SQL Server ativa na instância.

## 2. Pôr a API a correr
```
cd webapp\api
pip install -r requirements.txt
copy config.example.ini config.ini     (preencher server, driver e password do campus_leitura)
python app.py
```
- `http://localhost:8000/api/saude` → `{"estado":"ok","factos":27441}`
- `http://localhost:8000/docs` → documentação interativa da API
- `http://localhost:8000/` → dashboard (depois de gerar as páginas)

## 3. Gerar as páginas com o Ollama (Elemento B)
Com o Ollama a correr e o modelo descarregado (`ollama list`):
```
cd webapp\ollama
python gerar_dashboards.py --modelo gpt-oss:20b                 (as 4 páginas)
python gerar_dashboards.py --pagina evolucao --modelo gpt-oss:20b   (só uma)
```
- As páginas ficam em `static/` (a versão anterior é copiada para `static/_anteriores/`).
- Cada pedido e cada resposta ficam em `ollama/registo/`, e o resumo para o Anexo A em `docs/anexo_A_prompts_ollama.md`.
- O script faz verificações simples e mostra avisos (por exemplo, "usa fetch() diretamente").

**Testar cada página:** abrir `http://localhost:8000/<pagina>.html`, carregar em F12 e ver a Consola. Se houver um erro, pedir a correção ao modelo, colando a mensagem da consola:
```
python gerar_dashboards.py --pagina evolucao --corrigir "Uncaught TypeError: Cannot read properties of undefined (reading 'map') na linha 80"
```
Também se pode corrigir à mão. Nesse caso, registar a correção no relatório: o Anexo A pede que se indique que o código gerado foi revisto.

**Conferir os números:** com os mesmos filtros, os cartões têm de dar os valores de `docs/valores_esperados.md` e das consultas de `sql/02_consultas_referencia.sql`.

## 4. Demonstração da propagação de uma alteração (defesa)
1. Página Início, filtro Unidade = U001 e Dia = 2025-05-14: anotar o desperdício.
2. No MySQL: `UPDATE servico SET desperdicio_kg = desperdicio_kg + 5, massa_preparada_kg = massa_preparada_kg + 5 WHERE id_servico = <id desse serviço>;`
   - O id obtém-se com `SELECT id_servico FROM servico WHERE id_unidade = 1 AND data_servico = '2025-05-14';`
   - As duas massas sobem 5 kg para o balanço continuar certo.
3. `python etl\etl_campus.py` → o resumo mostra `atualizados: 1`.
4. Atualizar a página (F5): o desperdício subiu 5 kg.
5. Repor os valores com `- 5` e voltar a correr o ETL.

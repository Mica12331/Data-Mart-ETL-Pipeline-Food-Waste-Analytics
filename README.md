# SI2 2026/2027 – Data mart Campus Alimentar UPCoimbra

Sistema de apoio à decisão para o planeamento da produção e a redução do desperdício alimentar.
- **Fontes:** MySQL (unidades U001–U015) e um CSV local (U016).
- **Integração:** ETL em Python.
- **Data mart:** modelo em estrela no SQL Server.
- **Dashboard:** API FastAPI e páginas web (Modalidade B). O código das páginas foi gerado com o Ollama.

## Estrutura
```
dados/     ficheiros fornecidos (scripts MySQL e CSV)
sql/       01_criar_datamart.sql · 02_consultas_referencia.sql · 03_utilizador_leitura.sql · 04_medir_armazenamento.sql
etl/       etl_campus.py · config.example.ini · requirements.txt · README_ETL.md
webapp/    api/ (FastAPI) · static/ (páginas) · ollama/ (geração das páginas) · CONTRATO_API.md · README_WEBAPP.md
docs/      modelo_dimensional.md · modelo_estrela.png · arquitetura.png · valores_esperados.md · armazenamento.md
           achados_para_conclusoes.md · relatorio_seccoes_tecnicas.md · anexo_A_prompts_ollama.md (gerado)
```

## Requisitos
- MySQL 8 e SQL Server 2019 ou superior (com o SSMS)
- Python 3.10 ou superior
- Driver ODBC 17 ou 18 para SQL Server
- Ollama, só para regenerar as páginas

## Instalação e execução (por esta ordem)
1. **Fontes (MySQL):** executar `dados/01_CREATE_TABLES.sql` e depois `dados/02_INSERT_DADOS.sql`.
2. **Data mart (SQL Server, SSMS):** executar `sql/01_criar_datamart.sql`.
   - Verificação: dim_tempo = 3 652, dim_calendario_academico = 66, dim_origem = 2; a 2.ª consulta devolve 0 linhas.
3. **ETL:**
   ```
   cd etl
   pip install -r requirements.txt
   copy config.example.ini config.ini        (preencher MySQL e SQL Server)
   python etl_campus.py --dry-run            (só valida)
   python etl_campus.py                      (carrega)
   ```
   Esperado: 27 441 factos inseridos (MySQL 24 764, CSV 2 677), 28 em quarentena, 8 duplicados e 1 093 excluídos.
4. **Validação:** executar `sql/02_consultas_referencia.sql` e comparar com `docs/valores_esperados.md`.
5. **Utilizador só de leitura:** em `sql/03_utilizador_leitura.sql`, mudar a palavra-passe e executar.
   - A instância tem de aceitar autenticação SQL Server.
6. **API e dashboard:**
   ```
   cd webapp\api
   pip install -r requirements.txt
   copy config.example.ini config.ini        (palavra-passe do campus_leitura)
   python app.py
   ```
   Abrir `http://localhost:8000`. A documentação da API está em `http://localhost:8000/docs`.
7. **(Opcional) Regenerar as páginas com o Ollama:** ver `webapp/README_WEBAPP.md`.

## Atualizar os dados
Correr outra vez `python etl/etl_campus.py`. O ETL compara cada serviço pela sua identidade (origem + id na origem):
- insere os novos;
- atualiza os que mudaram;
- remove os que deixaram de ser válidos;
- não duplica nada.

Depois, basta recarregar a página. Cada execução fica registada em `etl/saida/execucoes.csv`, e os registos rejeitados em `etl/saida/rejeitados_<data>.csv`.

## Segurança
- Não há credenciais reais em nenhum ficheiro entregue: só `config.example.ini`. Os `config.ini` ficam fora do ZIP.
- A API usa um login só de leitura, consultas parametrizadas e filtros validados (ver `webapp/CONTRATO_API.md`).

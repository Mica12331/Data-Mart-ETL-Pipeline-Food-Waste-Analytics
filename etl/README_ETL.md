# ETL – instalação e execução

## Pré-requisitos
- Python 3.10 ou superior
- MySQL com a base `campus_alimentar_db` carregada (`dados/01_CREATE_TABLES.sql` e depois `dados/02_INSERT_DADOS.sql`)
- SQL Server com o data mart criado (`sql/01_criar_datamart.sql`)
- Driver ODBC para SQL Server (17 ou 18)

## Instalação (na pasta `etl/`)
```
pip install -r requirements.txt
copy config.example.ini config.ini      (Windows)   |   cp config.example.ini config.ini
```
Editar `config.ini`: palavra-passe do MySQL, nome da instância e driver do SQL Server.

## Execução
```
python etl_campus.py --dry-run     # 1.º teste: lê e valida, não escreve no SQL Server
python etl_campus.py               # execução completa
```

Resultado esperado com os dados fornecidos:

| | MySQL | CSV |
|---|---|---|
| Lidos | 25 758 | 2 812 |
| Válidos (carregados) | 24 764 | 2 677 |
| Excluídos (cancelados/planeados) | 994 | 99 |
| Duplicados eliminados | 0 | 8 |
| Quarentena | 0 | 28 |

1.ª execução: 27 441 factos inseridos. Reexecutar sem alterar as fontes: 0 inseridos, 0 atualizados, 27 441 inalterados (não duplica).

Registo do ETL (pasta `saida/`, criada automaticamente):
- `rejeitados_<data>.csv`: todos os registos não carregados (excluídos, duplicados, quarentena), com o motivo e a linha original;
- `execucoes.csv`: uma linha por execução, com as contagens, o estado (CONCLUIDA, DRY_RUN ou FALHOU) e o erro, se houver.

A base de dados contém apenas as 6 tabelas da estrela (5 dimensões + 1 tabela de factos).

## Atualização (demonstração de propagação)
1. Alterar um valor numa cópia de teste da origem (ex.: `desperdicio_kg` de um serviço no MySQL).
2. `py etl_campus.py` → o resumo mostra `atualizados: 1` (fica também registado em `saida/execucoes.csv`).
3. Na web app: recarregar a página (F5). A API lê sempre o data mart atual, por isso o novo valor aparece logo.
4. Repor o valor original e voltar a executar o ETL.

## Regras aplicadas (resumo)
| Situação | Tratamento | Código do motivo |
|---|---|---|
| Estado cancelado/planeado | EXCLUIDO | ESTADO_CANCELADO / ESTADO_PLANEADO |
| Linha repetida com o mesmo conteúdo | DUPLICADO (fica a 1.ª) | DUPLICADO_IDENTICO |
| Mesmo id com conteúdo diferente | QUARENTENA de todas as versões | VERSOES_CONTRADITORIAS |
| Unidade inexistente / da outra origem | QUARENTENA | UNIDADE_DESCONHECIDA / ORIGEM_INCORRETA |
| Período ou estado com código inválido | QUARENTENA | PERIODO_INVALIDO / ESTADO_INVALIDO |
| Data impossível, anterior à abertura ou futura | QUARENTENA | DATA_INVALIDA / DATA_ANTERIOR_ABERTURA / DATA_FUTURA |
| Medida obrigatória vazia (não é imputada) | QUARENTENA | MEDIDA_EM_FALTA |
| Contagem não inteira ou texto não numérico | QUARENTENA | VALOR_INVALIDO |
| Valor negativo | QUARENTENA | VALOR_NEGATIVO |
| Servidas > preparadas | QUARENTENA | SERVIDAS_SUPERIOR_PREPARADAS |
| \|preparada − (servida + sobra + desperdício)\| > 0,010 kg | QUARENTENA | BALANCO_MASSA |
| Dois serviços válidos com a mesma unidade, data e período | iguais: DUPLICADO; diferentes: QUARENTENA | MESMO_SERVICO_OUTRO_ID / SERVICO_DUPLICADO_CONTRADITORIO |
| Espaços à volta de um valor (ex.: `" 206 "`) | normalizado e aceite | – |

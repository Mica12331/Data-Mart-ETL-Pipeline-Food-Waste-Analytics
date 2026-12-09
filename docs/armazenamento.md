# Estimativa de armazenamento a 5 anos

**Resultado:** o data mart ocupa **5,9 MB hoje** (27 441 factos; valor medido no SQL Server, secção 7) e cerca de **14 MB daqui a 5 anos** (cerca de 65 400 factos, com margem até 18 MB). Backups, logs e ficheiros do ETL estão à parte, como pede o enunciado. O maior consumo a prazo não é a base de dados: são os ficheiros de rejeitados do ETL, se não forem apagados.

## 1. Volume de factos
- **Ritmo observado** (anos completos): 2023 = 7 211, 2024 = 7 289, 2025 = 7 403 serviços válidos. Média de **7 301 por ano**, com crescimento de cerca de 1,3 % ao ano.
- **Pressuposto:** o ritmo e o crescimento mantêm-se, com as mesmas 16 unidades e 2 períodos por dia.
- **Próximos 5 anos:** cerca de **37 980 factos novos**. Somados aos 27 441 atuais, ficam **cerca de 65 400 factos**.

## 2. Tamanho de uma linha de `dw.fact_servico`

| Colunas | Bytes |
|---|---|
| sk_servico (BIGINT) | 8 |
| sk_tempo, sk_calendario, sk_unidade (3 × INT) | 12 |
| sk_periodo, sk_origem (2 × TINYINT) | 2 |
| id_servico_origem (INT) | 4 |
| 3 contagens (INT) | 12 |
| 4 massas DECIMAL(12,3) (9 bytes cada) | 36 |
| 2 valores DECIMAL(12,2) (9 bytes cada) | 18 |
| **Dados** | **92** |
| Cabeçalho da linha, contagem de colunas e mapa de nulos | 8 |
| Entrada no slot array da página | 2 |
| **Total por linha** | **102** |

As 3 colunas calculadas (`desvio_previsao_refeicoes`, `erro_abs_previsao`, `diferenca_balanco_kg`) são virtuais e ocupam 0 bytes. Uma página de 8 KB (8 096 bytes úteis) leva cerca de 79 linhas.

## 3. Tabela de factos e índices a 5 anos (65 400 linhas)

| Estrutura | Bytes por entrada | Páginas | Tamanho |
|---|---|---|---|
| Índice clustered (PK, as próprias linhas) | 102 | ≈ 830 | ≈ 6,5 MB |
| UK1 (sk_origem, id_servico_origem) | 22 | ≈ 180 | ≈ 1,4 MB |
| UK2 (sk_unidade, sk_tempo, sk_periodo) | 26 | ≈ 210 | ≈ 1,7 MB |
| IX sk_tempo | 21 | ≈ 170 | ≈ 1,3 MB |
| IX sk_periodo | 18 | ≈ 150 | ≈ 1,1 MB |
| IX sk_calendario | 21 | ≈ 170 | ≈ 1,3 MB |
| **Total da tabela de factos** | | | **≈ 13,3 MB** |

Cada índice não clustered guarda a sua chave, a chave do índice clustered (8 bytes) e cerca de 9 bytes de controlo.

## 4. Dimensões
- `dim_tempo`: 3 652 linhas × cerca de 90 bytes, mais o índice UK, ≈ 0,4 MB. Já cobre até 2030; para ir até 2031 acrescentam-se 365 linhas, menos de 0,05 MB.
- `dim_calendario_academico` (66 linhas), `dim_unidade` (16), `dim_periodo` (2), `dim_origem` (2): menos de 0,1 MB no total.

## 5. Total da base de dados

| Cenário | Factos | Tamanho estimado |
|---|---|---|
| Hoje | 27 441 | ≈ 6 MB |
| Daqui a 5 anos | ≈ 65 400 | **≈ 14 MB** |
| Daqui a 5 anos, com 30 % de margem (fragmentação, páginas meio cheias) | ≈ 65 400 | **≈ 18 MB** |

O ficheiro `.mdf` pode ser maior do que isto, porque o SQL Server reserva espaço inicial e cresce aos blocos. Neste servidor, os ficheiros foram criados com 72 MB cada (secção 7). O tamanho real mediu-se com `sql/04_medir_armazenamento.sql`.

## 6. À parte: backups, logs e ficheiros do ETL
Estes valores dependem de decisões de operação, por isso são apresentados com os pressupostos.

| Item | Pressuposto | Estimativa |
|---|---|---|
| Backup completo | Do tamanho usado (≈ 18 MB); com compressão de backup, tipicamente 3 a 5 vezes menor | ≈ 18 MB (≈ 4–6 MB comprimido) |
| Retenção de backups | 1 backup completo por dia, guardado 30 dias | ≈ 540 MB (≈ 120–180 MB comprimidos) |
| Log de transações | Modelo de recuperação SIMPLE: o data mart pode ser reconstruído a partir das fontes, por isso não precisa de backups de log | Alguns MB a dezenas de MB. O pico é a 1.ª carga completa (≈ 15 MB) |
| tempdb por execução do ETL | Tabela temporária `#fact_novo` com todos os factos válidos | ≈ 2–5 MB, libertados no fim |
| `etl/saida/rejeitados_<data>.csv` | ≈ 0,63 MB por execução (≈ 1 130 linhas, porque as fontes são extrações completas); 1 execução por dia | **≈ 1,1 GB em 5 anos se nunca forem apagados**. Guardar só os últimos 30 ≈ 19 MB |
| `etl/saida/execucoes.csv` | ≈ 0,2 KB por execução | ≈ 0,4 MB em 5 anos |

**Recomendação:** guardar só os últimos 30 ficheiros de rejeitados, ou comprimi-los todos os meses. O `execucoes.csv` guarda as contagens de todas as execuções, por isso o histórico da rastreabilidade não se perde.

## 7. Medição real depois da carga (`sql/04_medir_armazenamento.sql`)

Medido no SQL Server a 8 dez 2026, depois da carga das 27 441 linhas.

| Tabela | Linhas | Usado (MB) | Reservado (MB) |
|---|---|---|---|
| dw.fact_servico | 27 441 | 5,30 | 6,11 |
| dw.dim_tempo | 3 652 | 0,43 | 0,45 |
| dw.dim_calendario_academico | 66 | 0,06 | 0,21 |
| dw.dim_unidade | 16 | 0,05 | 0,21 |
| dw.dim_origem | 2 | 0,03 | 0,14 |
| dw.dim_periodo | 2 | 0,03 | 0,14 |
| **Total** | | **5,90** | **7,26** |

| Índice de `fact_servico` | Tipo | Páginas | Usado (MB) |
|---|---|---|---|
| PK_fact_servico | CLUSTERED | 350 | 2,73 |
| UK2_fact_servico_unidade_data_periodo | NONCLUSTERED | 80 | 0,63 |
| UK1_fact_servico_identidade | NONCLUSTERED | 67 | 0,52 |
| IX_fact_servico_tempo | NONCLUSTERED | 64 | 0,50 |
| IX_fact_servico_calendario | NONCLUSTERED | 64 | 0,50 |
| IX_fact_servico_periodo | NONCLUSTERED | 53 | 0,41 |

**Comparação com a estimativa:**
- **Tamanho médio da linha:** medido 100 bytes; estimado 100 bytes (92 de dados e 8 de cabeçalho; os 2 bytes do slot array não entram nesta medida). A estimativa coincide.
- **Linhas por página:** medidas 27 441 / 348 páginas de dados ≈ 79; estimadas ≈ 79. Coincide.
- **Projeção a 5 anos refeita com os valores medidos:** 5,30 MB × (65 400 / 27 441) ≈ 12,6 MB na tabela de factos, mais ≈ 0,6 MB nas dimensões, dá **≈ 13,2 MB**; com 30 % de margem, **≈ 17 MB**. Confirma a estimativa da secção 5 (≈ 14 MB e ≈ 18 MB).
- **Ficheiros físicos:** `CampusAlimentarDM` (dados) e `CampusAlimentarDM_log` têm 72 MB cada, porque é o tamanho inicial configurado no servidor. Esses 72 MB do ficheiro de dados chegam para os 5 anos sem ser preciso fazer crescer o ficheiro.

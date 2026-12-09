# Valores esperados dos indicadores

Valores calculados a partir dos dados fornecidos, depois do ETL: 27 441 serviços válidos. Servem para confirmar que o data mart no SQL Server e as páginas web dão os mesmos números (`sql/02_consultas_referencia.sql`).

Regras: rácios calculados a partir dos totais. Arredondamento só na apresentação (2 casas; kg com 3; custo por refeição com 4, para comparação). O espaço separa os milhares e a vírgula as decimais.

Verificação: os totais foram calculados de duas formas independentes (SQL e Python com aritmética decimal exata) e coincidem.


## Rede (sem filtros)

| | Serviços | 1. Refeições servidas | 2. Desperdício (kg) | 3. Taxa de desperdício | 4. Custo/refeição | 5. Receita | 6. Desvio da previsão | 7. Aproveitamento |
|---|---|---|---|---|---|---|---|---|
| Total | 27 441 | 9 030 437 | 302 300,708 | 5,50 % | 2,5369 € | 30 529 379,90 € | -3,22 % | 42,90 % |

## Por origem (consulta 2)

| | Serviços | 1. Refeições servidas | 2. Desperdício (kg) | 3. Taxa de desperdício | 4. Custo/refeição | 5. Receita | 6. Desvio da previsão | 7. Aproveitamento |
|---|---|---|---|---|---|---|---|---|
| CSV_LOCAL | 2 677 | 463 460 | 15 398,437 | 5,49 % | 2,5176 € | 1 594 721,50 € | -4,06 % | 39,38 % |
| MYSQL | 24 764 | 8 566 977 | 286 902,271 | 5,50 % | 2,5379 € | 28 934 658,40 € | -3,17 % | 43,08 % |

## Por tipologia (consulta 4)

| | Serviços | 1. Refeições servidas | 2. Desperdício (kg) | 3. Taxa de desperdício | 4. Custo/refeição | 5. Receita | 6. Desvio da previsão | 7. Aproveitamento |
|---|---|---|---|---|---|---|---|---|
| CENTRAL | 13 639 | 6 203 745 | 208 333,372 | 5,52 % | 2,5352 € | 20 846 792,40 € | -3,23 % | 42,93 % |
| REFEITORIO | 3 047 | 737 932 | 24 049,420 | 5,35 % | 2,5651 € | 2 494 859,85 € | -3,18 % | 45,41 % |
| RESIDENCIA | 10 755 | 2 088 760 | 69 917,916 | 5,50 % | 2,5320 € | 7 187 727,65 € | -3,18 % | 41,89 % |

## Por período de serviço (consulta 5)

| | Serviços | 1. Refeições servidas | 2. Desperdício (kg) | 3. Taxa de desperdício | 4. Custo/refeição | 5. Receita | 6. Desvio da previsão | 7. Aproveitamento |
|---|---|---|---|---|---|---|---|---|
| ALM | 15 223 | 5 700 299 | 191 890,252 | 5,53 % | 2,5404 € | 19 258 059,45 € | -3,31 % | 43,05 % |
| JAN | 12 218 | 3 330 138 | 110 410,456 | 5,45 % | 2,5309 € | 11 271 320,45 € | -3,06 % | 42,64 % |

## Por fase do calendário académico (consulta 7)

| | Serviços | 1. Refeições servidas | 2. Desperdício (kg) | 3. Taxa de desperdício | 4. Custo/refeição | 5. Receita | 6. Desvio da previsão | 7. Aproveitamento |
|---|---|---|---|---|---|---|---|---|
| Aulas | 17 197 | 6 301 075 | 211 901,763 | 5,53 % | 2,5302 € | 21 244 779,13 € | -3,24 % | 42,85 % |
| Exames | 9 002 | 2 538 332 | 84 042,813 | 5,45 % | 2,5540 € | 8 627 184,12 € | -3,16 % | 43,09 % |
| Férias | 1 242 | 191 030 | 6 356,132 | 5,47 % | 2,5292 € | 657 416,65 € | -3,13 % | 42,16 % |

## Por ano civil

| | Serviços | 1. Refeições servidas | 2. Desperdício (kg) | 3. Taxa de desperdício | 4. Custo/refeição | 5. Receita | 6. Desvio da previsão | 7. Aproveitamento |
|---|---|---|---|---|---|---|---|---|
| 2023 | 7 211 | 2 351 343 | 84 998,673 | 5,93 % | 2,2752 € | 7 450 555,01 € | -2,74 % | 40,43 % |
| 2024 | 7 289 | 2 401 009 | 89 036,842 | 6,05 % | 2,4757 € | 7 968 338,66 € | -3,00 % | 40,67 % |
| 2025 | 7 403 | 2 459 247 | 72 903,042 | 4,91 % | 2,6332 € | 8 528 995,43 € | -3,49 % | 45,77 % |
| 2026 | 5 538 | 1 818 838 | 55 362,151 | 5,02 % | 2,8258 € | 6 581 490,80 € | -3,75 % | 45,86 % |

## Por unidade, da maior para a menor taxa de desperdício (consulta 3)

| | Serviços | 1. Refeições servidas | 2. Desperdício (kg) | 3. Taxa de desperdício | 4. Custo/refeição | 5. Receita | 6. Desvio da previsão | 7. Aproveitamento |
|---|---|---|---|---|---|---|---|---|
| U015 – Cantina Ria Formosa (CENTRAL) | 1 715 | 826 714 | 34 678,100 | 6,88 % | 2,5469 € | 2 777 920,80 € | -2,94 % | 32,05 % |
| U007 – Cantina Mondego (CENTRAL) | 1 701 | 863 376 | 36 281,701 | 6,87 % | 2,5488 € | 2 902 061,55 € | -2,95 % | 32,30 % |
| U010 – Refeitório Pinhal (REFEITORIO) | 856 | 189 346 | 7 529,336 | 6,50 % | 2,5588 € | 636 337,35 € | -3,28 % | 37,94 % |
| U002 – Refeitório Minho (REFEITORIO) | 857 | 189 888 | 7 525,057 | 6,46 % | 2,5647 € | 638 114,55 € | -3,16 % | 37,77 % |
| U009 – Cantina Pinhal (CENTRAL) | 1 707 | 691 298 | 26 639,983 | 6,28 % | 2,5481 € | 2 323 262,40 € | -2,86 % | 37,72 % |
| U003 – Cantina Douro (CENTRAL) | 1 708 | 778 027 | 27 067,733 | 5,71 % | 2,5553 € | 2 615 074,05 € | -2,99 % | 43,41 % |
| U004 – Residência Douro (RESIDENCIA) | 2 688 | 577 889 | 19 827,484 | 5,61 % | 2,5483 € | 1 988 923,27 € | -2,80 % | 44,01 % |
| U012 – Residência Tejo (RESIDENCIA) | 2 701 | 580 402 | 19 580,710 | 5,52 % | 2,5479 € | 1 997 505,26 € | -2,59 % | 43,82 % |
| U016 – Residência Ria Formosa (RESIDENCIA) | 2 677 | 463 460 | 15 398,437 | 5,49 % | 2,5176 € | 1 594 721,50 € | -4,06 % | 39,38 % |
| U008 – Residência Mondego (RESIDENCIA) | 2 689 | 467 009 | 15 111,285 | 5,36 % | 2,5065 € | 1 606 577,62 € | -3,52 % | 38,68 % |
| U013 – Cantina Alentejo (CENTRAL) | 1 705 | 777 148 | 24 176,833 | 5,09 % | 2,5547 € | 2 611 072,05 € | -3,02 % | 49,85 % |
| U006 – Refeitório Ria (REFEITORIO) | 857 | 229 813 | 6 809,854 | 4,87 % | 2,5401 € | 772 540,05 € | -2,40 % | 50,38 % |
| U001 – Cantina Minho (CENTRAL) | 1 700 | 725 116 | 21 141,316 | 4,84 % | 2,5031 € | 2 435 585,55 € | -3,61 % | 44,89 % |
| U011 – Cantina Tejo (CENTRAL) | 1 705 | 729 756 | 18 880,153 | 4,29 % | 2,5082 € | 2 451 712,05 € | -3,64 % | 50,93 % |
| U005 – Cantina Ria (CENTRAL) | 1 698 | 812 310 | 19 467,553 | 3,95 % | 2,5126 € | 2 730 103,95 € | -3,88 % | 56,54 % |
| U014 – Refeitório Alentejo (REFEITORIO) | 477 | 128 885 | 2 185,173 | 2,83 % | 2,6193 € | 447 867,90 € | -4,40 % | 64,22 % |

## Exemplo com filtros: ano 2025 + almoço (consulta 8)

| | Serviços | 1. Refeições servidas | 2. Desperdício (kg) | 3. Taxa de desperdício | 4. Custo/refeição | 5. Receita | 6. Desvio da previsão | 7. Aproveitamento |
|---|---|---|---|---|---|---|---|---|
| 2025, ALM | 4 153 | 1 563 617 | 46 733,863 | 4,94 % | 2,6355 € | 5 417 855,29 € | -3,54 % | 45,72 % |

## Exemplo com filtros: unidade U016 (origem CSV_LOCAL), 2.º semestre de 2025

| | Serviços | 1. Refeições servidas | 2. Desperdício (kg) | 3. Taxa de desperdício | 4. Custo/refeição | 5. Receita | 6. Desvio da previsão | 7. Aproveitamento |
|---|---|---|---|---|---|---|---|---|
| U016, 2025-S2 | 360 | 61 037 | 1 269,549 | 3,50 % | 2,5684 € | 215 460,61 € | -4,19 % | 50,08 % |

## Testes de integridade (consulta 9)

| Teste | Esperado |
|---|---|
| 9.1 Factos por origem | MYSQL 24 764 · CSV_LOCAL 2 677 |
| 9.2 Identidade duplicada (UK1) | 0 linhas |
| 9.3 Serviço duplicado por unidade, data e período (UK2) | 0 linhas |
| 9.4 Balanço fora da tolerância · servidas > preparadas · negativos | 0 · 0 · 0 |
| 9.5 Unidade da origem errada | 0 linhas |
| 9.6 Serviço antes da abertura | 0 linhas |
| 9.7 Fora do período académico | 0 |
| 9.8 Massas CSV com mais de 3 casas decimais | 0 |

Nota: estes testes foram verificados com aritmética decimal exata. Numa base que use vírgula flutuante (não é o caso do SQL Server com DECIMAL), os testes 9.4 e 9.8 podem mostrar falsos positivos, como 0,0100000000002 kg.

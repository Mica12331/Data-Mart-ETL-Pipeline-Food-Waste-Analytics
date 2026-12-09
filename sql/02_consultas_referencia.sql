/* =====================================================================
   SI2 2026/2027 - Consultas SQL de referência (CampusAlimentarDM)

   Para que servem:
     1. calcular os 7 indicadores diretamente no data mart;
     2. provar que a aplicação web mostra os mesmos valores (mesmos filtros);
     3. testar a integridade dos factos depois do ETL.

   Regra dos rácios: são SEMPRE calculados a partir dos totais filtrados
   (soma do numerador / soma do denominador), nunca como média de rácios
   de cada serviço. NULLIF(denominador, 0) devolve NULL = "não aplicável".

   Os 7 indicadores:
     1 refeicoes_servidas            = Σ refeicoes_servidas                         (refeições)
     2 desperdicio_kg                = Σ desperdicio_kg                             (kg)
     3 taxa_desperdicio_pct          = 100 × Σ desperdicio_kg / Σ massa_preparada_kg (%)
     4 custo_por_refeicao_eur        = Σ custo_direto_eur / Σ refeicoes_servidas     (EUR/refeição)
     5 receita_eur                   = Σ receita_eur                                (EUR)
     6 desvio_previsao_pct           = 100 × (Σ servidas − Σ previstas) / Σ previstas (%; < 0 = previu-se a mais)
     7 aproveitamento_excedentes_pct = 100 × Σ sobra / (Σ sobra + Σ desperdicio)     (%)
   Complementar: erro_abs_previsao_pct = 100 × Σ |servidas − previstas| / Σ previstas

   Os valores esperados com os dados fornecidos estão em docs/valores_esperados.md.
   ===================================================================== */
USE CampusAlimentarDM;
GO

/* ---------- 1. Totais da rede (sem filtros) ---------- */
SELECT
    COUNT(*)                                                                         AS servicos,
    SUM(f.refeicoes_servidas)                                                        AS refeicoes_servidas,
    SUM(f.desperdicio_kg)                                                            AS desperdicio_kg,
    100.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.massa_preparada_kg), 0)             AS taxa_desperdicio_pct,
    SUM(f.custo_direto_eur) / NULLIF(SUM(f.refeicoes_servidas), 0)                   AS custo_por_refeicao_eur,
    SUM(f.receita_eur)                                                               AS receita_eur,
    100.0 * (SUM(f.refeicoes_servidas) - SUM(f.refeicoes_previstas))
          / NULLIF(SUM(f.refeicoes_previstas), 0)                                    AS desvio_previsao_pct,
    100.0 * SUM(f.sobra_aproveitada_kg)
          / NULLIF(SUM(f.sobra_aproveitada_kg) + SUM(f.desperdicio_kg), 0)           AS aproveitamento_excedentes_pct,
    100.0 * SUM(f.erro_abs_previsao) / NULLIF(SUM(f.refeicoes_previstas), 0)         AS erro_abs_previsao_pct
FROM dw.fact_servico f;
GO

/* ---------- 2. Por origem (confere a integração MYSQL + CSV_LOCAL) ---------- */
SELECT
    o.codigo_origem,
    COUNT(*)                                                                         AS servicos,
    SUM(f.refeicoes_servidas)                                                        AS refeicoes_servidas,
    SUM(f.desperdicio_kg)                                                            AS desperdicio_kg,
    100.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.massa_preparada_kg), 0)             AS taxa_desperdicio_pct,
    SUM(f.custo_direto_eur) / NULLIF(SUM(f.refeicoes_servidas), 0)                   AS custo_por_refeicao_eur,
    SUM(f.receita_eur)                                                               AS receita_eur,
    100.0 * (SUM(f.refeicoes_servidas) - SUM(f.refeicoes_previstas))
          / NULLIF(SUM(f.refeicoes_previstas), 0)                                    AS desvio_previsao_pct,
    100.0 * SUM(f.sobra_aproveitada_kg)
          / NULLIF(SUM(f.sobra_aproveitada_kg) + SUM(f.desperdicio_kg), 0)           AS aproveitamento_excedentes_pct
FROM dw.fact_servico f
JOIN dw.dim_origem o ON o.sk_origem = f.sk_origem
GROUP BY o.codigo_origem
ORDER BY o.codigo_origem;
GO

/* ---------- 3. Por unidade, ordenado pela taxa de desperdício (pergunta de negócio) ---------- */
SELECT
    u.codigo_unidade, u.nome_unidade, u.tipo_unidade_codigo, u.campus_nome,
    COUNT(*)                                                                         AS servicos,
    SUM(f.refeicoes_servidas)                                                        AS refeicoes_servidas,
    SUM(f.desperdicio_kg)                                                            AS desperdicio_kg,
    100.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.massa_preparada_kg), 0)             AS taxa_desperdicio_pct,
    SUM(f.custo_direto_eur) / NULLIF(SUM(f.refeicoes_servidas), 0)                   AS custo_por_refeicao_eur,
    SUM(f.receita_eur)                                                               AS receita_eur,
    100.0 * (SUM(f.refeicoes_servidas) - SUM(f.refeicoes_previstas))
          / NULLIF(SUM(f.refeicoes_previstas), 0)                                    AS desvio_previsao_pct,
    100.0 * SUM(f.sobra_aproveitada_kg)
          / NULLIF(SUM(f.sobra_aproveitada_kg) + SUM(f.desperdicio_kg), 0)           AS aproveitamento_excedentes_pct,
    100.0 * SUM(f.erro_abs_previsao) / NULLIF(SUM(f.refeicoes_previstas), 0)         AS erro_abs_previsao_pct
FROM dw.fact_servico f
JOIN dw.dim_unidade u ON u.sk_unidade = f.sk_unidade
GROUP BY u.codigo_unidade, u.nome_unidade, u.tipo_unidade_codigo, u.campus_nome
ORDER BY taxa_desperdicio_pct DESC;
GO

/* ---------- 4. Por tipologia de unidade ---------- */
SELECT
    u.tipo_unidade_codigo,
    COUNT(*)                                                                         AS servicos,
    SUM(f.refeicoes_servidas)                                                        AS refeicoes_servidas,
    SUM(f.desperdicio_kg)                                                            AS desperdicio_kg,
    100.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.massa_preparada_kg), 0)             AS taxa_desperdicio_pct,
    SUM(f.custo_direto_eur) / NULLIF(SUM(f.refeicoes_servidas), 0)                   AS custo_por_refeicao_eur,
    SUM(f.receita_eur)                                                               AS receita_eur,
    100.0 * (SUM(f.refeicoes_servidas) - SUM(f.refeicoes_previstas))
          / NULLIF(SUM(f.refeicoes_previstas), 0)                                    AS desvio_previsao_pct,
    100.0 * SUM(f.sobra_aproveitada_kg)
          / NULLIF(SUM(f.sobra_aproveitada_kg) + SUM(f.desperdicio_kg), 0)           AS aproveitamento_excedentes_pct
FROM dw.fact_servico f
JOIN dw.dim_unidade u ON u.sk_unidade = f.sk_unidade
GROUP BY u.tipo_unidade_codigo
ORDER BY u.tipo_unidade_codigo;
GO

/* ---------- 5. Por período de serviço (almoço / jantar) ---------- */
SELECT
    p.codigo_periodo,
    COUNT(*)                                                                         AS servicos,
    SUM(f.refeicoes_servidas)                                                        AS refeicoes_servidas,
    SUM(f.desperdicio_kg)                                                            AS desperdicio_kg,
    100.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.massa_preparada_kg), 0)             AS taxa_desperdicio_pct,
    SUM(f.custo_direto_eur) / NULLIF(SUM(f.refeicoes_servidas), 0)                   AS custo_por_refeicao_eur,
    SUM(f.receita_eur)                                                               AS receita_eur,
    100.0 * (SUM(f.refeicoes_servidas) - SUM(f.refeicoes_previstas))
          / NULLIF(SUM(f.refeicoes_previstas), 0)                                    AS desvio_previsao_pct,
    100.0 * SUM(f.sobra_aproveitada_kg)
          / NULLIF(SUM(f.sobra_aproveitada_kg) + SUM(f.desperdicio_kg), 0)           AS aproveitamento_excedentes_pct
FROM dw.fact_servico f
JOIN dw.dim_periodo p ON p.sk_periodo = f.sk_periodo
GROUP BY p.codigo_periodo
ORDER BY p.codigo_periodo;
GO

/* ---------- 6. Evolução mensal (o mesmo mês em anos diferentes fica separado) ---------- */
SELECT
    t.ano_mes,
    COUNT(*)                                                                         AS servicos,
    SUM(f.refeicoes_servidas)                                                        AS refeicoes_servidas,
    SUM(f.desperdicio_kg)                                                            AS desperdicio_kg,
    100.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.massa_preparada_kg), 0)             AS taxa_desperdicio_pct,
    SUM(f.receita_eur)                                                               AS receita_eur,
    100.0 * (SUM(f.refeicoes_servidas) - SUM(f.refeicoes_previstas))
          / NULLIF(SUM(f.refeicoes_previstas), 0)                                    AS desvio_previsao_pct
FROM dw.fact_servico f
JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
GROUP BY t.ano_mes
ORDER BY t.ano_mes;
GO

/* ---------- 7. Por fase do calendário académico (aulas / exames / férias) ---------- */
SELECT
    c.tipo_periodo,
    COUNT(*)                                                                         AS servicos,
    SUM(f.refeicoes_servidas)                                                        AS refeicoes_servidas,
    SUM(f.desperdicio_kg)                                                            AS desperdicio_kg,
    100.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.massa_preparada_kg), 0)             AS taxa_desperdicio_pct,
    100.0 * (SUM(f.refeicoes_servidas) - SUM(f.refeicoes_previstas))
          / NULLIF(SUM(f.refeicoes_previstas), 0)                                    AS desvio_previsao_pct,
    100.0 * SUM(f.sobra_aproveitada_kg)
          / NULLIF(SUM(f.sobra_aproveitada_kg) + SUM(f.desperdicio_kg), 0)           AS aproveitamento_excedentes_pct
FROM dw.fact_servico f
JOIN dw.dim_calendario_academico c ON c.sk_calendario = f.sk_calendario
GROUP BY c.tipo_periodo
ORDER BY c.tipo_periodo;
GO

/* ---------- 8. Exemplo com filtros (para comparar com a aplicação web) ----------
   Mudar os valores e aplicar os MESMOS filtros na aplicação: os números têm de ser iguais.
   NULL = filtro não aplicado. */
DECLARE @ano SMALLINT = 2025, @periodo CHAR(3) = 'ALM', @campus CHAR(4) = NULL,
        @unidade CHAR(4) = NULL, @origem VARCHAR(12) = NULL;
SELECT
    COUNT(*)                                                                         AS servicos,
    SUM(f.refeicoes_servidas)                                                        AS refeicoes_servidas,
    SUM(f.desperdicio_kg)                                                            AS desperdicio_kg,
    100.0 * SUM(f.desperdicio_kg) / NULLIF(SUM(f.massa_preparada_kg), 0)             AS taxa_desperdicio_pct,
    SUM(f.custo_direto_eur) / NULLIF(SUM(f.refeicoes_servidas), 0)                   AS custo_por_refeicao_eur,
    SUM(f.receita_eur)                                                               AS receita_eur,
    100.0 * (SUM(f.refeicoes_servidas) - SUM(f.refeicoes_previstas))
          / NULLIF(SUM(f.refeicoes_previstas), 0)                                    AS desvio_previsao_pct,
    100.0 * SUM(f.sobra_aproveitada_kg)
          / NULLIF(SUM(f.sobra_aproveitada_kg) + SUM(f.desperdicio_kg), 0)           AS aproveitamento_excedentes_pct
FROM dw.fact_servico f
JOIN dw.dim_tempo   t ON t.sk_tempo   = f.sk_tempo
JOIN dw.dim_unidade u ON u.sk_unidade = f.sk_unidade
JOIN dw.dim_periodo p ON p.sk_periodo = f.sk_periodo
JOIN dw.dim_origem  o ON o.sk_origem  = f.sk_origem
WHERE (@ano     IS NULL OR t.ano            = @ano)
  AND (@periodo IS NULL OR p.codigo_periodo = @periodo)
  AND (@campus  IS NULL OR u.campus_codigo  = @campus)
  AND (@unidade IS NULL OR u.codigo_unidade = @unidade)
  AND (@origem  IS NULL OR o.codigo_origem  = @origem);
GO

/* =====================================================================
   9. TESTES DE INTEGRIDADE - todos devem devolver o valor indicado
   ===================================================================== */

/* 9.1 Factos por origem (esperado: MYSQL 24 764, CSV_LOCAL 2 677, total 27 441) */
SELECT o.codigo_origem, COUNT(*) AS factos
FROM dw.fact_servico f JOIN dw.dim_origem o ON o.sk_origem = f.sk_origem
GROUP BY o.codigo_origem;
GO

/* 9.2 Identidade operacional duplicada (UK1) - esperado: 0 linhas */
SELECT sk_origem, id_servico_origem, COUNT(*) AS n
FROM dw.fact_servico GROUP BY sk_origem, id_servico_origem HAVING COUNT(*) > 1;
GO

/* 9.3 Mais de um serviço por unidade, data e período (UK2) - esperado: 0 linhas */
SELECT sk_unidade, sk_tempo, sk_periodo, COUNT(*) AS n
FROM dw.fact_servico GROUP BY sk_unidade, sk_tempo, sk_periodo HAVING COUNT(*) > 1;
GO

/* 9.4 Regras de negócio - esperado: 0 em todas as colunas */
SELECT
    SUM(CASE WHEN ABS(diferenca_balanco_kg) > 0.010 THEN 1 ELSE 0 END)                AS fora_tolerancia_balanco,
    SUM(CASE WHEN refeicoes_servidas > refeicoes_preparadas THEN 1 ELSE 0 END)        AS servidas_maior_preparadas,
    SUM(CASE WHEN refeicoes_previstas < 0 OR refeicoes_preparadas < 0 OR refeicoes_servidas < 0
              OR massa_preparada_kg < 0 OR massa_servida_kg < 0 OR sobra_aproveitada_kg < 0
              OR desperdicio_kg < 0 OR receita_eur < 0 OR custo_direto_eur < 0 THEN 1 ELSE 0 END) AS negativos
FROM dw.fact_servico;
GO

/* 9.5 Serviços de unidades da origem errada - esperado: 0 linhas */
SELECT u.codigo_unidade, o.codigo_origem, COUNT(*) AS n
FROM dw.fact_servico f
JOIN dw.dim_unidade u ON u.sk_unidade = f.sk_unidade
JOIN dw.dim_origem  o ON o.sk_origem  = f.sk_origem
WHERE u.origem_prevista <> o.codigo_origem
GROUP BY u.codigo_unidade, o.codigo_origem;
GO

/* 9.6 Serviços antes da abertura da unidade - esperado: 0 linhas */
SELECT u.codigo_unidade, COUNT(*) AS n
FROM dw.fact_servico f
JOIN dw.dim_unidade u ON u.sk_unidade = f.sk_unidade
JOIN dw.dim_tempo   t ON t.sk_tempo   = f.sk_tempo
WHERE t.data_completa < u.data_abertura
GROUP BY u.codigo_unidade;
GO

/* 9.7 Calendário académico coerente com a data do serviço - esperado: 0 */
SELECT COUNT(*) AS fora_do_periodo_academico
FROM dw.fact_servico f
JOIN dw.dim_tempo t                ON t.sk_tempo      = f.sk_tempo
JOIN dw.dim_calendario_academico c ON c.sk_calendario = f.sk_calendario
WHERE t.data_completa NOT BETWEEN c.data_inicio AND c.data_fim;
GO

/* 9.8 Precisão: massas do CSV convertidas de gramas sem perda
       (esperado: 0 factos com massa_preparada_kg × 1000 não inteiro) */
SELECT COUNT(*) AS massas_com_mais_de_3_casas
FROM dw.fact_servico f
JOIN dw.dim_origem o ON o.sk_origem = f.sk_origem
WHERE o.codigo_origem = 'CSV_LOCAL'
  AND massa_preparada_kg * 1000 <> FLOOR(massa_preparada_kg * 1000);
GO

/* =====================================================================
   SI2 2026/2027 - Trabalho prático
   Data mart "CampusAlimentarDM" - modelo em estrela (SQL Server)
   Campus Alimentar UPCoimbra - refeições e desperdício alimentar

   Granularidade de dw.fact_servico: 1 registo por serviço concluído e
   válido (unidade x data x período), independentemente da origem
   (MYSQL ou CSV_LOCAL).

   Convenções:
     sk_*   chave substituta (surrogate key) do data mart
     id_*   identificador operacional vindo da origem
   Esquema:
     dw  -> dimensões e tabela de factos (lidas pela API web)
   O registo do ETL (contagens, exclusões, quarentena) é guardado pelo
   próprio ETL em ficheiros (pasta etl/saida), fora da base de dados.

   Executar no SSMS (F5). Pode ser reexecutado: apaga e recria as tabelas.
   ===================================================================== */

IF DB_ID(N'CampusAlimentarDM') IS NULL
    CREATE DATABASE CampusAlimentarDM;
GO
USE CampusAlimentarDM;
GO

/* ---------- limpeza (permite reexecutar o script) ---------- */
DROP TABLE IF EXISTS dw.fact_servico;
-- remove as tabelas de controlo de uma versão anterior deste script, se existirem
DROP TABLE IF EXISTS etl.registo_rejeitado;
DROP TABLE IF EXISTS etl.execucao;
DROP TABLE IF EXISTS dw.dim_tempo;
DROP TABLE IF EXISTS dw.dim_calendario_academico;
DROP TABLE IF EXISTS dw.dim_unidade;
DROP TABLE IF EXISTS dw.dim_periodo;
DROP TABLE IF EXISTS dw.dim_origem;
GO
IF SCHEMA_ID(N'etl') IS NOT NULL EXEC (N'DROP SCHEMA etl');
IF SCHEMA_ID(N'dw')  IS NULL EXEC (N'CREATE SCHEMA dw');
GO

/* =====================================================================
   DIMENSÕES
   ===================================================================== */

/* ---------- dim_tempo: calendário diário ----------
   sk_tempo no formato AAAAMMDD (ex.: 20260317): chave substituta
   legível, ordenável e estável, convenção habitual em dimensões de data. */
CREATE TABLE dw.dim_tempo (
    sk_tempo            INT           NOT NULL,   -- AAAAMMDD
    data_completa       DATE          NOT NULL,
    ano                 SMALLINT      NOT NULL,
    semestre            TINYINT       NOT NULL,   -- 1 = jan-jun, 2 = jul-dez
    semestre_ano        CHAR(7)       NOT NULL,   -- ex.: 2026-S1
    trimestre           TINYINT       NOT NULL,
    mes_numero          TINYINT       NOT NULL,   -- ordenação de mes_nome
    mes_nome            NVARCHAR(20)  NOT NULL,   -- janeiro..dezembro
    mes_abrev           CHAR(3)       NOT NULL,   -- jan..dez
    ano_mes             CHAR(7)       NOT NULL,   -- ex.: 2026-03 (ordena como texto)
    dia                 TINYINT       NOT NULL,
    dia_semana_num      TINYINT       NOT NULL,   -- 1 = segunda ... 7 = domingo
    dia_semana_nome     NVARCHAR(20)  NOT NULL,
    fim_de_semana       BIT           NOT NULL,
    estacao             NVARCHAR(10)  NOT NULL,   -- época do ano: Inverno / Primavera / Verão / Outono
    estacao_ordem       TINYINT       NOT NULL,   -- 1..4 (ordenação de estacao)
    CONSTRAINT PK_dim_tempo PRIMARY KEY (sk_tempo),
    CONSTRAINT UQ_dim_tempo_data UNIQUE (data_completa),
    CONSTRAINT CK_dim_tempo_semestre CHECK (semestre IN (1, 2)),
    CONSTRAINT CK_dim_tempo_mes CHECK (mes_numero BETWEEN 1 AND 12),
    CONSTRAINT CK_dim_tempo_estacao CHECK (estacao_ordem BETWEEN 1 AND 4)
);
GO

/* ---------- dim_calendario_academico: períodos do ano letivo ----------
   Um registo por período académico (ex.: "2025/26 - 1.º semestre - aulas").
   O ano letivo (setembro a agosto) não coincide com o ano civil de dim_tempo.
   As férias de Natal (23/12 a 02/01) e de verão (agosto) foram OBSERVADAS nos
   dados: as cantinas centrais e os refeitórios não têm serviços nesses dias.
   As épocas de aulas e de exames são PRESSUPOSTOS do grupo (fonte_definicao).
   sk_calendario = ano de início do ano letivo x 10 + ordem (ex.: 20251). */
CREATE TABLE dw.dim_calendario_academico (
    sk_calendario       INT           NOT NULL,
    ano_letivo          CHAR(7)       NOT NULL,   -- ex.: 2025/26
    ano_letivo_inicio   SMALLINT      NOT NULL,   -- ex.: 2025 (ordenação)
    codigo_periodo_academico VARCHAR(12) NOT NULL,   -- S1_AULAS, FERIAS_NATAL, S1_EXAMES, S2_AULAS, S2_EXAMES, FERIAS_VERAO
    designacao          NVARCHAR(40)  NOT NULL,   -- ex.: 1.º semestre - aulas
    tipo_periodo        NVARCHAR(10)  NOT NULL,   -- Aulas / Exames / Férias
    semestre_letivo     NVARCHAR(15)  NOT NULL,   -- 1.º semestre / 2.º semestre / Interrupção
    ordem               TINYINT       NOT NULL,   -- 1..6 dentro do ano letivo (ordenação)
    data_inicio         DATE          NOT NULL,
    data_fim            DATE          NOT NULL,
    fonte_definicao     NVARCHAR(30)  NOT NULL,   -- Observado nos dados / Pressuposto do grupo
    CONSTRAINT PK_dim_calendario_academico PRIMARY KEY (sk_calendario),
    CONSTRAINT UQ_dim_calendario_ano_periodo UNIQUE (ano_letivo, codigo_periodo_academico),
    CONSTRAINT UQ_dim_calendario_inicio UNIQUE (data_inicio),
    CONSTRAINT CK_dim_calendario_datas CHECK (data_fim >= data_inicio),
    CONSTRAINT CK_dim_calendario_tipo CHECK (tipo_periodo IN (N'Aulas', N'Exames', N'Férias'))
);
GO

/* ---------- dim_unidade: unidade + tipo + campus + localização (desnormalizada) ---------- */
CREATE TABLE dw.dim_unidade (
    sk_unidade              INT IDENTITY(1,1) NOT NULL,
    codigo_unidade          CHAR(4)       NOT NULL,   -- U001..U016
    id_unidade_origem       SMALLINT      NOT NULL,   -- unidade.id_unidade (MySQL)
    nome_unidade            NVARCHAR(120) NOT NULL,
    tipo_unidade_codigo     VARCHAR(16)   NOT NULL,   -- CENTRAL / REFEITORIO / RESIDENCIA
    tipo_unidade_designacao NVARCHAR(60)  NOT NULL,
    campus_codigo           CHAR(4)       NOT NULL,
    campus_nome             NVARCHAR(120) NOT NULL,
    localizacao_codigo      CHAR(3)       NOT NULL,
    municipio               NVARCHAR(80)  NOT NULL,
    distrito                NVARCHAR(80)  NOT NULL,
    pais_codigo             CHAR(2)       NOT NULL,
    latitude                DECIMAL(9,6)  NOT NULL,
    longitude               DECIMAL(9,6)  NOT NULL,
    lugares_sentados        SMALLINT      NOT NULL,
    data_abertura           DATE          NOT NULL,
    origem_prevista         VARCHAR(12)   NOT NULL,   -- unidade.origem_registo: MYSQL / CSV_LOCAL
    data_ultima_atualizacao DATETIME2(0)  NOT NULL CONSTRAINT DF_dim_unidade_atualizacao DEFAULT SYSDATETIME(),  -- SCD Tipo 1
    CONSTRAINT PK_dim_unidade PRIMARY KEY (sk_unidade),
    CONSTRAINT UQ_dim_unidade_codigo UNIQUE (codigo_unidade),
    CONSTRAINT UQ_dim_unidade_id_origem UNIQUE (id_unidade_origem),
    CONSTRAINT CK_dim_unidade_origem CHECK (origem_prevista IN ('MYSQL', 'CSV_LOCAL')),
    CONSTRAINT CK_dim_unidade_lugares CHECK (lugares_sentados > 0)
);
GO

/* ---------- dim_periodo ---------- */
CREATE TABLE dw.dim_periodo (
    sk_periodo          TINYINT       NOT NULL,   -- 1 = almoço, 2 = jantar (domínio fechado e estável)
    codigo_periodo      CHAR(3)       NOT NULL,   -- ALM / JAN
    designacao          NVARCHAR(20)  NOT NULL,   -- Almoço / Jantar
    hora_inicio         TIME(0)       NOT NULL,
    hora_fim            TIME(0)       NOT NULL,
    CONSTRAINT PK_dim_periodo PRIMARY KEY (sk_periodo),
    CONSTRAINT UQ_dim_periodo_codigo UNIQUE (codigo_periodo),
    CONSTRAINT CK_dim_periodo_horas CHECK (hora_fim > hora_inicio)
);
GO

/* ---------- dim_origem ---------- */
CREATE TABLE dw.dim_origem (
    sk_origem            TINYINT       NOT NULL,
    codigo_origem        VARCHAR(12)   NOT NULL,   -- MYSQL / CSV_LOCAL
    descricao            NVARCHAR(120) NOT NULL,
    sistema_origem       NVARCHAR(80)  NOT NULL,
    unidade_massa_origem VARCHAR(2)    NOT NULL,   -- kg / g (antes da harmonização)
    CONSTRAINT PK_dim_origem PRIMARY KEY (sk_origem),
    CONSTRAINT UQ_dim_origem_codigo UNIQUE (codigo_origem)
);
GO

/* =====================================================================
   TABELA DE FACTOS
   ===================================================================== */
CREATE TABLE dw.fact_servico (
    sk_servico              BIGINT IDENTITY(1,1) NOT NULL,
    -- chaves das dimensões
    sk_tempo                INT           NOT NULL,
    sk_calendario           INT           NOT NULL,
    sk_unidade              INT           NOT NULL,
    sk_periodo              TINYINT       NOT NULL,
    sk_origem               TINYINT       NOT NULL,
    -- dimensão degenerada: identificador do serviço na sua origem
    id_servico_origem       INT           NOT NULL,
    -- medidas harmonizadas (kg e EUR)
    refeicoes_previstas     INT           NOT NULL,
    refeicoes_preparadas    INT           NOT NULL,
    refeicoes_servidas      INT           NOT NULL,
    massa_preparada_kg      DECIMAL(12,3) NOT NULL,
    massa_servida_kg        DECIMAL(12,3) NOT NULL,
    sobra_aproveitada_kg    DECIMAL(12,3) NOT NULL,
    desperdicio_kg          DECIMAL(12,3) NOT NULL,
    receita_eur             DECIMAL(12,2) NOT NULL,
    custo_direto_eur        DECIMAL(12,2) NOT NULL,
    -- colunas calculadas VIRTUAIS (sem PERSISTED): não ocupam espaço em disco,
    -- são calculadas na leitura a partir das medidas da própria linha
    desvio_previsao_refeicoes AS (refeicoes_servidas - refeicoes_previstas),        -- com sinal: < 0 = previu-se a mais
    erro_abs_previsao         AS ABS(refeicoes_servidas - refeicoes_previstas),     -- sem sinal: magnitude do erro
    diferenca_balanco_kg      AS (massa_preparada_kg - (massa_servida_kg + sobra_aproveitada_kg + desperdicio_kg)),  -- auditoria da tolerância de 0,010 kg

    CONSTRAINT PK_fact_servico PRIMARY KEY (sk_servico),
    CONSTRAINT FK_fact_servico_tempo   FOREIGN KEY (sk_tempo)   REFERENCES dw.dim_tempo (sk_tempo),
    CONSTRAINT FK_fact_servico_calendario FOREIGN KEY (sk_calendario) REFERENCES dw.dim_calendario_academico (sk_calendario),
    CONSTRAINT FK_fact_servico_unidade FOREIGN KEY (sk_unidade) REFERENCES dw.dim_unidade (sk_unidade),
    CONSTRAINT FK_fact_servico_periodo FOREIGN KEY (sk_periodo) REFERENCES dw.dim_periodo (sk_periodo),
    CONSTRAINT FK_fact_servico_origem  FOREIGN KEY (sk_origem)  REFERENCES dw.dim_origem (sk_origem),

    -- UK1: identidade operacional - (MYSQL, 42) e (CSV_LOCAL, 42) são serviços distintos
    CONSTRAINT UK1_fact_servico_identidade UNIQUE (sk_origem, id_servico_origem),
    -- UK2: no máximo um serviço por unidade, data e período
    CONSTRAINT UK2_fact_servico_unidade_data_periodo UNIQUE (sk_unidade, sk_tempo, sk_periodo),

    -- regras de negócio (segunda linha de defesa; o ETL valida antes)
    CONSTRAINT CK_fact_servico_contagens CHECK (refeicoes_previstas >= 0 AND refeicoes_preparadas >= 0
                                               AND refeicoes_servidas >= 0 AND refeicoes_servidas <= refeicoes_preparadas),
    CONSTRAINT CK_fact_servico_massas CHECK (massa_preparada_kg >= 0 AND massa_servida_kg >= 0
                                            AND sobra_aproveitada_kg >= 0 AND desperdicio_kg >= 0),
    CONSTRAINT CK_fact_servico_valores CHECK (receita_eur >= 0 AND custo_direto_eur >= 0),
    CONSTRAINT CK_fact_servico_balanco CHECK (ABS(massa_preparada_kg - (massa_servida_kg + sobra_aproveitada_kg + desperdicio_kg)) <= 0.010)
);
GO

CREATE INDEX IX_fact_servico_tempo   ON dw.fact_servico (sk_tempo);
CREATE INDEX IX_fact_servico_periodo ON dw.fact_servico (sk_periodo);
CREATE INDEX IX_fact_servico_calendario ON dw.fact_servico (sk_calendario);
GO

/* =====================================================================
   CARGA DAS DIMENSÕES ESTÁTICAS
   ===================================================================== */

/* dim_origem: 2 registos fixos, descritos no enunciado */
INSERT INTO dw.dim_origem (sk_origem, codigo_origem, descricao, sistema_origem, unidade_massa_origem) VALUES
(1, 'MYSQL',     N'Unidades ligadas ao sistema central',        N'MySQL campus_alimentar_db, tabela servico', 'kg'),
(2, 'CSV_LOCAL', N'Unidade com registo local (exportação CSV)', N'Ficheiro servicos_cantina_local.csv',        'g');
GO

/* dim_tempo: todos os dias de 2021-01-01 a 2030-12-31 (3 652 registos).
   Cobre a abertura das unidades (2021-09-01), os dados fornecidos
   (2023-01-01 a 2026-10-31) e cargas futuras.
   Nomes em português definidos no script, sem depender de SET LANGUAGE. */
WITH datas AS (
    SELECT CAST('2021-01-01' AS DATE) AS d
    UNION ALL
    SELECT DATEADD(DAY, 1, d) FROM datas WHERE d < '2030-12-31'
),
base AS (
    SELECT d,
           YEAR(d)  AS ano,
           MONTH(d) AS mes,
           DAY(d)   AS dia,
           ((DATEDIFF(DAY, '19000101', d) % 7) + 1) AS dsem   -- 1 = segunda (1900-01-01 foi segunda-feira)
    FROM datas
)
INSERT INTO dw.dim_tempo (sk_tempo, data_completa, ano, semestre, semestre_ano, trimestre, mes_numero, mes_nome,
                          mes_abrev, ano_mes, dia, dia_semana_num, dia_semana_nome, fim_de_semana, estacao, estacao_ordem)
SELECT
    ano * 10000 + mes * 100 + dia,
    d,
    ano,
    CASE WHEN mes <= 6 THEN 1 ELSE 2 END,
    CONCAT(ano, '-S', CASE WHEN mes <= 6 THEN 1 ELSE 2 END),
    (mes - 1) / 3 + 1,
    mes,
    CHOOSE(mes, N'janeiro', N'fevereiro', N'março', N'abril', N'maio', N'junho', N'julho',
                N'agosto', N'setembro', N'outubro', N'novembro', N'dezembro'),
    CHOOSE(mes, 'jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'),
    CONCAT(ano, '-', RIGHT(CONCAT('0', mes), 2)),
    dia,
    dsem,
    CHOOSE(dsem, N'segunda-feira', N'terça-feira', N'quarta-feira', N'quinta-feira',
                 N'sexta-feira', N'sábado', N'domingo'),
    CASE WHEN dsem >= 6 THEN 1 ELSE 0 END,
    -- estações meteorológicas: dez-fev, mar-mai, jun-ago, set-nov
    CASE WHEN mes IN (12, 1, 2) THEN N'Inverno' WHEN mes <= 5 THEN N'Primavera'
         WHEN mes <= 8 THEN N'Verão' ELSE N'Outono' END,
    CASE WHEN mes IN (12, 1, 2) THEN 1 WHEN mes <= 5 THEN 2 WHEN mes <= 8 THEN 3 ELSE 4 END
FROM base
OPTION (MAXRECURSION 0);
GO

/* dim_calendario_academico: 6 períodos por ano letivo, de 2020/21 a 2030/31
   (cobre todo o intervalo de dim_tempo). Os períodos são contíguos: cada dia
   pertence a exatamente um período académico. */
WITH anos AS (
    SELECT 2020 AS y
    UNION ALL
    SELECT y + 1 FROM anos WHERE y < 2030
),
modelo AS (
    -- ordem, código, designação, tipo, semestre,
    -- início (anos após o início do ano letivo, mês, dia), fim (idem), fonte
    SELECT * FROM (VALUES
        (1, 'S1_AULAS',     N'1.º semestre - aulas',  N'Aulas',  N'1.º semestre', 0,  9,  1, 0, 12, 22, N'Pressuposto do grupo'),
        (2, 'FERIAS_NATAL', N'Férias de Natal',       N'Férias', N'Interrupção',  0, 12, 23, 1,  1,  2, N'Observado nos dados'),
        (3, 'S1_EXAMES',    N'1.º semestre - exames', N'Exames', N'1.º semestre', 1,  1,  3, 1,  2, 14, N'Pressuposto do grupo'),
        (4, 'S2_AULAS',     N'2.º semestre - aulas',  N'Aulas',  N'2.º semestre', 1,  2, 15, 1,  5, 31, N'Pressuposto do grupo'),
        (5, 'S2_EXAMES',    N'2.º semestre - exames', N'Exames', N'2.º semestre', 1,  6,  1, 1,  7, 31, N'Pressuposto do grupo'),
        (6, 'FERIAS_VERAO', N'Férias de verão',       N'Férias', N'Interrupção',  1,  8,  1, 1,  8, 31, N'Observado nos dados')
    ) AS v (ordem, codigo, designacao, tipo, semestre, ai, mi, di, af, mf, df, fonte)
)
INSERT INTO dw.dim_calendario_academico (sk_calendario, ano_letivo, ano_letivo_inicio, codigo_periodo_academico,
                                         designacao, tipo_periodo, semestre_letivo, ordem, data_inicio, data_fim, fonte_definicao)
SELECT a.y * 10 + m.ordem,
       CONCAT(a.y, '/', RIGHT(CONCAT('0', (a.y + 1) % 100), 2)),
       a.y, m.codigo, m.designacao, m.tipo, m.semestre, m.ordem,
       DATEFROMPARTS(a.y + m.ai, m.mi, m.di),
       DATEFROMPARTS(a.y + m.af, m.mf, m.df),
       m.fonte
FROM anos a CROSS JOIN modelo m
OPTION (MAXRECURSION 0);
GO

/* dim_unidade, dim_periodo e fact_servico são carregadas pelo ETL
   (o cadastro MySQL é a fonte de verdade, incluindo a unidade U016). */

/* ---------- verificação ---------- */
SELECT 'dim_tempo' AS tabela, COUNT(*) AS registos, MIN(data_completa) AS primeira, MAX(data_completa) AS ultima FROM dw.dim_tempo
UNION ALL SELECT 'dim_calendario_academico', COUNT(*), MIN(data_inicio), MAX(data_fim) FROM dw.dim_calendario_academico
UNION ALL SELECT 'dim_origem', COUNT(*), NULL, NULL FROM dw.dim_origem;

/* cada dia de dim_tempo pertence a exatamente 1 período académico (resultado esperado: 0 linhas) */
SELECT t.data_completa, COUNT(c.sk_calendario) AS periodos
FROM dw.dim_tempo t
LEFT JOIN dw.dim_calendario_academico c ON t.data_completa BETWEEN c.data_inicio AND c.data_fim
GROUP BY t.data_completa
HAVING COUNT(c.sk_calendario) <> 1;
GO

/* =====================================================================
   SI2 2026/2027 - Medir o armazenamento real do data mart
   Executar depois do ETL e comparar com docs/armazenamento.md
   ===================================================================== */
USE CampusAlimentarDM;
GO

/* tamanho por tabela (dados + índices) */
SELECT s.name + '.' + t.name                                  AS tabela,
       SUM(CASE WHEN i.index_id IN (0, 1) THEN p.row_count END) AS linhas,
       CAST(SUM(p.used_page_count) * 8 / 1024.0 AS DECIMAL(10,2)) AS usado_mb,
       CAST(SUM(p.reserved_page_count) * 8 / 1024.0 AS DECIMAL(10,2)) AS reservado_mb
FROM sys.dm_db_partition_stats p
JOIN sys.tables  t ON t.object_id = p.object_id
JOIN sys.schemas s ON s.schema_id = t.schema_id
JOIN sys.indexes i ON i.object_id = p.object_id AND i.index_id = p.index_id
WHERE s.name = 'dw'
GROUP BY s.name, t.name
ORDER BY usado_mb DESC;
GO

/* tamanho de cada índice da tabela de factos */
SELECT i.name AS indice, i.type_desc AS tipo, p.row_count AS entradas,
       p.used_page_count AS paginas,
       CAST(p.used_page_count * 8 / 1024.0 AS DECIMAL(10,2)) AS usado_mb
FROM sys.dm_db_partition_stats p
JOIN sys.indexes i ON i.object_id = p.object_id AND i.index_id = p.index_id
WHERE p.object_id = OBJECT_ID('dw.fact_servico')
ORDER BY i.index_id;
GO

/* tamanho médio real de uma linha da tabela de factos (comparar com os 102 bytes estimados) */
SELECT avg_record_size_in_bytes, page_count, record_count
FROM sys.dm_db_index_physical_stats(DB_ID(), OBJECT_ID('dw.fact_servico'), 1, NULL, 'DETAILED')
WHERE index_level = 0;
GO

/* ficheiros da base (dados e log) */
SELECT name, type_desc, CAST(size * 8 / 1024.0 AS DECIMAL(10,2)) AS tamanho_mb
FROM sys.database_files;
GO

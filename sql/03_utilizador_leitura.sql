/* =====================================================================
   SI2 2026/2027 - Utilizador só de leitura para a API web

   O enunciado (secção 7, Modalidade B) exige que a API consulte o
   SQL Server com permissões apenas de leitura. Este login só pode fazer
   SELECT no esquema dw (a estrela): não pode alterar dados nem estrutura.

   Executar no SSMS depois de 01_criar_datamart.sql.
   ANTES de executar: substituir ALTERAR_PALAVRA_PASSE por uma palavra-passe
   forte e escrevê-la APENAS no webapp/api/config.ini (que não é entregue).

   Requisito: a instância tem de aceitar autenticação SQL Server
   (SSMS > propriedades do servidor > Security > "SQL Server and Windows
   Authentication mode"; depois reiniciar o serviço SQL Server).
   ===================================================================== */
USE master;
GO
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'campus_leitura')
    CREATE LOGIN campus_leitura WITH PASSWORD = N'ALTERAR_PALAVRA_PASSE',
        DEFAULT_DATABASE = CampusAlimentarDM, CHECK_POLICY = ON;
GO

USE CampusAlimentarDM;
GO
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'campus_leitura')
    CREATE USER campus_leitura FOR LOGIN campus_leitura;
GO

-- só leitura e só na estrela
GRANT SELECT ON SCHEMA::dw TO campus_leitura;
-- negações explícitas (redundantes, mas tornam a intenção verificável)
DENY INSERT, UPDATE, DELETE, ALTER ON SCHEMA::dw TO campus_leitura;
GO

/* ---------- verificação ----------
   Resultado esperado: SELECT = 1; INSERT, UPDATE, DELETE = 0 */
EXECUTE AS USER = N'campus_leitura';
SELECT HAS_PERMS_BY_NAME(N'dw.fact_servico', N'OBJECT', N'SELECT') AS pode_select,
       HAS_PERMS_BY_NAME(N'dw.fact_servico', N'OBJECT', N'INSERT') AS pode_insert,
       HAS_PERMS_BY_NAME(N'dw.fact_servico', N'OBJECT', N'UPDATE') AS pode_update,
       HAS_PERMS_BY_NAME(N'dw.fact_servico', N'OBJECT', N'DELETE') AS pode_delete;
REVERT;
GO

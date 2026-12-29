-- Azure SQL design: execute as database owner AFTER serving.sql.
-- A real deployment must create verified Entra users for actual managed identities
-- (CREATE USER [actual-identity-name] FROM EXTERNAL PROVIDER) and add them to roles.
CREATE ROLE cb_ingestion;
CREATE ROLE cb_transformation;
CREATE ROLE cb_analytics;
GRANT SELECT ON SCHEMA::reporting TO cb_analytics;
DENY SELECT ON SCHEMA::dbo TO cb_analytics;
DENY INSERT,UPDATE,DELETE ON SCHEMA::reporting TO cb_analytics;
-- No SQL grants to ingestion: landing is storage-only.
GRANT SELECT,INSERT,UPDATE,DELETE ON dbo.dim_clinic TO cb_transformation;
GRANT SELECT,INSERT,UPDATE,DELETE ON dbo.fact_appointment TO cb_transformation;
GRANT SELECT,INSERT,UPDATE,DELETE ON dbo.fact_visit TO cb_transformation;
GRANT SELECT,INSERT,UPDATE,DELETE ON dbo.fact_billing TO cb_transformation;
GRANT SELECT,INSERT,UPDATE,DELETE ON dbo.fact_payment TO cb_transformation;
GRANT SELECT,INSERT,UPDATE,DELETE ON dbo.dim_clinic_scd2 TO cb_transformation;
GRANT SELECT,INSERT,UPDATE,DELETE ON dbo.audit_lineage TO cb_transformation;
GRANT SELECT,INSERT,UPDATE ON dbo.pipeline_run TO cb_transformation;
-- dbo owns reporting schema and base tables; SQL ownership chaining allows
-- selects via reporting views without granting direct access to dbo.
-- No patient full_name or date_of_birth column exists in serving tables.
-- Negative/positive test (run admin, test DB only):
CREATE USER cb_demo_analyst WITHOUT LOGIN;
ALTER ROLE cb_analytics ADD MEMBER cb_demo_analyst;
EXECUTE AS USER='cb_demo_analyst';
SELECT TOP (1) * FROM reporting.appointment;
BEGIN TRY
 SELECT TOP (1) * FROM dbo.fact_appointment;
 THROW 50001,'Unexpected access: direct table read must fail',1;
END TRY
BEGIN CATCH
 IF ERROR_NUMBER() <> 229 BEGIN
   REVERT;
   THROW;
 END;
 PRINT 'PASS: direct base table access denied';
END CATCH;
REVERT;

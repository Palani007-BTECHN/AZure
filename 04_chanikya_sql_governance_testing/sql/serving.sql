-- Azure SQL Database T-SQL. Run once in an empty development database.
-- Load only validated curated rows in FK order, in a transaction.
CREATE TABLE dbo.dim_clinic (
 clinic_id VARCHAR(20) PRIMARY KEY, clinic_name VARCHAR(120) NOT NULL,
 city VARCHAR(80) NOT NULL, region VARCHAR(80), active_flag BIT NOT NULL
);
CREATE TABLE dbo.fact_appointment (
 appointment_id VARCHAR(30) PRIMARY KEY, patient_id VARCHAR(30) NOT NULL,
 clinic_id VARCHAR(20) NOT NULL REFERENCES dbo.dim_clinic(clinic_id),
 appointment_datetime DATETIME2 NOT NULL, appointment_status VARCHAR(30) NOT NULL,
 booking_channel VARCHAR(30) NOT NULL, CHECK(appointment_status IN ('COMPLETED','CANCELLED','NO_SHOW','BOOKED'))
);
CREATE TABLE dbo.fact_visit (
 visit_id VARCHAR(30) PRIMARY KEY, appointment_id VARCHAR(30) NOT NULL REFERENCES dbo.fact_appointment(appointment_id),
 patient_id VARCHAR(30) NOT NULL, clinic_id VARCHAR(20) NOT NULL REFERENCES dbo.dim_clinic(clinic_id),
 visit_datetime DATETIME2 NOT NULL, visit_type VARCHAR(40), visit_status VARCHAR(30)
);
CREATE TABLE dbo.fact_billing (
 bill_id VARCHAR(30) PRIMARY KEY, visit_id VARCHAR(30) NOT NULL REFERENCES dbo.fact_visit(visit_id),
 bill_date DATE NOT NULL, gross_amount DECIMAL(14,2) NOT NULL,
 discount_amount DECIMAL(14,2) NOT NULL, net_amount DECIMAL(14,2) NOT NULL,
 bill_status VARCHAR(30) NOT NULL,
 CHECK(gross_amount >= 0 AND discount_amount >= 0 AND net_amount >= 0
 AND gross_amount-discount_amount=net_amount)
);
CREATE TABLE dbo.fact_payment (
 payment_id VARCHAR(30) PRIMARY KEY, bill_id VARCHAR(30) NOT NULL REFERENCES dbo.fact_billing(bill_id),
 payment_datetime DATETIME2 NOT NULL, payment_amount DECIMAL(14,2) NOT NULL CHECK(payment_amount>=0),
 payment_status VARCHAR(30) NOT NULL
);
CREATE TABLE dbo.dim_clinic_scd2 (
 clinic_id VARCHAR(20) NOT NULL, clinic_name VARCHAR(120) NOT NULL,
 city VARCHAR(80) NOT NULL, region VARCHAR(80), active_flag BIT NOT NULL,
 effective_from DATETIME2 NOT NULL, effective_to DATETIME2 NULL,
 current_flag BIT NOT NULL, source_sequence BIGINT NOT NULL DEFAULT 0,
 PRIMARY KEY(clinic_id,effective_from),
 CHECK((current_flag=1 AND effective_to IS NULL) OR
       (current_flag=0 AND effective_to IS NOT NULL AND effective_to>effective_from))
);
CREATE UNIQUE INDEX ux_clinic_one_current ON dbo.dim_clinic_scd2(clinic_id) WHERE current_flag=1;
CREATE TABLE dbo.audit_lineage (
 dataset VARCHAR(40) NOT NULL, record_key VARCHAR(30) NOT NULL,
 source_file VARCHAR(260) NOT NULL, source_sha256 CHAR(64) NOT NULL,
 batch_id VARCHAR(80) NOT NULL, PRIMARY KEY(dataset,record_key)
);
CREATE TABLE dbo.pipeline_run (
 run_id VARCHAR(80) PRIMARY KEY, batch_id VARCHAR(80) NOT NULL,
 stage VARCHAR(40) NOT NULL, started_at DATETIME2 NOT NULL, ended_at DATETIME2,
 status VARCHAR(20) NOT NULL, rows_read BIGINT, rows_written BIGINT,
 retry_count INT NOT NULL DEFAULT 0, error_detail VARCHAR(1000)
);
GO
CREATE SCHEMA reporting AUTHORIZATION dbo;
GO
CREATE VIEW reporting.clinic AS SELECT clinic_id,clinic_name,city,region,active_flag FROM dbo.dim_clinic;
GO
CREATE VIEW reporting.appointment AS SELECT appointment_id,patient_id,clinic_id,appointment_datetime,appointment_status,booking_channel FROM dbo.fact_appointment;
GO
CREATE VIEW reporting.visit AS SELECT visit_id,appointment_id,patient_id,clinic_id,visit_datetime,visit_type,visit_status FROM dbo.fact_visit;
GO
CREATE VIEW reporting.billing AS SELECT bill_id,visit_id,bill_date,gross_amount,discount_amount,net_amount,bill_status FROM dbo.fact_billing;
GO
CREATE VIEW reporting.payment AS SELECT payment_id,bill_id,payment_datetime,payment_amount,payment_status FROM dbo.fact_payment;
GO
CREATE VIEW reporting.clinic_history AS SELECT clinic_id,clinic_name,city,region,active_flag,effective_from,effective_to,current_flag FROM dbo.dim_clinic_scd2;
GO

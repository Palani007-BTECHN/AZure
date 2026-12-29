PRAGMA foreign_keys=ON;
-- Azure SQL Database T-SQL. Run once in an empty development database.
-- Load only validated curated rows in FK order, in a transaction.
CREATE TABLE dim_clinic (
 clinic_id VARCHAR(20) PRIMARY KEY, clinic_name VARCHAR(120) NOT NULL,
 city VARCHAR(80) NOT NULL, region VARCHAR(80), active_flag BIT NOT NULL
);
CREATE TABLE fact_appointment (
 appointment_id VARCHAR(30) PRIMARY KEY, patient_id VARCHAR(30) NOT NULL,
 clinic_id VARCHAR(20) NOT NULL REFERENCES dim_clinic(clinic_id),
 appointment_datetime TEXT NOT NULL, appointment_status VARCHAR(30) NOT NULL,
 booking_channel VARCHAR(30) NOT NULL, CHECK(appointment_status IN ('COMPLETED','CANCELLED','NO_SHOW','BOOKED'))
);
CREATE TABLE fact_visit (
 visit_id VARCHAR(30) PRIMARY KEY, appointment_id VARCHAR(30) NOT NULL REFERENCES fact_appointment(appointment_id),
 patient_id VARCHAR(30) NOT NULL, clinic_id VARCHAR(20) NOT NULL REFERENCES dim_clinic(clinic_id),
 visit_datetime TEXT NOT NULL, visit_type VARCHAR(40), visit_status VARCHAR(30)
);
CREATE TABLE fact_billing (
 bill_id VARCHAR(30) PRIMARY KEY, visit_id VARCHAR(30) NOT NULL REFERENCES fact_visit(visit_id),
 bill_date TEXT NOT NULL, gross_amount DECIMAL(14,2) NOT NULL,
 discount_amount DECIMAL(14,2) NOT NULL, net_amount DECIMAL(14,2) NOT NULL,
 bill_status VARCHAR(30) NOT NULL,
 CHECK(gross_amount >= 0 AND discount_amount >= 0 AND net_amount >= 0
 AND gross_amount-discount_amount=net_amount)
);
CREATE TABLE fact_payment (
 payment_id VARCHAR(30) PRIMARY KEY, bill_id VARCHAR(30) NOT NULL REFERENCES fact_billing(bill_id),
 payment_datetime TEXT NOT NULL, payment_amount DECIMAL(14,2) NOT NULL CHECK(payment_amount>=0),
 payment_status VARCHAR(30) NOT NULL
);
CREATE TABLE dim_clinic_scd2 (
 clinic_id VARCHAR(20) NOT NULL, clinic_name VARCHAR(120) NOT NULL,
 city VARCHAR(80) NOT NULL, region VARCHAR(80), active_flag BIT NOT NULL,
 effective_from TEXT NOT NULL, effective_to TEXT NULL,
 current_flag BIT NOT NULL, source_sequence BIGINT NOT NULL DEFAULT 0,
 PRIMARY KEY(clinic_id,effective_from),
 CHECK((current_flag=1 AND effective_to IS NULL) OR
       (current_flag=0 AND effective_to IS NOT NULL AND effective_to>effective_from))
);
CREATE UNIQUE INDEX ux_clinic_one_current ON dim_clinic_scd2(clinic_id) WHERE current_flag=1;
CREATE TABLE audit_lineage (
 dataset VARCHAR(40) NOT NULL, record_key VARCHAR(30) NOT NULL,
 source_file VARCHAR(260) NOT NULL, source_sha256 CHAR(64) NOT NULL,
 batch_id VARCHAR(80) NOT NULL, PRIMARY KEY(dataset,record_key)
);
CREATE TABLE pipeline_run (
 run_id VARCHAR(80) PRIMARY KEY, batch_id VARCHAR(80) NOT NULL,
 stage VARCHAR(40) NOT NULL, started_at TEXT NOT NULL, ended_at TEXT,
 status VARCHAR(20) NOT NULL, rows_read BIGINT, rows_written BIGINT,
 retry_count INT NOT NULL DEFAULT 0, error_detail VARCHAR(1000)
);


CREATE VIEW r_clinic AS SELECT clinic_id,clinic_name,city,region,active_flag FROM dim_clinic;

CREATE VIEW r_appointment AS SELECT appointment_id,patient_id,clinic_id,appointment_datetime,appointment_status,booking_channel FROM fact_appointment;

CREATE VIEW r_visit AS SELECT visit_id,appointment_id,patient_id,clinic_id,visit_datetime,visit_type,visit_status FROM fact_visit;

CREATE VIEW r_billing AS SELECT bill_id,visit_id,bill_date,gross_amount,discount_amount,net_amount,bill_status FROM fact_billing;

CREATE VIEW r_payment AS SELECT payment_id,bill_id,payment_datetime,payment_amount,payment_status FROM fact_payment;

CREATE VIEW r_clinic_history AS SELECT clinic_id,clinic_name,city,region,active_flag,effective_from,effective_to,current_flag FROM dim_clinic_scd2;

CREATE TABLE dbo.dim_clinic (
    clinic_id VARCHAR(20) NOT NULL PRIMARY KEY,
    clinic_name VARCHAR(120) NOT NULL,
    city VARCHAR(80), region VARCHAR(80), active_flag BIT
);
CREATE TABLE dbo.fact_appointment (
    appointment_id VARCHAR(30) NOT NULL PRIMARY KEY,
    patient_id VARCHAR(30) NOT NULL,
    clinic_id VARCHAR(20) NOT NULL,
    appointment_datetime DATETIME2,
    appointment_status VARCHAR(30),
    booking_channel VARCHAR(30)
);
CREATE TABLE dbo.fact_visit (
    visit_id VARCHAR(30) NOT NULL PRIMARY KEY,
    appointment_id VARCHAR(30), patient_id VARCHAR(30),
    clinic_id VARCHAR(20), visit_datetime DATETIME2,
    visit_type VARCHAR(40), visit_status VARCHAR(30)
);
CREATE TABLE dbo.fact_billing (
    bill_id VARCHAR(30) NOT NULL PRIMARY KEY,
    visit_id VARCHAR(30), bill_date DATE,
    gross_amount DECIMAL(12,2), discount_amount DECIMAL(12,2),
    net_amount DECIMAL(12,2), bill_status VARCHAR(30)
);
CREATE TABLE dbo.fact_payment (
    payment_id VARCHAR(30) NOT NULL PRIMARY KEY,
    bill_id VARCHAR(30), payment_datetime DATETIME2,
    payment_amount DECIMAL(12,2), payment_status VARCHAR(30)
);
GO
-- Analytics-safe view: excludes full_name and date_of_birth.
CREATE VIEW dbo.vw_analytics_patient_activity AS
SELECT patient_id, COUNT(*) AS visit_count
FROM dbo.fact_visit
GROUP BY patient_id;
GO

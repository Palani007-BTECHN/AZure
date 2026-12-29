-- 1. Daily appointments by clinic, city and booking channel
SELECT CAST(a.appointment_datetime AS date) AS appointment_date,
       c.clinic_name, c.city, a.booking_channel, COUNT(*) AS appointments
FROM dbo.fact_appointment a JOIN dbo.dim_clinic c ON a.clinic_id=c.clinic_id
GROUP BY CAST(a.appointment_datetime AS date),c.clinic_name,c.city,a.booking_channel;

-- 2. Completion, cancellation and no-show rates by clinic
SELECT c.clinic_name,
       AVG(CASE WHEN UPPER(a.appointment_status)='COMPLETED' THEN 1.0 ELSE 0 END) AS completion_rate,
       AVG(CASE WHEN UPPER(a.appointment_status)='CANCELLED' THEN 1.0 ELSE 0 END) AS cancellation_rate,
       AVG(CASE WHEN UPPER(a.appointment_status)='NO_SHOW' THEN 1.0 ELSE 0 END) AS no_show_rate
FROM dbo.fact_appointment a JOIN dbo.dim_clinic c ON a.clinic_id=c.clinic_id
GROUP BY c.clinic_name;

-- 3. Monthly gross, discounts and net revenue by clinic
SELECT DATEFROMPARTS(YEAR(b.bill_date),MONTH(b.bill_date),1) AS revenue_month,
       c.clinic_name,SUM(b.gross_amount) gross_revenue,
       SUM(b.discount_amount) discounts,SUM(b.net_amount) net_revenue
FROM dbo.fact_billing b JOIN dbo.fact_visit v ON b.visit_id=v.visit_id
JOIN dbo.dim_clinic c ON v.clinic_id=c.clinic_id
GROUP BY DATEFROMPARTS(YEAR(b.bill_date),MONTH(b.bill_date),1),c.clinic_name;

-- 4. Unpaid, partially paid and overpaid bills
WITH paid AS (
 SELECT bill_id,SUM(CASE WHEN UPPER(payment_status)='SUCCESS' THEN payment_amount ELSE 0 END) paid_amount
 FROM dbo.fact_payment GROUP BY bill_id
)
SELECT b.bill_id,b.net_amount,COALESCE(p.paid_amount,0) paid_amount,
 CASE WHEN COALESCE(p.paid_amount,0)=0 THEN 'UNPAID'
      WHEN p.paid_amount<b.net_amount THEN 'PARTIALLY_PAID'
      WHEN p.paid_amount>b.net_amount THEN 'OVERPAID' ELSE 'SETTLED' END payment_state
FROM dbo.fact_billing b LEFT JOIN paid p ON b.bill_id=p.bill_id;

-- 5. Visit frequency by synthetic patient identifier
SELECT patient_id,COUNT(*) visit_count
FROM dbo.fact_visit GROUP BY patient_id;

-- 6. Clinic operational scorecard
SELECT c.clinic_name,COUNT(DISTINCT a.appointment_id) appointments,
       COUNT(DISTINCT v.visit_id) visits,COUNT(DISTINCT b.bill_id) bills,
       SUM(COALESCE(b.net_amount,0)) net_revenue
FROM dbo.dim_clinic c
LEFT JOIN dbo.fact_appointment a ON c.clinic_id=a.clinic_id
LEFT JOIN dbo.fact_visit v ON c.clinic_id=v.clinic_id
LEFT JOIN dbo.fact_billing b ON v.visit_id=b.visit_id
GROUP BY c.clinic_name;

-- 7. SCD2 historical lookup template (use actual selected date)
-- SELECT * FROM dbo.dim_clinic_scd2
-- WHERE clinic_id='C001' AND effective_from <= '2026-06-01'
--   AND (effective_to > '2026-06-01' OR effective_to IS NULL);

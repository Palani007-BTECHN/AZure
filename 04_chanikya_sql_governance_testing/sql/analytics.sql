-- Azure SQL T-SQL; analytics role needs access only to reporting schema.
-- Rates use all appointments (including BOOKED); money excludes cancelled bills.
-- 01_daily_appointments
SELECT CAST(a.appointment_datetime AS DATE) AS appointment_date,
 c.clinic_name,c.city,a.booking_channel,COUNT(*) AS appointments
FROM reporting.appointment a JOIN reporting.clinic c ON c.clinic_id=a.clinic_id
GROUP BY CAST(a.appointment_datetime AS DATE),c.clinic_name,c.city,a.booking_channel
ORDER BY appointment_date,c.clinic_name,a.booking_channel;
-- 02_appointment_rates
SELECT c.clinic_name,COUNT(a.appointment_id) AS appointments,
 ROUND(100.0*SUM(CASE WHEN a.appointment_status='COMPLETED' THEN 1 ELSE 0 END)/NULLIF(COUNT(a.appointment_id),0),2) AS completion_pct,
 ROUND(100.0*SUM(CASE WHEN a.appointment_status='CANCELLED' THEN 1 ELSE 0 END)/NULLIF(COUNT(a.appointment_id),0),2) AS cancellation_pct,
 ROUND(100.0*SUM(CASE WHEN a.appointment_status='NO_SHOW' THEN 1 ELSE 0 END)/NULLIF(COUNT(a.appointment_id),0),2) AS no_show_pct
FROM reporting.clinic c LEFT JOIN reporting.appointment a ON c.clinic_id=a.clinic_id
GROUP BY c.clinic_id,c.clinic_name ORDER BY c.clinic_id;
-- 03_monthly_revenue
SELECT DATEFROMPARTS(YEAR(b.bill_date),MONTH(b.bill_date),1) AS revenue_month,
 c.clinic_name,SUM(b.gross_amount) AS gross_revenue,SUM(b.discount_amount) AS discounts,SUM(b.net_amount) AS net_revenue
FROM reporting.billing b JOIN reporting.visit v ON b.visit_id=v.visit_id
JOIN reporting.clinic c ON c.clinic_id=v.clinic_id
WHERE UPPER(b.bill_status)<>'CANCELLED'
GROUP BY DATEFROMPARTS(YEAR(b.bill_date),MONTH(b.bill_date),1),c.clinic_id,c.clinic_name
ORDER BY revenue_month,c.clinic_name;
-- 04_payment_reconciliation
WITH paid AS (
 SELECT bill_id,SUM(CASE WHEN UPPER(payment_status)='SUCCESS' THEN payment_amount ELSE 0 END) AS paid_amount
 FROM reporting.payment GROUP BY bill_id
)
SELECT b.bill_id,b.net_amount,COALESCE(p.paid_amount,0) AS paid_amount,
 b.net_amount-COALESCE(p.paid_amount,0) AS balance,
 CASE WHEN UPPER(b.bill_status)='CANCELLED' THEN 'CANCELLED_REVIEW'
 WHEN COALESCE(p.paid_amount,0)>b.net_amount THEN 'OVERPAID'
 WHEN COALESCE(p.paid_amount,0)=b.net_amount THEN 'SETTLED'
 WHEN COALESCE(p.paid_amount,0)=0 THEN 'UNPAID'
 ELSE 'PARTIALLY_PAID' END AS payment_state
FROM reporting.billing b LEFT JOIN paid p ON p.bill_id=b.bill_id ORDER BY b.bill_id;
-- 05_visit_frequency
SELECT patient_id,COUNT(*) AS visits FROM reporting.visit GROUP BY patient_id ORDER BY patient_id;
-- 06_clinic_scorecard
-- Aggregate each fact separately BEFORE joining, preventing fan-out/double-counting.
WITH a AS (SELECT clinic_id,COUNT(*) AS appointments FROM reporting.appointment GROUP BY clinic_id),
 v AS (SELECT clinic_id,COUNT(*) AS visits FROM reporting.visit GROUP BY clinic_id),
 b AS (SELECT v.clinic_id,COUNT(*) AS bills,SUM(b.net_amount) AS net_revenue
 FROM reporting.billing b JOIN reporting.visit v ON b.visit_id=v.visit_id
 WHERE UPPER(b.bill_status)<>'CANCELLED' GROUP BY v.clinic_id)
SELECT c.clinic_name,COALESCE(a.appointments,0) AS appointments,COALESCE(v.visits,0) AS visits,
 COALESCE(b.bills,0) AS bills,COALESCE(b.net_revenue,0) AS net_revenue
FROM reporting.clinic c LEFT JOIN a ON a.clinic_id=c.clinic_id
LEFT JOIN v ON v.clinic_id=c.clinic_id LEFT JOIN b ON b.clinic_id=c.clinic_id ORDER BY c.clinic_id;
-- 07_historical_clinic
-- Replace this demo as-of date with the desired timestamp, using a bound parameter in apps.
SELECT clinic_id,clinic_name,city,region,effective_from,effective_to,current_flag
FROM reporting.clinic_history
WHERE effective_from<='2026-12-29T00:00:00' AND (effective_to>'2026-12-29T00:00:00' OR effective_to IS NULL)
ORDER BY clinic_id;

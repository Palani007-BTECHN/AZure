# Fault injection and recovery

Run `python tests/test_recovery.py`. Six deterministic, isolated recovery simulations plus a view-only access test run automatically; see evidence/test_console.txt and evidence/failure_recovery_results.json for actual outputs.

| Case | Injected failure | Recovery / assertion |
|---|---|---|
| 01 Watermark | Watermark wrongly advances from 1 to 3 before successful processing | Restore last committed checkpoint 1, replay IDs 2–3; target IDs 1–3 exactly once; final watermark 3 |
| 02 Duplicate CDC | Deliver seq 2 twice | Second event rejected; historical/current versions intact; historical city lookup succeeds |
| 03 Out-of-order | Deliver seq 3 after seq 5 | Stale sequence ignored; current seq 5 remains |
| 04 Schema drift | Rename clinic_name | Missing required column detected; transaction aborted, zero target rows; correct header and rerun |
| 05 Partial publication | Fail after first Gold row inserted | Transaction rollback; restart from intact Bronze, repeat without duplicate rows |
| 06 Financial mismatch | Correct bill from 1000 to 800 after 1000 paid | One updated bill, overpayment 200, revenue 800; scorecard does not multiply bill |
| 07 Privacy | Analytics identity requests restricted or direct base data/write | SQLite authorizer denies all; safe view remains readable |

Every test is local; no actual ADF/Databricks failures are claimed. 01–03 and 05 model enhanced recovery logic, not integration tests of Pavan/Balaram's current implementation. 04 checks the actual loader and quarantines logically by rejecting the whole supplied file; a deployed pipeline should copy rejects and reason to the quarantine zone. 06 exercises actual local KPI SQL. 07 demonstrates view-only policy via SQLite authorizer. Production integration must run equivalent faults against the real pipeline, capture ADF pipeline/activity IDs, Delta versions, actual SQL permission test and screenshots, and validate upstream audit logs. Preserve the last **committed** checkpoint and only advance on end-to-end publication success.

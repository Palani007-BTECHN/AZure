# Mandatory failure-injection and recovery evidence

Capture test input, expected behavior, actual result, run/batch ID and screenshot/log for each case.

1. **Watermark failure:** simulate copy success followed by transform failure. Verify watermark is not advanced; rerun processes the same source window.
2. **Duplicate CDC delivery:** replay identical events twice. Verify idempotent result and no extra SCD2 current version.
3. **Out-of-order update:** deliver lower `source_sequence` after higher sequence. Verify stale event is rejected.
4. **Schema drift:** rename a required column or change a type. Verify detection, quarantine or documented compatibility mapping.
5. **Partial pipeline failure:** fail Gold publication after ingestion/processing. Restart from the correct stage without duplicate output.
6. **Financial mismatch:** deliver a corrected bill after payment. Reconcile paid amount against corrected net amount without double-counting revenue.

Minimum acceptance: at least five scenarios demonstrated with evidence.

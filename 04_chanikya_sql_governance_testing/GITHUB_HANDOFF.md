# GitHub handoff – Chanikya Gunji

Repository: https://github.com/Palani007-BTECHN/AZure
Target: main; use a separate branch (chanikya-sql-governance) and PR.
The existing GitHub root has 01_, 02_, 03_ member folders; add only
04_chanikya_sql_governance_testing at the root. Do not replace shared outputs
or another member's files.

After downloading and extracting the final ZIP, copy the folder into the cloned
AZure repository, then run:

    git switch -c chanikya-sql-governance
    git add 04_chanikya_sql_governance_testing
    git status
    git commit -m "Add CareBridge SQL analytics, governance and recovery evidence"
    git push -u origin chanikya-sql-governance

Open a pull request to main. If the branch already exists, switch to it instead
and inspect the changes before committing. Collaborator access or an authorized
fork is required. No credentials should be shared in chat or committed.

PR title: Day 08 – Azure SQL Serving, KPIs, Security and Recovery

PR description:
- Seven analytical SQL queries and analytics-safe views.
- Corrected clinic scorecard fan-out and billing/payment reconciliation.
- Entra ID/RBAC/ACL/Unity Catalog/Key Vault design and Azure SQL role script.
- Executed 6 isolated failure simulations + access test, with JSON/console evidence.
- Executed local equivalent on 15,000 synthetic transactions per dataset;
  includes KPI CSVs, reconciliation, run log and source lineage.
- Azure SQL deployment and live ADF/Databricks integration not performed.

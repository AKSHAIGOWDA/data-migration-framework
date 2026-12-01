# Legacy-to-Cloud Data Migration Framework (Oracle / Teradata → BigQuery)

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![BigQuery](https://img.shields.io/badge/BigQuery-669DF6?style=flat-square&logo=googlebigquery&logoColor=white)](https://cloud.google.com/bigquery)
[![Oracle](https://img.shields.io/badge/Oracle-F80000?style=flat-square&logo=oracle&logoColor=white)](https://www.oracle.com/database/)
[![Teradata](https://img.shields.io/badge/Teradata-F37440?style=flat-square&logo=teradata&logoColor=white)](https://www.teradata.com/)

A modular **source-to-target data migration framework** designed for migrating legacy **Oracle** and **Teradata** schemas and datasets to **Google BigQuery**, complete with automated type mapping, incremental watermarking, dead-letter error handling, and row-count/checksum reconciliation.

> All included datasets are 100% synthetic.

---

## Architecture

```text
Oracle / Teradata Source (Synthetic CSV / JDBC Extract)
        │
        ├──► [1. Schema Mapper] (Oracle/Teradata types → BigQuery DDL)
        │
        ├──► [2. Incremental Migrator] (Watermark filter + Type coercion + Dead-letter queue)
        │
        └──► [3. Reconciler] (Row-count, Primary-Key hash checksum & Numeric sum validation)
```

---

## Folder Structure

```text
data-migration-framework/
├── data/
│   ├── synthetic_oracle_accounts.csv
│   └── synthetic_teradata_txns.csv
├── src/
│   └── migration/
│       ├── __init__.py
│       ├── schema_mapper.py     # Oracle & Teradata → BigQuery type & DDL generator
│       ├── migrator.py          # Incremental migration, coercion & error handling
│       ├── reconciler.py        # Row-count & checksum reconciliation
│       └── cli.py               # End-to-end migration CLI
├── tests/
│   └── test_migration.py        # Schema mapping, incremental & reconciliation tests
└── README.md
```

---

## Quick Start & Testing

```bash
python -m src.migration.cli --source-dialect oracle --source data/synthetic_oracle_accounts.csv --table accounts
python -m unittest discover -s tests -v
```

"""CLI entrypoint for the Data Migration Framework."""

import argparse
import json

from src.migration.migrator import IncrementalMigrator
from src.migration.reconciler import reconcile_migration
from src.migration.schema_mapper import ColumnDef, generate_bigquery_ddl


def main() -> None:
    parser = argparse.ArgumentParser(description="Run legacy-to-BigQuery migration simulation.")
    parser.add_argument("--source-dialect", choices=["oracle", "teradata"], default="oracle")
    parser.add_argument("--source", default="data/synthetic_oracle_accounts.csv")
    parser.add_argument("--table", default="accounts")
    parser.add_argument("--pk", default="account_id")
    parser.add_argument("--db", default="migration_target.db")
    args = parser.parse_args()

    ddl = generate_bigquery_ddl(
        "migrated_analytics",
        args.table,
        args.source_dialect,
        [
            ColumnDef(args.pk, "VARCHAR2(50)" if args.source_dialect == "oracle" else "VARCHAR(50)", False),
            ColumnDef("updated_at", "TIMESTAMP", False),
        ],
    )

    migrator = IncrementalMigrator(args.db)
    try:
        res = migrator.migrate_csv(args.source, args.table, args.pk, "updated_at")
        rec = reconcile_migration(args.source, migrator.conn, args.table, args.pk)
        print(
            json.dumps(
                {
                    "ddl_preview": ddl,
                    "migrated_rows": res.migrated_rows,
                    "failed_rows": res.failed_rows,
                    "reconciled": rec.passed,
                },
                indent=2,
            )
        )
    finally:
        migrator.close()


if __name__ == "__main__":
    main()

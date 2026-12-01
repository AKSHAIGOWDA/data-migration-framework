from pathlib import Path
import tempfile
import unittest

from src.migration.migrator import IncrementalMigrator
from src.migration.reconciler import reconcile_migration
from src.migration.schema_mapper import ColumnDef, generate_bigquery_ddl, map_type_to_bigquery


class TestDataMigrationFramework(unittest.TestCase):
    def test_oracle_and_teradata_type_mapping(self) -> None:
        self.assertEqual(map_type_to_bigquery("oracle", "VARCHAR2(100)"), "STRING")
        self.assertEqual(map_type_to_bigquery("oracle", "NUMBER(10,0)"), "INT64")
        self.assertEqual(map_type_to_bigquery("oracle", "NUMBER(12,2)"), "NUMERIC")
        self.assertEqual(map_type_to_bigquery("teradata", "BYTEINT"), "INT64")
        self.assertEqual(map_type_to_bigquery("teradata", "DECIMAL(18,2)"), "NUMERIC")

        ddl = generate_bigquery_ddl(
            "core_dw",
            "accounts",
            "oracle",
            [ColumnDef("account_id", "VARCHAR2(32)", False), ColumnDef("balance", "NUMBER(12,2)", True)],
        )
        self.assertIn("`account_id` STRING NOT NULL", ddl)
        self.assertIn("`balance` NUMERIC", ddl)

    def test_incremental_migration_and_reconciliation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "target.db")
            migrator = IncrementalMigrator(db_path)
            try:
                first = migrator.migrate_csv(
                    "data/synthetic_oracle_accounts.csv", "accounts", "account_id", "updated_at"
                )
                self.assertEqual(first.migrated_rows, 3)
                self.assertEqual(first.failed_rows, 0)

                second = migrator.migrate_csv(
                    "data/synthetic_oracle_accounts.csv", "accounts", "account_id", "updated_at"
                )
                self.assertEqual(second.migrated_rows, 0)

                report = reconcile_migration(
                    "data/synthetic_oracle_accounts.csv", migrator.conn, "accounts", "account_id"
                )
                self.assertTrue(report.passed)
                self.assertEqual(report.source_count, 3)
                self.assertEqual(report.target_count, 3)
            finally:
                migrator.close()


if __name__ == "__main__":
    unittest.main()

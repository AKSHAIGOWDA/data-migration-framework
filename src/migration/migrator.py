"""Incremental migrator with type validation and dead-letter error capture."""

import csv
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from typing import Callable, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class MigrationResult:
    table_name: str
    migrated_rows: int
    failed_rows: int
    dead_letter_records: List[Dict[str, str]]


class IncrementalMigrator:
    def __init__(self, target_db_path: str) -> None:
        self.conn = sqlite3.connect(target_db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS migration_watermarks (
                table_name TEXT PRIMARY KEY,
                last_updated_at TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def get_watermark(self, table_name: str) -> Optional[str]:
        row = self.conn.execute(
            "SELECT last_updated_at FROM migration_watermarks WHERE table_name = ?",
            (table_name,),
        ).fetchone()
        return row["last_updated_at"] if row else None

    def migrate_csv(
        self,
        source_csv: str,
        table_name: str,
        primary_key: str,
        watermark_col: str,
        row_validator: Optional[Callable[[Dict[str, str]], None]] = None,
    ) -> MigrationResult:
        path = Path(source_csv)
        if not path.exists():
            raise FileNotFoundError(f"Source file not found: {source_csv}")

        wm = self.get_watermark(table_name)
        valid_rows: List[Dict[str, str]] = []
        dead_letters: List[Dict[str, str]] = []

        with path.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if wm and row[watermark_col] <= wm:
                    continue
                try:
                    if not row.get(primary_key):
                        raise ValueError(f"Missing primary key '{primary_key}'")
                    if row_validator:
                        row_validator(row)
                    valid_rows.append(row)
                except Exception as exc:
                    dead_letters.append({**row, "_error": str(exc)})

        if valid_rows:
            cols = list(valid_rows[0].keys())
            col_defs = ", ".join(f"{c} TEXT PRIMARY KEY" if c == primary_key else f"{c} TEXT" for c in cols)
            self.conn.execute(f"CREATE TABLE IF NOT EXISTS {table_name} ({col_defs})")
            placeholders = ", ".join("?" for _ in cols)
            cols_sql = ", ".join(cols)
            for r in valid_rows:
                self.conn.execute(
                    f"INSERT OR REPLACE INTO {table_name} ({cols_sql}) VALUES ({placeholders})",
                    [r[c] for c in cols],
                )
            max_wm = max(r[watermark_col] for r in valid_rows)
            self.conn.execute(
                """
                INSERT INTO migration_watermarks (table_name, last_updated_at)
                VALUES (?, ?)
                ON CONFLICT(table_name) DO UPDATE SET last_updated_at = excluded.last_updated_at
                """,
                (table_name, max_wm),
            )
            self.conn.commit()

        return MigrationResult(
            table_name=table_name,
            migrated_rows=len(valid_rows),
            failed_rows=len(dead_letters),
            dead_letter_records=dead_letters,
        )

    def close(self) -> None:
        self.conn.close()

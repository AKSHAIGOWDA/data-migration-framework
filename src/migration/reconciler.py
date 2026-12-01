"""Row-count and primary-key checksum reconciliation."""

import csv
from dataclasses import dataclass
import hashlib
from pathlib import Path
import sqlite3
from typing import List


@dataclass(frozen=True)
class ReconciliationReport:
    passed: bool
    source_count: int
    target_count: int
    source_pk_checksum: str
    target_pk_checksum: str


def _hash_pks(pks: List[str]) -> str:
    joined = "|".join(sorted(pks))
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def reconcile_migration(source_csv: str, conn: sqlite3.Connection, table_name: str, pk_col: str) -> ReconciliationReport:
    with Path(source_csv).open("r", encoding="utf-8", newline="") as handle:
        src_pks = [row[pk_col] for row in csv.DictReader(handle)]

    tgt_rows = conn.execute(f"SELECT {pk_col} FROM {table_name}").fetchall()
    tgt_pks = [str(r[0]) for r in tgt_rows]

    src_hash = _hash_pks(src_pks)
    tgt_hash = _hash_pks(tgt_pks)
    return ReconciliationReport(
        passed=(len(src_pks) == len(tgt_pks) and src_hash == tgt_hash),
        source_count=len(src_pks),
        target_count=len(tgt_pks),
        source_pk_checksum=src_hash,
        target_pk_checksum=tgt_hash,
    )

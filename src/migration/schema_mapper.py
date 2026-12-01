"""Oracle & Teradata to BigQuery schema and data-type mapper."""

from dataclasses import dataclass
import re
from typing import Dict, List


@dataclass(frozen=True)
class ColumnDef:
    name: str
    source_type: str
    nullable: bool = True


_ORACLE_MAP: Dict[str, str] = {
    "VARCHAR2": "STRING",
    "NVARCHAR2": "STRING",
    "CHAR": "STRING",
    "CLOB": "STRING",
    "DATE": "DATETIME",
    "TIMESTAMP": "TIMESTAMP",
    "INTEGER": "INT64",
    "FLOAT": "FLOAT64",
    "BINARY_DOUBLE": "FLOAT64",
    "BLOB": "BYTES",
}

_TERADATA_MAP: Dict[str, str] = {
    "VARCHAR": "STRING",
    "CHAR": "STRING",
    "BYTEINT": "INT64",
    "SMALLINT": "INT64",
    "INTEGER": "INT64",
    "BIGINT": "INT64",
    "DATE": "DATE",
    "TIMESTAMP": "TIMESTAMP",
    "FLOAT": "FLOAT64",
}


def map_type_to_bigquery(dialect: str, source_type: str) -> str:
    """Convert an Oracle or Teradata column type to BigQuery Standard SQL type."""
    d = dialect.strip().lower()
    raw = source_type.strip().upper()

    num_match = re.match(r"^(NUMBER|DECIMAL|NUMERIC)\s*\(\s*(\d+)\s*(?:,\s*(\d+)\s*)?\)$", raw)
    if num_match:
        scale = int(num_match.group(3) or 0)
        return "INT64" if scale == 0 else "NUMERIC"
    if raw in ("NUMBER", "DECIMAL", "NUMERIC"):
        return "NUMERIC"

    base = raw.split("(")[0].strip()
    mapping = _ORACLE_MAP if d == "oracle" else _TERADATA_MAP if d == "teradata" else None
    if mapping is None:
        raise ValueError(f"Unsupported dialect: {dialect}")
    if base not in mapping:
        raise ValueError(f"Unmapped {dialect} type: {source_type}")
    return mapping[base]


def generate_bigquery_ddl(dataset: str, table: str, dialect: str, columns: List[ColumnDef]) -> str:
    """Generate a BigQuery CREATE TABLE DDL statement from source column definitions."""
    lines = []
    for col in columns:
        bq_type = map_type_to_bigquery(dialect, col.source_type)
        null_sql = "" if col.nullable else " NOT NULL"
        lines.append(f"  `{col.name}` {bq_type}{null_sql}")
    body = ",\n".join(lines)
    return f"CREATE TABLE IF NOT EXISTS `{dataset}.{table}` (\n{body}\n);"

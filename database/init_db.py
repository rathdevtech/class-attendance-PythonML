from __future__ import annotations

from pathlib import Path

from database.connection import Database
from sample_data.seed import seed_defaults


def initialize_database(database: Database) -> None:
    schema_path = Path(__file__).with_name("schema.sql")
    schema_sql = schema_path.read_text(encoding="utf-8")
    database.execute_script(schema_sql)
    seed_defaults(database)

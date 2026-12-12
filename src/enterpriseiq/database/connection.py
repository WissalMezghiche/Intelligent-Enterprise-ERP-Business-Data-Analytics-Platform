"""DuckDB connection helpers with read-only analytical access."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from enterpriseiq.config.logging import get_logger
from enterpriseiq.config.settings import get_settings

logger = get_logger(__name__)


def warehouse_path() -> Path:
    settings = get_settings()
    path = settings.duckdb_file
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_connection(read_only: bool = False) -> Iterator[duckdb.DuckDBPyConnection]:
    path = warehouse_path()
    if read_only and not path.exists():
        raise FileNotFoundError(f"Warehouse not found: {path}")
    conn = duckdb.connect(str(path), read_only=read_only)
    try:
        yield conn
    finally:
        conn.close()


def execute_sql(sql: str, params: list[Any] | tuple[Any, ...] | None = None) -> None:
    with get_connection(read_only=False) as conn:
        if params:
            conn.execute(sql, params)
        else:
            conn.execute(sql)


def query_df(
    sql: str,
    params: list[Any] | tuple[Any, ...] | None = None,
    read_only: bool = True,
) -> pd.DataFrame:
    with get_connection(read_only=read_only) as conn:
        if params:
            return conn.execute(sql, params).df()
        return conn.execute(sql).df()


def table_exists(table_name: str, schema: str = "main") -> bool:
    sql = """
        SELECT COUNT(*) AS n
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
    """
    try:
        df = query_df(sql, [schema, table_name], read_only=True)
        return int(df.iloc[0]["n"]) > 0
    except Exception:
        return False


def list_tables(schema: str | None = None) -> pd.DataFrame:
    if schema:
        return query_df(
            """
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema = ?
            ORDER BY table_schema, table_name
            """,
            [schema],
        )
    return query_df(
        """
        SELECT table_schema, table_name
        FROM information_schema.tables
        ORDER BY table_schema, table_name
        """
    )

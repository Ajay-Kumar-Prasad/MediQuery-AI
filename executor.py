"""
executor.py
-----------
Executes a generated SQL query against AlloyDB and
returns formatted results as a list of dicts.
"""

import psycopg2
from config.db_config import DB_CONFIG, MAX_RESULT_ROWS, SQL_TIMEOUT_SECS


# ── Connection factory ────────────────────────────────────────────────────────

def get_connection():
    """Returns a new psycopg2 connection to AlloyDB."""
    return psycopg2.connect(**DB_CONFIG)


# ── Query executor ────────────────────────────────────────────────────────────

def execute_query(sql: str, conn) -> dict:
    try:
        with conn.cursor() as cur:
            cur.execute(f"SET statement_timeout = '{SQL_TIMEOUT_SECS}s'")
            cur.execute(sql)
            columns = [desc[0] for desc in cur.description] if cur.description else []
            rows    = cur.fetchmany(MAX_RESULT_ROWS)
            return {
                "success": True,
                "columns": columns,
                "rows":    rows,
                "count":   len(rows),
                "error":   None,
            }
    except psycopg2.Error as e:
        conn.rollback()
        return {
            "success": False,
            "columns": [],
            "rows":    [],
            "count":   0,
            "error":   str(e).strip(),
        }


# ── Result formatter ──────────────────────────────────────────────────────────

def format_results(result: dict) -> str:
    """
    Pretty-prints query results as an aligned text table.
    """
    if not result["success"]:
        return f"\n  ERROR: {result['error']}\n"

    if result["count"] == 0:
        return "\n  No results found.\n"

    columns = result["columns"]
    rows    = result["rows"]

    # Calculate column widths
    col_widths = [len(str(c)) for c in columns]
    for row in rows:
        for i, val in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(val) if val is not None else "NULL"))

    # Build separator line
    sep = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"

    # Build header
    header = "|" + "|".join(
        f" {str(c).ljust(col_widths[i])} " for i, c in enumerate(columns)
    ) + "|"

    # Build rows
    lines = [sep, header, sep]
    for row in rows:
        line = "|" + "|".join(
            f" {str(v if v is not None else 'NULL').ljust(col_widths[i])} "
            for i, v in enumerate(row)
        ) + "|"
        lines.append(line)
    lines.append(sep)
    lines.append(f"  {result['count']} row(s) returned.")

    return "\n" + "\n".join(lines) + "\n"


def results_to_dicts(result: dict) -> list:
    """
    Converts query results to a list of dicts (for API / JSON use).
    """
    if not result["success"] or result["count"] == 0:
        return []
    return [
        {col: (row[i] if row[i] is not None else None)
         for i, col in enumerate(result["columns"])}
        for row in result["rows"]
    ]
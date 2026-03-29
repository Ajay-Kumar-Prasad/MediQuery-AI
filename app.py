"""
app.py
------
MediQuery AI — Main CLI Application

Accepts a natural language query from the user,
translates it to SQL via AlloyDB AI (Vertex AI text-bison),
executes it against the patient records database,
and prints formatted results.

Usage:
    python app.py
    python app.py --query "Show me diabetic patients over 60"
    python app.py --demo     # runs all 5 sample queries
"""

import argparse
import sys
import textwrap

import psycopg2

from nl_to_sql   import translate_nl_to_sql, is_safe_query
from executor    import get_connection, execute_query, format_results
from config.db_config import DB_CONFIG


# ── Banner ────────────────────────────────────────────────────────────────────

BANNER = """
╔══════════════════════════════════════════════════════════════════╗
║           MediQuery AI  —  Hospital Patient Records              ║
║      Natural Language Query System · Powered by AlloyDB AI       ║
║                  GenAI Academy APAC · Track 3                    ║
╚══════════════════════════════════════════════════════════════════╝
"""

# ── Demo queries ──────────────────────────────────────────────────────────────

DEMO_QUERIES = [
    "Show me diabetic patients over 60 who haven't visited in the last 6 months",
    "Which patients are currently on more than 3 active medications?",
    "What are the top 5 most common conditions among patients aged 40 to 60?",
    "List all severe cases admitted to cardiology in 2024",
    "Show patients flagged as overdue for a checkup who also have a chronic condition",
]


# ── Core pipeline ─────────────────────────────────────────────────────────────

def run_query(nl_query: str, conn, verbose: bool = True) -> dict:
    """
    Full pipeline: NL → SQL → Execute → Return results.

    Returns a dict with:
        nl_query   : original user input
        sql        : generated SQL
        result     : executor result dict
        formatted  : formatted table string
    """
    if verbose:
        print(f"\n  Query  : {nl_query}")
        print("  Status : Translating to SQL via AlloyDB AI ...")

    # Step 1 — NL → SQL
    try:
        sql = translate_nl_to_sql(nl_query, conn)
    except Exception as e:
        msg = f"Translation failed: {e}"
        if verbose:
            print(f"  ERROR  : {msg}")
        return {"nl_query": nl_query, "sql": None, "result": None, "formatted": msg}

    if verbose:
        print(f"  SQL    :\n")
        for line in sql.splitlines():
            print(f"           {line}")
        print()

    # Step 2 — Safety check
    if not is_safe_query(sql):
        msg = "Generated SQL was rejected (non-SELECT or unsafe statement)."
        if verbose:
            print(f"  WARN   : {msg}")
        return {"nl_query": nl_query, "sql": sql, "result": None, "formatted": msg}

    # Step 3 — Execute
    if verbose:
        print("  Status : Executing query ...")

    result    = execute_query(sql, conn)
    formatted = format_results(result)

    if verbose:
        print(formatted)

    return {
        "nl_query":  nl_query,
        "sql":       sql,
        "result":    result,
        "formatted": formatted,
    }


# ── Interactive REPL ──────────────────────────────────────────────────────────

def interactive_loop(conn):
    """
    Interactive CLI loop. User types natural language queries.
    Type 'exit' or 'quit' to stop. Type 'demo' to run all sample queries.
    """
    print(BANNER)
    print("  Type a natural language question about patient records.")
    print("  Commands: 'demo' — run sample queries  |  'exit' — quit\n")

    while True:
        try:
            user_input = input("  Enter your query: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n  Goodbye.\n")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "q"):
            print("\n  Goodbye.\n")
            break

        if user_input.lower() == "demo":
            run_demo(conn)
            continue

        print()
        run_query(user_input, conn, verbose=True)


# ── Demo mode ─────────────────────────────────────────────────────────────────

def run_demo(conn):
    """Runs all 5 sample queries with headers."""
    print("\n" + "=" * 68)
    print("  DEMO MODE — Running all 5 sample queries")
    print("=" * 68)

    for i, query in enumerate(DEMO_QUERIES, 1):
        print(f"\n{'─' * 68}")
        print(f"  Sample Query {i} of {len(DEMO_QUERIES)}")
        print("─" * 68)
        run_query(query, conn, verbose=True)

    print("\n" + "=" * 68)
    print("  Demo complete.")
    print("=" * 68 + "\n")


# ── CLI argument mode ─────────────────────────────────────────────────────────

def run_single(nl_query: str, conn):
    """Runs a single query passed via --query flag."""
    print(BANNER)
    run_query(nl_query, conn, verbose=True)


# ── Connection check ──────────────────────────────────────────────────────────

def check_connection():
    """Verifies AlloyDB connectivity before starting."""
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT version()")
            version = cur.fetchone()[0]
        print(f"\n  Connected: {version[:60]}...")
        return conn
    except psycopg2.OperationalError as e:
        print(f"\n  ERROR: Cannot connect to AlloyDB.")
        print(f"  Details: {e}")
        print(f"\n  Check your ALLOYDB_HOST and ALLOYDB_PASSWORD in config/db_config.py")
        print(f"  or set environment variables: ALLOYDB_HOST, ALLOYDB_PASSWORD\n")
        sys.exit(1)


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="MediQuery AI — Natural language patient record queries"
    )
    parser.add_argument(
        "--query", "-q",
        type=str,
        default=None,
        help="Run a single natural language query and exit"
    )
    parser.add_argument(
        "--demo", "-d",
        action="store_true",
        help="Run all 5 sample demo queries and exit"
    )
    args = parser.parse_args()

    conn = check_connection()

    try:
        if args.demo:
            print(BANNER)
            run_demo(conn)
        elif args.query:
            run_single(args.query, conn)
        else:
            interactive_loop(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
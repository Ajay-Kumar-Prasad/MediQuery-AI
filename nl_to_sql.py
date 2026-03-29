"""
nl_to_sql.py
------------
Core engine: converts a natural language query into SQL
using AlloyDB AI (google_ml_integration + Vertex AI text-bison).

The model is called directly inside AlloyDB via google_ml.predict(),
so the NL → SQL translation runs in the database itself.
"""

import re
import psycopg2
from config.db_config import DB_CONFIG, VERTEX_MODEL_ID, SCHEMA_CONTEXT, SQL_TIMEOUT_SECS


# ── Prompt builder ────────────────────────────────────────────────────────────

def build_prompt(nl_query: str) -> str:
    """
    Constructs the full prompt sent to Vertex AI text-bison.
    Includes schema context + strict output rules + the user query.
    """
    return f"""You are a PostgreSQL expert. Convert the following natural language question
into a single valid PostgreSQL SELECT query using the schema below.

{SCHEMA_CONTEXT}

Rules:
- Output ONLY the SQL query, nothing else.
- Do not include any explanation, comments, or markdown.
- Do not use backticks or code fences.
- The query must be a SELECT statement only (no INSERT, UPDATE, DELETE).
- End the query with a semicolon.

Natural language question: {nl_query}

SQL query:"""


# ── AlloyDB AI call ───────────────────────────────────────────────────────────

def translate_nl_to_sql(nl_query: str, conn) -> str:
    """
    Calls Gemini via Vertex AI to translate NL → SQL.
    Uses GCP project credentials — no API key needed.
    """
    from google import genai
    from google.genai import types
    import os

    project_id = "adk-mcp-490717"
    client = genai.Client(
        vertexai=True,
        project=project_id,
        location="us-central1"
    )

    prompt = build_prompt(nl_query)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0)
    )
    raw = response.text.strip()
    return clean_sql(raw)

# ── SQL cleaner ───────────────────────────────────────────────────────────────

def clean_sql(raw: str) -> str:
    """
    Strips markdown fences, extra whitespace, and non-SQL prefixes
    from the model output.
    """
    # Remove markdown code fences
    raw = re.sub(r"```sql", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"```",    "", raw)

    # Remove any leading label like "SQL query:" or "Answer:"
    raw = re.sub(r"^(sql\s*query\s*:|answer\s*:|result\s*:)", "", raw, flags=re.IGNORECASE)

    # Strip whitespace
    sql = raw.strip()

    # Ensure it ends with semicolon
    if sql and not sql.endswith(";"):
        sql += ";"

    return sql


# ── Safety guard ──────────────────────────────────────────────────────────────

FORBIDDEN_KEYWORDS = {"insert", "update", "delete", "drop", "truncate", "alter", "create", "grant", "revoke"}

def is_safe_query(sql: str) -> bool:
    """
    Checks that the generated SQL is a SELECT-only statement.
    Blocks any DML or DDL that the model might accidentally produce.
    """
    first_word = sql.strip().split()[0].lower() if sql.strip() else ""
    if first_word != "select":
        return False
    tokens = set(re.findall(r"\b\w+\b", sql.lower()))
    if tokens & FORBIDDEN_KEYWORDS:
        return False
    return True
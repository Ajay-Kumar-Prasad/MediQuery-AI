"""
web_app.py
----------
MediQuery AI — Flask Web Application
"""

from flask import Flask, request, jsonify, render_template
from nl_to_sql import translate_nl_to_sql, is_safe_query
from executor import get_connection, execute_query, results_to_dicts
import json

app = Flask(__name__)
conn = None

def get_conn():
    global conn
    try:
        if conn is None or conn.closed:
            conn = get_connection()
    except:
        conn = get_connection()
    return conn

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/query", methods=["POST"])
def query():
    data = request.get_json()
    nl_query = data.get("query", "").strip()
    if not nl_query:
        return jsonify({"error": "Empty query"}), 400

    try:
        c = get_conn()
        sql = translate_nl_to_sql(nl_query, c)
    except Exception as e:
        return jsonify({"error": f"Translation failed: {e}"}), 500

    if not is_safe_query(sql):
        return jsonify({"error": "Unsafe query rejected"}), 400

    result = execute_query(sql, get_conn())
    if not result["success"]:
        return jsonify({"error": result["error"]}), 500

    rows = results_to_dicts(result)
    return jsonify({
        "sql": sql,
        "columns": result["columns"],
        "rows": rows,
        "count": result["count"]
    })

@app.route("/demo")
def demo():
    queries = [
        "Show me diabetic patients over 60 who haven't visited in the last 6 months",
        "What are the top 5 most common conditions among patients aged 40 to 60?",
        "Show patients flagged as overdue for a checkup who also have a chronic condition",
        "How many patients have high risk flags?",
        "Show me all patients with cancer who are female"
    ]
    return jsonify({"queries": queries})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=False)
import json
import sqlite3

# The tests point this at a fresh copy of the lesson's shop database.
DB_PATH = "data/shop.db"
MAX_ROWS = 50


def sql_query(sql: str) -> str:
    """Run one SELECT against the shop database and return the result as JSON text."""
    statement = sql.strip().rstrip(";")
    if not statement.lower().startswith(("select", "with")):
        raise ValueError("only SELECT statements are allowed")
    # mode=ro is the real guard: SQLite itself refuses to write through this connection.
    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cursor = db.execute(statement)
        columns = [c[0] for c in cursor.description]
        rows = cursor.fetchmany(MAX_ROWS + 1)
    finally:
        db.close()
    truncated = len(rows) > MAX_ROWS
    return json.dumps({"columns": columns, "rows": rows[:MAX_ROWS], "truncated": truncated})

import json
import os
import sqlite3
import tempfile

import challenge
from challenge import sql_query

SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, city TEXT NOT NULL, joined TEXT NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
    product TEXT NOT NULL, amount_inr INTEGER NOT NULL, status TEXT NOT NULL, ordered_on TEXT NOT NULL
);
"""
CUSTOMERS = [
    (1, "Asha Menon", "asha@example.com", "Kochi", "2025-03-14"),
    (2, "Rohit Verma", "rohit@example.com", "Delhi", "2025-06-02"),
    (3, "Meera Iyer", "meera@example.com", "Chennai", "2025-09-21"),
    (4, "Kabir Shah", "kabir@example.com", "Mumbai", "2026-01-05"),
    (5, "Divya Rao", "divya@example.com", "Bengaluru", "2026-04-18"),
]
ORDERS = [
    (101, 1, "Steel water bottle", 799, "delivered", "2026-10-02"),
    (102, 1, "Trail backpack", 3499, "delivered", "2026-11-05"),
    (103, 2, "Desk lamp", 1299, "shipped", "2026-11-20"),
    (104, 3, "Trail backpack", 3499, "refunded", "2026-10-28"),
    (105, 3, "Yoga mat", 999, "delivered", "2026-11-11"),
    (106, 4, "Desk lamp", 1299, "cancelled", "2026-11-15"),
    (107, 5, "Noise-cancelling headphones", 8999, "delivered", "2026-11-18"),
    (108, 5, "Steel water bottle", 799, "shipped", "2026-11-24"),
]

_real_connect = sqlite3.connect
_tmp = tempfile.TemporaryDirectory()


def fresh_db():
    """Write the lesson's shop database to a temp file and point the challenge at it."""
    path = os.path.join(_tmp.name, "shop.db")
    if os.path.exists(path):
        os.remove(path)
    db = _real_connect(path)
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?)", CUSTOMERS)
    db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", ORDERS)
    db.commit()
    db.close()
    challenge.DB_PATH = path
    return path


def count_orders(path):
    db = _real_connect(path)
    try:
        return db.execute("SELECT count(*) FROM orders").fetchone()[0]
    finally:
        db.close()


def error_from(sql):
    """Run sql_query and return the exception it raises, or None."""
    try:
        sql_query(sql)
    except Exception as exc:
        return exc
    return None


def test_select_returns_json_text():
    """A SELECT returns a JSON string with columns, rows and truncated."""
    fresh_db()
    got = sql_query("SELECT id, status FROM orders WHERE id = 103")
    assert isinstance(got, str), f"a tool returns text for the model to read; got {type(got).__name__}"
    data = json.loads(got)
    want = {"columns": ["id", "status"], "rows": [[103, "shipped"]], "truncated": False}
    assert data == want, f"expected {want!r}, got {data!r}"


def test_join_from_the_lesson():
    """The lesson's JOIN for order 103 gives one row: 103, shipped, Delhi."""
    fresh_db()
    data = json.loads(sql_query(
        "SELECT o.id, o.status, c.city FROM orders o JOIN customers c ON c.id = o.customer_id WHERE o.id = 103"
    ))
    assert data["columns"] == ["id", "status", "city"], f"column names come from cursor.description; got {data['columns']!r}"
    assert data["rows"] == [[103, "shipped", "Delhi"]], f"got rows {data['rows']!r}"


def test_whitespace_semicolon_and_case_are_accepted():
    """Leading whitespace, a trailing semicolon and lower case do not stop a SELECT."""
    fresh_db()
    data = json.loads(sql_query("  \n select count(*) as n from orders;  "))
    assert data["rows"] == [[8]], f"expected [[8]] (eight orders), got {data['rows']!r}"
    assert data["columns"] == ["n"], f"expected the alias 'n' as the column name, got {data['columns']!r}"


def test_delete_is_refused_with_a_clear_message():
    """DELETE raises ValueError("only SELECT statements are allowed") and removes nothing."""
    path = fresh_db()
    exc = error_from("DELETE FROM orders")
    assert isinstance(exc, ValueError), f"expected ValueError, got {exc!r}"
    assert str(exc) == "only SELECT statements are allowed", f"wrong message: {str(exc)!r}"
    assert count_orders(path) == 8, "the orders table was changed"


def test_write_hidden_behind_with_is_stopped_by_the_database():
    """WITH ... DELETE passes the prefix check, but the read-only connection refuses it."""
    path = fresh_db()
    exc = error_from("WITH x AS (SELECT 1) DELETE FROM orders")
    assert exc is not None, (
        "the DELETE was accepted by the connection. Open the file read-only: "
        "sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)"
    )
    assert isinstance(exc, sqlite3.OperationalError), f"expected sqlite3.OperationalError from SQLite itself, got {exc!r}"
    assert "readonly" in str(exc), f"expected 'attempt to write a readonly database', got {str(exc)!r}"
    assert count_orders(path) == 8, "orders were deleted"


def test_two_statements_in_one_string_fail():
    """SELECT 1; DELETE ... is rejected because execute runs at most one statement."""
    path = fresh_db()
    exc = error_from("SELECT 1; DELETE FROM orders")
    assert isinstance(exc, (sqlite3.Error, sqlite3.Warning)), f"expected an sqlite3 error for two statements, got {exc!r}"
    assert count_orders(path) == 8, "the second statement ran. Use execute, not executescript."


def test_rows_are_capped_and_flagged():
    """A query with 60 rows returns the first 50 with truncated true; one with exactly 50 is not truncated."""
    fresh_db()
    sixty = "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 60) SELECT i FROM n"
    data = json.loads(sql_query(sixty))
    assert len(data["rows"]) == 50, f"expected MAX_ROWS = 50 rows, got {len(data['rows'])}"
    assert data["rows"][0] == [1] and data["rows"][-1] == [50], "expected the first 50 rows, in order"
    assert data["truncated"] is True, f"60 rows were available, so truncated must be true; got {data['truncated']!r}"
    data = json.loads(sql_query(sixty.replace("60", "50")))
    assert len(data["rows"]) == 50 and data["truncated"] is False, (
        f"exactly 50 rows fit: truncated must be false, got {len(data['rows'])} rows, truncated={data['truncated']!r}"
    )


def test_connection_is_closed_even_when_the_query_fails():
    """The connection is closed after a good query and after one that raises."""
    fresh_db()
    closed = []

    class Tracked(sqlite3.Connection):
        def close(self):
            closed.append(True)
            super().close()

    def tracking_connect(*args, **kwargs):
        kwargs["factory"] = Tracked
        return _real_connect(*args, **kwargs)

    sqlite3.connect = tracking_connect
    try:
        sql_query("SELECT 1")
        after_good = len(closed)
        exc = error_from("SELECT nope FROM orders")
        after_bad = len(closed)
    finally:
        sqlite3.connect = _real_connect
    assert after_good == 1, f"expected close() once after a successful query, saw {after_good}"
    assert isinstance(exc, sqlite3.OperationalError), f"an unknown column should raise OperationalError, got {exc!r}"
    assert after_bad == 2, "the connection was left open after a failing query. Close it in a finally block."

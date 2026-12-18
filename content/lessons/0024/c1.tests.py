import json
import os
import sqlite3
import tempfile

import challenge
from challenge import sql_query

SCHEMA = """
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, status TEXT NOT NULL,  -- 'open' | 'done'
    due TEXT, created_at TEXT NOT NULL
);
CREATE TABLE study_log (
    id INTEGER PRIMARY KEY, day TEXT NOT NULL, lesson INTEGER NOT NULL,
    minutes INTEGER NOT NULL, xp INTEGER NOT NULL
);
"""
TASKS = [
    (1, "Sit the AIF-C01 exam", "open", "2027-01-09", "2026-12-14"),
    (2, "Book the exam slot", "done", "2027-01-04", "2026-12-28"),
    (3, "Pay the electricity bill", "open", "2027-01-06", "2027-01-02"),
    (4, "Put the ragdocs numbers on the resume", "open", "2027-01-10", "2027-01-03"),
    (5, "Record the ragdocs demo video", "done", "2026-12-31", "2026-12-28"),
    (6, "Reply to the recruiter", "open", None, "2027-01-04"),
    (7, "Back up the laptop", "open", "2027-01-15", "2027-01-04"),
    (8, "Return the library book", "open", "2027-01-07", "2027-01-05"),
]
STUDY_LOG = [
    (1, "2026-12-28", 21, 150, 180),
    (2, "2026-12-30", 22, 135, 160),
    (3, "2027-01-04", 22, 60, 40),
    (4, "2027-01-05", 23, 95, 120),
    (5, "2027-01-05", 23, 70, 60),
    (6, "2027-01-06", 24, 45, 50),
]

_real_connect = sqlite3.connect
_tmp = tempfile.TemporaryDirectory()


def fresh_db():
    """Write the lesson's desk database to a temp file and point the challenge at it."""
    path = os.path.join(_tmp.name, "desk.db")
    if os.path.exists(path):
        os.remove(path)
    db = _real_connect(path)
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO tasks VALUES (?, ?, ?, ?, ?)", TASKS)
    db.executemany("INSERT INTO study_log VALUES (?, ?, ?, ?, ?)", STUDY_LOG)
    db.commit()
    db.close()
    challenge.DB_PATH = path
    return path


def count_tasks(path):
    db = _real_connect(path)
    try:
        return db.execute("SELECT count(*) FROM tasks").fetchone()[0]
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
    got = sql_query("SELECT id, status FROM tasks WHERE id = 3")
    assert isinstance(got, str), f"a tool returns text for the model to read; got {type(got).__name__}"
    data = json.loads(got)
    want = {"columns": ["id", "status"], "rows": [[3, "open"]], "truncated": False}
    assert data == want, f"expected {want!r}, got {data!r}"


def test_column_names_come_from_the_cursor():
    """Summing Tuesday's study log gives one row, 165 minutes, under the alias used in the SQL."""
    fresh_db()
    data = json.loads(sql_query(
        "SELECT day, sum(minutes) AS minutes FROM study_log WHERE day = '2027-01-05' GROUP BY day"
    ))
    assert data["columns"] == ["day", "minutes"], f"column names come from cursor.description; got {data['columns']!r}"
    assert data["rows"] == [["2027-01-05", 165]], f"got rows {data['rows']!r}"


def test_whitespace_semicolon_and_case_are_accepted():
    """Leading whitespace, a trailing semicolon and lower case do not stop a SELECT."""
    fresh_db()
    data = json.loads(sql_query("  \n select count(*) as n from tasks;  "))
    assert data["rows"] == [[8]], f"expected [[8]] (eight tasks), got {data['rows']!r}"
    assert data["columns"] == ["n"], f"expected the alias 'n' as the column name, got {data['columns']!r}"


def test_delete_is_refused_with_a_clear_message():
    """DELETE raises ValueError("only SELECT statements are allowed") and removes nothing."""
    path = fresh_db()
    exc = error_from("DELETE FROM tasks")
    assert isinstance(exc, ValueError), f"expected ValueError, got {exc!r}"
    assert str(exc) == "only SELECT statements are allowed", f"wrong message: {str(exc)!r}"
    assert count_tasks(path) == 8, "the tasks table was changed"


def test_write_hidden_behind_with_is_stopped_by_the_database():
    """WITH ... DELETE passes the prefix check, but the read-only connection refuses it."""
    path = fresh_db()
    exc = error_from("WITH x AS (SELECT 1) DELETE FROM tasks")
    assert exc is not None, (
        "the DELETE was accepted by the connection. Open the file read-only: "
        "sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)"
    )
    assert isinstance(exc, sqlite3.OperationalError), f"expected sqlite3.OperationalError from SQLite itself, got {exc!r}"
    assert "readonly" in str(exc), f"expected 'attempt to write a readonly database', got {str(exc)!r}"
    assert count_tasks(path) == 8, "tasks were deleted"


def test_two_statements_in_one_string_fail():
    """SELECT 1; DELETE ... is rejected because execute runs at most one statement."""
    path = fresh_db()
    exc = error_from("SELECT 1; DELETE FROM tasks")
    assert isinstance(exc, (sqlite3.Error, sqlite3.Warning)), f"expected an sqlite3 error for two statements, got {exc!r}"
    assert count_tasks(path) == 8, "the second statement ran. Use execute, not executescript."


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
        exc = error_from("SELECT nope FROM tasks")
        after_bad = len(closed)
    finally:
        sqlite3.connect = _real_connect
    assert after_good == 1, f"expected close() once after a successful query, saw {after_good}"
    assert isinstance(exc, sqlite3.OperationalError), f"an unknown column should raise OperationalError, got {exc!r}"
    assert after_bad == 2, "the connection was left open after a failing query. Close it in a finally block."

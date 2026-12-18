# Lesson 24, challenge 1: a read-only SQL tool.
# Replace the NotImplementedError with your code. Keep the signature.
import json
import sqlite3

# The tests point this at a fresh copy of the lesson's desk database.
DB_PATH = "data/desk.db"
MAX_ROWS = 50


def sql_query(sql: str) -> str:
    """Run one SELECT against the desk database and return the result as JSON text."""
    raise NotImplementedError("prefix check, read-only connection, fetch at most MAX_ROWS + 1, always close")

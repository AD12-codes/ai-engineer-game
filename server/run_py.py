"""Test harness for Python challenges.

usage: python3 run_py.py <learner_file.py> <tests_file.py>

Loads the learner's file as the module `challenge`, then runs every function
in the tests file whose name starts with `test_`, in the order they are
written. A test's docstring is the sentence shown to the learner.
Prints one JSON document after a marker line; everything before the marker
is the learner's own output.
"""
import importlib.util
import io
import json
import os
import sys
import traceback
from contextlib import redirect_stdout

MARK = "@@AEG-RESULT@@"


def trim_tb(exc, keep):
    """Traceback text with the harness frames removed."""
    frames = traceback.extract_tb(exc.__traceback__)
    frames = [f for f in frames if any(k in f.filename for k in keep)]
    for f in frames:
        f.filename = os.path.basename(f.filename)
    head = "".join(traceback.format_list(frames))
    tail = "".join(traceback.format_exception_only(type(exc), exc))
    return (head + tail).strip()


def main():
    user_path, tests_path = sys.argv[1], sys.argv[2]
    out = {"load_error": None, "tests": []}
    buf = io.StringIO()
    keep = ("challenge.py", "tests.py", user_path, tests_path)

    try:
        spec = importlib.util.spec_from_file_location("challenge", user_path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["challenge"] = mod
        with redirect_stdout(buf):
            spec.loader.exec_module(mod)
    except BaseException as e:  # includes SyntaxError and SystemExit
        out["load_error"] = trim_tb(e, keep) or repr(e)
        finish(out, buf)
        return

    try:
        tspec = importlib.util.spec_from_file_location("aeg_tests", tests_path)
        tmod = importlib.util.module_from_spec(tspec)
        with redirect_stdout(buf):
            tspec.loader.exec_module(tmod)
    except BaseException as e:
        # Usually `from challenge import name` failing: a missing function.
        out["load_error"] = "The tests could not start:\n" + (trim_tb(e, keep) or repr(e))
        finish(out, buf)
        return

    tests = [(n, f) for n, f in vars(tmod).items() if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        doc = (fn.__doc__ or name.replace("_", " ")).strip()
        entry = {"name": name, "doc": doc, "ok": True, "message": ""}
        try:
            with redirect_stdout(buf):
                fn()
        except AssertionError as e:
            entry["ok"] = False
            entry["message"] = str(e) or trim_tb(e, keep)
        except BaseException as e:
            entry["ok"] = False
            entry["message"] = trim_tb(e, keep) or repr(e)
        out["tests"].append(entry)
    finish(out, buf)


def finish(out, buf):
    sys.stdout.write(buf.getvalue()[-20000:])
    sys.stdout.write("\n" + MARK + "\n" + json.dumps(out) + "\n")


if __name__ == "__main__":
    main()

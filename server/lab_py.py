"""Live lab runner: keeps the learner's file loaded and feeds it frames.

usage: python3 lab_py.py <learner_file.py> <entry_function>

Reads one JSON document per line on stdin:
    {"op": "frame", "frame": {...}}   call entry(frame)
    {"op": "reset"}                   call lab_reset() if the file defines it
Writes one line per request on stdout: a marker, then JSON
    {"ok": true, "out": <value>}  or  {"ok": false, "error": "<traceback>"}
The learner's own prints go to stderr so they cannot break the protocol.
"""
import importlib.util
import json
import os
import sys
import traceback

MARK = "@@AEG-LAB@@"
real_out = sys.stdout
sys.stdout = sys.stderr


def reply(doc):
    real_out.write(MARK + json.dumps(doc) + "\n")
    real_out.flush()


def trim_tb(exc, user_path):
    frames = [f for f in traceback.extract_tb(exc.__traceback__) if f.filename == user_path]
    for f in frames:
        f.filename = os.path.basename(f.filename)
    head = "".join(traceback.format_list(frames))
    tail = "".join(traceback.format_exception_only(type(exc), exc))
    return (head + tail).strip()


def plain(value, depth=0):
    """Only values the rules can compare: str, bool, number, None, or a flat dict of those."""
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, dict) and depth == 0:
        return {str(k): plain(v, 1) for k, v in value.items()}
    raise TypeError(
        f"the lab function returned {type(value).__name__}; return a string, a bool, a number, None, or a dict of those"
    )


def main():
    user_path, entry = sys.argv[1], sys.argv[2]
    try:
        spec = importlib.util.spec_from_file_location("challenge", user_path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["challenge"] = mod
        spec.loader.exec_module(mod)
        fn = getattr(mod, entry)
    except BaseException as e:
        reply({"ok": False, "fatal": True, "error": trim_tb(e, user_path) or repr(e)})
        return
    reply({"ok": True, "out": "ready"})

    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            req = json.loads(line)
            if req.get("op") == "reset":
                reset = getattr(mod, "lab_reset", None)
                if callable(reset):
                    reset()
                reply({"ok": True, "out": None})
            else:
                reply({"ok": True, "out": plain(fn(req["frame"]))})
        except BaseException as e:
            reply({"ok": False, "error": trim_tb(e, user_path) or repr(e)})


if __name__ == "__main__":
    main()

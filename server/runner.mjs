// Runs a learner's code against a challenge's tests. Used by the game server
// and by tools/verify-content.mjs, so both grade in exactly the same way.
import { spawn, spawnSync } from "node:child_process";
import { mkdtemp, writeFile, rm, readFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MARK = "@@AEG-RESULT@@";
const OUT_CAP = 60_000;

const home = os.homedir();
const candidates = {
  python: [process.env.AEG_PYTHON, "python3", "python"],
  rustc: [process.env.AEG_RUSTC, "rustc", path.join(home, ".cargo/bin/rustc")],
  cargo: [process.env.AEG_CARGO, "cargo", path.join(home, ".cargo/bin/cargo")],
  uv: ["uv", path.join(home, ".local/bin/uv"), path.join(home, ".cargo/bin/uv")],
  git: ["git"],
  docker: ["docker"],
  aws: ["aws"],
  node: ["node"],
};

const found = new Map();
/** Path (or bare name) of a tool plus its version line, or null if missing. */
export function tool(name, { fresh = false } = {}) {
  if (!fresh && found.has(name)) return found.get(name);
  let hit = null;
  for (const bin of (candidates[name] || [name]).filter(Boolean)) {
    const r = spawnSync(bin, ["--version"], { encoding: "utf8", timeout: 8000 });
    if (!r.error && r.status === 0) {
      hit = { bin, version: (r.stdout || r.stderr).trim().split("\n")[0] };
      break;
    }
  }
  found.set(name, hit);
  return hit;
}

function run(bin, args, { cwd, timeout, input }) {
  return new Promise((resolve) => {
    const child = spawn(bin, args, { cwd, stdio: ["pipe", "pipe", "pipe"] });
    let stdout = "", stderr = "", timedOut = false;
    const cap = (s, chunk) => (s.length < OUT_CAP ? s + chunk : s);
    child.stdout.on("data", (d) => (stdout = cap(stdout, d)));
    child.stderr.on("data", (d) => (stderr = cap(stderr, d)));
    const timer = setTimeout(() => { timedOut = true; child.kill("SIGKILL"); }, timeout);
    child.on("error", (e) => { clearTimeout(timer); resolve({ code: -1, stdout, stderr: String(e), timedOut }); });
    child.on("close", (code) => { clearTimeout(timer); resolve({ code, stdout, stderr, timedOut }); });
    child.stdin.end(input || "");
  });
}

const result = (over) => ({
  ok: false, // every test passed
  stage: "tests", // "toolchain" | "compile" | "load" | "timeout" | "tests"
  tests: [], // { name, doc, ok, message }
  output: "", // the learner's own prints
  error: "", // compiler or loader message
  ...over,
});

async function runPython(code, tests) {
  const py = tool("python");
  if (!py) return result({ stage: "toolchain", error: "python3 was not found on your PATH. Lesson 1 sets it up." });
  const dir = await mkdtemp(path.join(os.tmpdir(), "aeg-py-"));
  try {
    await writeFile(path.join(dir, "challenge.py"), code);
    await writeFile(path.join(dir, "tests.py"), tests);
    const r = await run(py.bin, ["-B", path.join(HERE, "run_py.py"), "challenge.py", "tests.py"], { cwd: dir, timeout: 15_000 });
    if (r.timedOut) return result({ stage: "timeout", error: "Your code ran for more than 15 seconds and was stopped. Look for a loop that never ends.", output: r.stdout });
    const at = r.stdout.lastIndexOf(MARK);
    if (at < 0) return result({ stage: "load", error: (r.stderr || r.stdout || "The run produced no result.").trim() });
    const data = JSON.parse(r.stdout.slice(at + MARK.length));
    const output = r.stdout.slice(0, at).trim();
    if (data.load_error) return result({ stage: "load", error: data.load_error, output });
    return result({ ok: data.tests.length > 0 && data.tests.every((t) => t.ok), tests: data.tests, output });
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
}

/** `/// sentence` doc comments directly above `fn name` in a Rust tests file. */
function rustDocs(tests) {
  const docs = {};
  const re = /((?:[ \t]*\/\/\/[^\n]*\n)+)(?:[ \t]*#\[[^\n]*\n)*[ \t]*fn\s+(\w+)/g;
  for (const m of tests.matchAll(re)) {
    docs[m[2]] = m[1].split("\n").map((l) => l.replace(/^\s*\/\/\/\s?/, "")).join(" ").trim();
  }
  return docs;
}

async function runRust(code, tests) {
  const rustc = tool("rustc");
  if (!rustc) {
    return result({ stage: "toolchain", error: "rustc was not found. Install Rust with rustup (lesson 1 walks you through it), open a new terminal, then restart the game." });
  }
  const dir = await mkdtemp(path.join(os.tmpdir(), "aeg-rs-"));
  try {
    // Learner code first, so compiler line numbers match their file.
    await writeFile(path.join(dir, "challenge.rs"), code.replace(/\s*$/, "\n") + "\n" + tests);
    const c = await run(rustc.bin, ["--edition", "2021", "--test", "-A", "dead_code", "-A", "unused", "--color", "never", "-o", "challenge_tests", "challenge.rs"], { cwd: dir, timeout: 120_000 });
    if (c.timedOut) return result({ stage: "timeout", error: "The compiler took more than two minutes and was stopped." });
    if (c.code !== 0) return result({ stage: "compile", error: c.stderr.trim() });
    const r = await run(path.join(dir, "challenge_tests"), ["--test-threads=1", "--color", "never"], { cwd: dir, timeout: 20_000 });
    if (r.timedOut) return result({ stage: "timeout", error: "Your code ran for more than 20 seconds and was stopped. Look for a loop that never ends." });
    const docs = rustDocs(tests);
    const list = [];
    for (const m of r.stdout.matchAll(/^test (\S+) \.\.\. (ok|FAILED|ignored)/gm)) {
      const name = m[1].split("::").pop();
      list.push({ name, full: m[1], doc: docs[name] || name.replace(/_/g, " "), ok: m[2] !== "FAILED", message: "" });
    }
    for (const t of list.filter((t) => !t.ok)) {
      const esc = t.full.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const m = r.stdout.match(new RegExp(`---- ${esc} stdout ----\\n([\\s\\S]*?)(?=\\n---- |\\n\\nfailures:|$)`));
      t.message = (m ? m[1] : "").replace(/note: run with `RUST_BACKTRACE.*\n?/g, "").trim();
    }
    list.forEach((t) => delete t.full);
    if (!list.length) return result({ stage: "load", error: (r.stderr || r.stdout).trim() || "No tests ran." });
    return result({ ok: list.every((t) => t.ok), tests: list });
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
}

/** The toolbox check of lesson 1: which tools are installed. */
function runEnv(requires) {
  const tests = requires.map((req) => {
    const t = tool(req.tool, { fresh: true });
    return {
      name: req.tool,
      doc: req.doc || `${req.tool} is installed`,
      ok: Boolean(t) || Boolean(req.optional),
      message: t ? t.version : (req.optional ? "Not found yet. You will need it later: " : "Not found on your PATH. ") + (req.fix || ""),
    };
  });
  return result({ ok: tests.every((t) => t.ok), tests });
}

/** Grade `code` for one challenge. `challenge` comes from content.mjs. */
export async function grade(challenge, code) {
  if (challenge.kind === "python") return runPython(code, challenge.tests);
  if (challenge.kind === "rust") return runRust(code, challenge.tests);
  if (challenge.kind === "env") return runEnv(challenge.requires);
  return result({ stage: "load", error: `Unknown challenge kind: ${challenge.kind}` });
}

export { existsSync, readFile };

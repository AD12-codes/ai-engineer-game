// Live labs: the learner's passing challenge file, run on frames from their own
// camera or microphone. The browser captures (public/lab.js), this module runs
// the code and judges each step. See "Live labs" in content/AUTHORING.md.
import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { tool } from "./runner.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MARK = "@@AEG-LAB@@";
export const INSTRUMENTS = ["mic", "hand", "face", "pose"];
const RULES = ["never", "eventually", "within", "mostly", "count"];

/** Problems with a lab's definition, as sentences. Empty when it is fine. */
export function checkLab(lab) {
  const p = [];
  if (!lab || typeof lab !== "object") return ["lab must be an object"];
  if (!INSTRUMENTS.includes(lab.instrument)) p.push(`lab.instrument must be one of ${INSTRUMENTS.join(", ")}`);
  if (!/^[A-Za-z_]\w*$/.test(lab.entry || "")) p.push("lab.entry must name a function");
  if (!lab.title) p.push("lab.title missing");
  if (!lab.intro || lab.intro.length < 30) p.push("lab.intro missing or too short");
  if (!Array.isArray(lab.steps) || lab.steps.length < 2 || lab.steps.length > 5) return [...p, "lab.steps needs 2 to 5 steps"];
  lab.steps.forEach((s, i) => {
    const at = `lab.steps[${i}]`;
    if (!s.prompt || s.prompt.length < 10) p.push(`${at}.prompt missing or too short`);
    if (!(s.seconds >= 3 && s.seconds <= 10)) p.push(`${at}.seconds must be 3 to 10`);
    const kinds = RULES.filter((k) => s.rule && k in s.rule);
    if (kinds.length !== 1) { p.push(`${at}.rule needs exactly one of ${RULES.join(", ")}`); return; }
    const r = s.rule, k = kinds[0];
    if (k === "within" && !(r.seconds > 0 && r.seconds <= s.seconds)) p.push(`${at}.rule.seconds must be above 0 and at most the step's seconds`);
    if (k === "mostly" && !(r.min > 0 && r.min <= 1)) p.push(`${at}.rule.min must be a share between 0 and 1`);
    if (k === "count" && !(Number.isInteger(r.min) && Number.isInteger(r.max) && r.min >= 0 && r.max >= r.min)) p.push(`${at}.rule needs whole numbers min and max`);
  });
  return p;
}

/** An empty frame and a made-up busy frame for an instrument, for checking that code does not crash. */
export function sampleFrames(instrument) {
  const pts = (n, dims) => Array.from({ length: n }, (_, i) => Array.from({ length: dims }, (_, d) => Number((0.3 + ((i * 7 + d * 3) % 40) / 100).toFixed(3))));
  if (instrument === "mic") return [{ t: 0, samples: new Array(320).fill(0) }, { t: 0.02, samples: Array.from({ length: 320 }, (_, i) => Math.round(8000 * Math.sin(i / 3))) }];
  if (instrument === "hand") return [{ t: 0, hands: [] }, { t: 0.1, hands: [{ handedness: "Right", landmarks: pts(21, 3) }] }];
  if (instrument === "face") return [{ t: 0, faces: [] }, { t: 0.1, faces: [{ landmarks: pts(478, 3), blendshapes: { eyeBlinkLeft: 0.1, eyeBlinkRight: 0.1, jawOpen: 0.05 } }] }];
  return [{ t: 0, poses: [] }, { t: 0.1, poses: [{ landmarks: pts(33, 4) }] }];
}

const same = (a, b) => a === b || (typeof a === "number" && typeof b === "number" && Math.abs(a - b) < 1e-9);
const show = (v) => JSON.stringify(v);

/**
 * Judge one step. outputs: [{ t, out }] in order, t in seconds.
 * Returns { ok, detail } where detail is a sentence for the learner.
 */
export function judge(rule, outputs) {
  const vals = outputs.map((o) => (rule.field && o.out && typeof o.out === "object" ? o.out[rule.field] : o.out));
  const n = vals.length;
  if (n < 5) return { ok: false, detail: `Only ${n} frame${n === 1 ? "" : "s"} arrived during this step, so there is nothing to judge. Check that the camera or microphone is working.` };
  const t0 = outputs[0].t;
  if ("never" in rule) {
    const hits = vals.filter((v) => same(v, rule.never)).length;
    return { ok: hits === 0, detail: hits === 0 ? `Your code never said ${show(rule.never)} in ${n} frames.` : `Your code said ${show(rule.never)} on ${hits} of ${n} frames. It should not have.` };
  }
  if ("eventually" in rule) {
    const at = vals.findIndex((v) => same(v, rule.eventually));
    return { ok: at >= 0, detail: at >= 0 ? `Your code said ${show(rule.eventually)} after ${(outputs[at].t - t0).toFixed(1)} s.` : `Your code never said ${show(rule.eventually)} in ${n} frames.` };
  }
  if ("within" in rule) {
    const at = vals.findIndex((v) => same(v, rule.within));
    if (at < 0) return { ok: false, detail: `Your code never said ${show(rule.within)} in ${n} frames.` };
    const took = outputs[at].t - t0;
    return { ok: took <= rule.seconds, detail: `Your code said ${show(rule.within)} after ${took.toFixed(1)} s (limit ${rule.seconds} s).` };
  }
  if ("mostly" in rule) {
    const share = vals.filter((v) => same(v, rule.mostly)).length / n;
    return { ok: share >= rule.min, detail: `Your code said ${show(rule.mostly)} on ${Math.round(share * 100)}% of ${n} frames (needs ${Math.round(rule.min * 100)}%).` };
  }
  if ("count" in rule) {
    let c = 0;
    vals.forEach((v, i) => { if (same(v, rule.count) && (i === 0 || !same(vals[i - 1], rule.count))) c++; });
    return { ok: c >= rule.min && c <= rule.max, detail: `Your code changed to ${show(rule.count)} ${c} time${c === 1 ? "" : "s"} (needs ${rule.min === rule.max ? rule.min : `${rule.min} to ${rule.max}`}).` };
  }
  return { ok: false, detail: "This step has no rule." };
}

/** One running copy of the learner's file. */
export class LabSession {
  constructor(file, entry) {
    const py = tool("python");
    if (!py) throw new Error("python3 was not found on your PATH.");
    this.child = spawn(py.bin, ["-B", path.join(HERE, "lab_py.py"), file, entry], { stdio: ["pipe", "pipe", "pipe"] });
    this.waiting = [];
    this.buf = "";
    this.prints = "";
    this.dead = null;
    this.child.stdout.on("data", (d) => {
      this.buf += d;
      let at;
      while ((at = this.buf.indexOf("\n")) >= 0) {
        const line = this.buf.slice(0, at); this.buf = this.buf.slice(at + 1);
        if (!line.startsWith(MARK)) continue;
        const w = this.waiting.shift();
        if (w) { clearTimeout(w.timer); w.resolve(JSON.parse(line.slice(MARK.length))); }
      }
    });
    this.child.stderr.on("data", (d) => { if (this.prints.length < 20_000) this.prints += d; });
    const end = (why) => { this.dead ||= why; for (const w of this.waiting.splice(0)) { clearTimeout(w.timer); w.resolve({ ok: false, fatal: true, error: this.dead }); } };
    this.child.on("error", (e) => end(String(e)));
    this.child.on("close", () => end("Your code stopped running."));
    this.child.stdin.on("error", () => {});
    this.ready = this.#next();
  }

  #next() {
    return new Promise((resolve) => {
      if (this.dead) return resolve({ ok: false, fatal: true, error: this.dead });
      const w = { resolve };
      w.timer = setTimeout(() => { this.dead = "Your code took more than 5 seconds on one frame and was stopped. Look for a loop that never ends."; this.child.kill("SIGKILL"); }, 5000);
      this.waiting.push(w);
    });
  }

  #send(doc) {
    const reply = this.#next();
    if (!this.dead) this.child.stdin.write(JSON.stringify(doc) + "\n");
    return reply;
  }

  reset() { return this.#send({ op: "reset" }); }
  frame(frame) { return this.#send({ op: "frame", frame }); }

  /** What the learner's code printed since the last call. */
  takePrints() { const p = this.prints; this.prints = ""; return p.trim(); }

  stop() { if (!this.dead) { this.dead = "stopped"; this.child.kill("SIGKILL"); } }
}

/** Used by verify-content: the entry function must survive an empty and a busy frame. */
export async function smokeTest(file, lab) {
  const s = new LabSession(file, lab.entry);
  try {
    const ready = await s.ready;
    if (!ready.ok) return `could not load: ${ready.error}`;
    await s.reset();
    for (const f of [...sampleFrames(lab.instrument), ...sampleFrames(lab.instrument)]) {
      const r = await s.frame(f);
      if (!r.ok) return `entry raised on a ${Object.values(f).some((v) => Array.isArray(v) && !v.length) ? "empty" : "sample"} frame: ${r.error}`;
    }
    return "";
  } finally { s.stop(); }
}

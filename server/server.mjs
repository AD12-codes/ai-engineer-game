#!/usr/bin/env node
// The game server. No dependencies: `node server/server.mjs`, then open the
// printed address. It only listens on this computer, unless it is deployed
// with a password: see "Put it on a server" in the README.
import http from "node:http";
import { randomBytes } from "node:crypto";
import { readFile, writeFile, mkdir, stat } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";
import { loadAll, ROOT, COURSE_DIR, EXT } from "./content.mjs";
import { grade, tool } from "./runner.mjs";
import * as game from "./game.mjs";
import { LabSession, judge } from "./lab.mjs";
import * as auth from "./auth.mjs";

const PORT = Number(process.env.PORT || 4173);
const HOST = process.env.AEG_HOST || "127.0.0.1";
// The name the game is reached by when it is deployed, such as game.example.com.
const PUBLIC_HOST = (process.env.AEG_PUBLIC_HOST || "").trim().toLowerCase();
const LOCAL = ["127.0.0.1", "localhost", "::1"].includes(HOST);
const TOKEN = randomBytes(16).toString("hex");
const PUBLIC = path.join(ROOT, "public");
const WORK = process.env.AEG_WORK_DIR || path.join(ROOT, "workspace");

let content = loadAll();
let state = game.load();
let lab = null; // the one live lab in progress: { id, lesson, ch, session, steps: [[{ t, out }]], cur }

const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".woff2": "font/woff2", ".md": "text/plain; charset=utf-8", ".sh": "text/plain; charset=utf-8", ".txt": "text/plain; charset=utf-8" };

class HttpError extends Error { constructor(code, msg) { super(msg); this.code = code; } }
const bad = (msg, code = 400) => { throw new HttpError(code, msg); };

function send(res, code, body, type = "application/json") {
  const data = typeof body === "string" || Buffer.isBuffer(body) ? body : JSON.stringify(body);
  res.writeHead(code, { "content-type": type, "cache-control": "no-store", "x-content-type-options": "nosniff" });
  res.end(data);
}

async function serveFile(res, base, rel) {
  const file = path.resolve(base, "." + path.posix.normalize("/" + rel));
  if (file !== base && !file.startsWith(base + path.sep)) return send(res, 403, "Forbidden", "text/plain");
  try {
    const s = await stat(file);
    const target = s.isDirectory() ? path.join(file, "index.html") : file;
    send(res, 200, await readFile(target), TYPES[path.extname(target).toLowerCase()] || "application/octet-stream");
  } catch { send(res, 404, "Not found", "text/plain"); }
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0; const chunks = [];
    req.on("data", (c) => { size += c.length; if (size > 8_000_000) { reject(new HttpError(413, "Too large")); req.destroy(); } else chunks.push(c); });
    req.on("end", () => { try { resolve(chunks.length ? JSON.parse(Buffer.concat(chunks).toString("utf8")) : {}); } catch { reject(new HttpError(400, "Body is not JSON")); } });
    req.on("error", reject);
  });
}

// ---------- helpers

const lessonOf = (id) => content.lessons[id] || bad("No such lesson", 404);
const challengeOf = (lesson, ch) => lesson.challenges.find((c) => c.id === ch) || bad("No such challenge", 404);
const workFile = (lesson, ch) => path.join(WORK, lesson.id, `${ch.id}.${EXT[ch.kind]}`);

async function readCode(lesson, ch) {
  if (!EXT[ch.kind]) return "";
  const f = workFile(lesson, ch);
  if (existsSync(f)) return readFile(f, "utf8");
  await mkdir(path.dirname(f), { recursive: true });
  await writeFile(f, ch.starter);
  return ch.starter;
}
async function writeCode(lesson, ch, code) {
  if (!EXT[ch.kind]) return;
  const f = workFile(lesson, ch);
  await mkdir(path.dirname(f), { recursive: true });
  await writeFile(f, code);
}

function commit() {
  const v = game.view(state, content); // also stamps newly earned badges
  game.save(state);
  return v;
}

function requireUnlocked(lesson) {
  const v = game.view(state, content);
  const s = v.weeks.flatMap((w) => w.lessons).find((l) => l.id === lesson.id);
  if (!s.unlocked) bad("This lesson is still locked. Clear the one before it first.", 403);
}

async function lessonPayload(lesson) {
  const r = game.rec(state, lesson.id);
  const challenges = [];
  for (const ch of lesson.challenges) {
    const c = game.chRec(state, lesson.id, ch.id);
    const open = c.passed || c.revealed;
    const shown = Math.min(ch.hints.length, c.hints + (c.hintsAfter || 0));
    challenges.push({
      id: ch.id, kind: ch.kind, title: ch.title, brief: ch.brief, tests: ch.tests, requires: ch.requires || null, lab: ch.lab || null,
      file: EXT[ch.kind] ? path.relative(ROOT, workFile(lesson, ch)) : null,
      code: await readCode(lesson, ch),
      hintCount: ch.hints.length, hints: ch.hints.slice(0, shown),
      record: c,
      solution: open ? ch.solution : null, explain: open ? ch.explain : null,
    });
  }
  const prevNext = (d) => content.order[content.order.indexOf(lesson.id) + d] || null;
  return {
    id: lesson.id, n: lesson.n, week: lesson.week, title: lesson.title, kicker: lesson.kicker, summary: lesson.summary, concepts: lesson.concepts,
    ready: lesson.ready, url: lesson.file ? `/course/lessons/${lesson.file}` : null,
    studied: r.studied, challenges, exam: lesson.exam, examRecord: r.exam, prev: prevNext(-1), next: prevNext(1),
  };
}

function shuffle(list, rnd = Math.random) {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
}

function bossQuestions(weekN) {
  const week = content.programme.weeks.find((w) => w.n === weekN) || bad("No such week", 404);
  const pool = (ids) => ids.flatMap((id) => content.lessons[id].exam.map((q, idx) => ({ key: `${id}:${idx}`, lesson: id, lessonN: content.lessons[id].n, ...q })));
  const mine = shuffle(pool(week.lessons));
  const earlier = shuffle(pool(content.programme.weeks.filter((w) => w.n < weekN).flatMap((w) => w.lessons)));
  const fromEarlier = Math.min(earlier.length, 3);
  const picked = [...mine.slice(0, game.RULES.bossSize - fromEarlier), ...earlier.slice(0, fromEarlier)];
  // top up from earlier weeks when this week is short on questions
  for (const q of earlier.slice(fromEarlier)) { if (picked.length >= game.RULES.bossSize) break; picked.push(q); }
  return shuffle(picked);
}

function certPick(domain, n) {
  const pool = domain ? content.cert.domains.find((d) => d.domain === domain)?.questions || [] : Object.values(content.cert.byId);
  const rank = (q) => { const a = state.cert.answered[q.id]; return !a ? 0 : !a.right ? 1 : 2; }; // unseen, then wrong, then known
  return shuffle(pool).sort((a, b) => rank(a) - rank(b)).slice(0, n);
}

function mockPick() {
  const total = game.RULES.mockSize;
  const picked = [];
  for (const d of content.cert.domains) picked.push(...shuffle(d.questions).slice(0, Math.round((total * d.weight) / 100)));
  const have = new Set(picked.map((q) => q.id));
  for (const q of shuffle(Object.values(content.cert.byId))) { if (picked.length >= total) break; if (!have.has(q.id)) picked.push(q); }
  return shuffle(picked.slice(0, total));
}

const gradeCert = (answers) => (answers || []).filter((a) => content.cert.byId[a.id]).map((a) => {
  const q = content.cert.byId[a.id];
  return { id: q.id, domain: q.domain, choice: a.choice, answer: q.answer, ok: a.choice === q.answer };
});

// ---------- API

async function api(req, res, url) {
  const p = url.pathname.replace(/^\/api/, "");
  const seg = p.split("/").filter(Boolean);
  const GET = req.method === "GET";
  const body = GET ? {} : await readBody(req);

  if (GET && p === "/state") {
    const tools = Object.fromEntries(["python", "rustc", "cargo", "uv", "git", "docker"].map((t) => [t, tool(t)?.version || null]));
    return send(res, 200, { ...commit(), tools });
  }

  if (seg[0] === "lesson" && seg[1]) {
    const lesson = lessonOf(seg[1]);
    if (GET && seg.length === 2) { requireUnlocked(lesson); return send(res, 200, await lessonPayload(lesson)); }
    if (!GET && seg[2] === "studied") { requireUnlocked(lesson); const gained = game.markStudied(state, lesson); return send(res, 200, { gained, state: commit() }); }
  }

  if (!GET && p === "/code/save") {
    const lesson = lessonOf(body.lesson); const ch = challengeOf(lesson, body.ch);
    await writeCode(lesson, ch, String(body.code ?? ""));
    return send(res, 200, { ok: true });
  }
  if (!GET && p === "/code/load") {
    const lesson = lessonOf(body.lesson); const ch = challengeOf(lesson, body.ch);
    return send(res, 200, { code: await readCode(lesson, ch) });
  }
  if (!GET && p === "/code/reset") {
    const lesson = lessonOf(body.lesson); const ch = challengeOf(lesson, body.ch);
    await writeCode(lesson, ch, ch.starter);
    return send(res, 200, { code: ch.starter });
  }

  if (!GET && p === "/run") {
    const lesson = lessonOf(body.lesson); const ch = challengeOf(lesson, body.ch);
    requireUnlocked(lesson);
    let code = "";
    if (EXT[ch.kind]) {
      code = typeof body.code === "string" ? body.code : await readCode(lesson, ch);
      await writeCode(lesson, ch, code);
    }
    const result = await grade(ch, code);
    // A missing toolchain is not the learner's failed attempt.
    const gained = result.stage === "toolchain" ? 0 : game.recordRun(state, lesson, ch, result.ok);
    const c = game.chRec(state, lesson.id, ch.id);
    return send(res, 200, { result, gained, record: c, solution: c.passed ? ch.solution : null, explain: c.passed ? ch.explain : null, state: commit() });
  }

  if (!GET && seg[0] === "lab") {
    const stopLab = () => { lab?.session.stop(); lab = null; };
    if (seg[1] === "start") {
      const lesson = lessonOf(body.lesson); const ch = challengeOf(lesson, body.ch);
      requireUnlocked(lesson);
      if (!ch.lab) bad("This challenge has no live lab.", 404);
      if (!game.chRec(state, lesson.id, ch.id).passed) bad("Pass the tests first. The lab runs the same file.", 403);
      stopLab();
      await readCode(lesson, ch);
      const session = new LabSession(workFile(lesson, ch), ch.lab.entry);
      const ready = await session.ready;
      if (!ready.ok) { session.stop(); return send(res, 200, { error: ready.error }); }
      lab = { id: randomBytes(8).toString("hex"), lesson, ch, session, steps: ch.lab.steps.map(() => []), cur: -1 };
      return send(res, 200, { id: lab.id });
    }
    if (!lab || body.id !== lab.id) bad("This lab is no longer running. Start it again.", 409);
    if (seg[1] === "step") {
      const n = Number(body.step);
      if (!Number.isInteger(n) || n < 0 || n >= lab.steps.length) bad("No such step");
      lab.cur = n; lab.steps[n] = [];
      const r = await lab.session.reset();
      if (!r.ok) { stopLab(); return send(res, 200, { error: r.error }); }
      return send(res, 200, { ok: true });
    }
    if (seg[1] === "frames") {
      const frames = Array.isArray(body.frames) ? body.frames.slice(0, 200) : bad("No frames");
      const outputs = [];
      for (const f of frames) {
        const r = await lab.session.frame(f);
        if (!r.ok) { const prints = lab.session.takePrints(); stopLab(); return send(res, 200, { error: r.error, prints }); }
        outputs.push(r.out);
        if (lab.cur >= 0) lab.steps[lab.cur].push({ t: Number(f?.t) || 0, out: r.out });
      }
      return send(res, 200, { outputs, prints: lab.session.takePrints() });
    }
    if (seg[1] === "finish") {
      const steps = lab.ch.lab.steps.map((st, i) => judge(st.rule, lab.steps[i]));
      const ok = steps.every((x) => x.ok);
      const { lesson, ch } = lab;
      stopLab();
      const gained = game.recordLab(state, lesson, ch, ok);
      return send(res, 200, { ok, steps, gained, record: game.chRec(state, lesson.id, ch.id), state: commit() });
    }
    if (seg[1] === "stop") { stopLab(); return send(res, 200, { ok: true }); }
  }

  if (!GET && p === "/hint") {
    const lesson = lessonOf(body.lesson); const ch = challengeOf(lesson, body.ch);
    const shown = game.useHint(state, lesson, ch);
    commit();
    return send(res, 200, { hints: ch.hints.slice(0, shown), record: game.chRec(state, lesson.id, ch.id) });
  }

  if (!GET && p === "/reveal") {
    const lesson = lessonOf(body.lesson); const ch = challengeOf(lesson, body.ch);
    requireUnlocked(lesson);
    game.reveal(state, lesson, ch);
    return send(res, 200, { solution: ch.solution, explain: ch.explain, record: game.chRec(state, lesson.id, ch.id), state: commit() });
  }

  if (!GET && p === "/exam") {
    const lesson = lessonOf(body.lesson);
    requireUnlocked(lesson);
    if (!Array.isArray(body.choices) || body.choices.length !== lesson.exam.length) bad("Answer every question first.");
    const out = game.recordExam(state, lesson, body.choices.map(Number));
    return send(res, 200, { ...out, record: game.rec(state, lesson.id).exam, state: commit() });
  }

  if (seg[0] === "boss" && seg[1]) {
    const weekN = Number(seg[1]);
    const w = game.view(state, content).weeks.find((x) => x.n === weekN) || bad("No such week", 404);
    if (!w.boss.unlocked) bad("Clear every lesson of the week to wake its boss.", 403);
    if (GET) return send(res, 200, { week: weekN, title: w.title, questions: bossQuestions(weekN) });
    const answers = Array.isArray(body.answers) ? body.answers : bad("No answers");
    let correct = 0;
    for (const a of answers) {
      const [id, idx] = String(a.key).split(":");
      if (content.lessons[id]?.exam[Number(idx)]?.answer === a.choice) correct++;
    }
    const gained = game.recordBoss(state, weekN, correct, answers.length);
    return send(res, 200, { correct, total: answers.length, gained, state: commit() });
  }

  if (seg[0] === "cert") {
    if (GET && seg[1] === "study") {
      if (!seg[2]) return send(res, 200, { guides: content.cert.study.map((g) => ({ slug: g.slug, code: g.code, name: g.name })) });
      const guide = content.cert.study.find((g) => g.slug === seg[2]);
      if (!guide) bad("No study guide with that name");
      return send(res, 200, { guide });
    }
    if (GET && seg[1] === "practice") {
      const n = Math.max(1, Math.min(30, Number(url.searchParams.get("n")) || 10));
      return send(res, 200, { questions: certPick(Number(url.searchParams.get("domain")) || 0, n) });
    }
    if (!GET && seg[1] === "practice") {
      const graded = gradeCert(body.answers);
      const gained = game.recordCertAnswers(state, graded);
      return send(res, 200, { gained, state: commit() });
    }
    if (GET && seg[1] === "mock") return send(res, 200, { minutes: game.RULES.mockMinutes, questions: mockPick() });
    if (!GET && seg[1] === "mock") {
      const graded = gradeCert(body.answers);
      if (!graded.length) bad("No answers");
      const mock = game.recordMock(state, graded, Number(body.seconds) || 0);
      return send(res, 200, { mock, state: commit() });
    }
    if (!GET && seg[1] === "real") {
      state.cert.passedReal = body.passed ? new Date().toISOString() : null;
      return send(res, 200, { state: commit() });
    }
  }

  if (!GET && p === "/settings") {
    if (typeof body.freeRoam === "boolean") state.settings.freeRoam = body.freeRoam;
    return send(res, 200, { state: commit() });
  }
  if (!GET && p === "/reload") { content = loadAll(); return send(res, 200, { state: commit() }); }
  if (!GET && p === "/reset") {
    if (body.confirm !== "RESET") bad("Type RESET to confirm.");
    state = game.resetAll();
    return send(res, 200, { state: commit() });
  }

  bad("Unknown API call", 404);
}

// ---------- server

const allowedHosts = new Set([`127.0.0.1:${PORT}`, `localhost:${PORT}`]);
if (PUBLIC_HOST) allowedHosts.add(PUBLIC_HOST);
if (!LOCAL && !auth.enabled) {
  console.error("Refusing to start: AEG_HOST opens the game to other computers, and the game runs the code it is sent.\nSet AEG_PASSWORD (12 characters or more) as well.");
  process.exit(1);
}
auth.init(game.SAVE_DIR);
// Behind an HTTPS proxy the session cookie must only travel over HTTPS.
const SECURE = Boolean(PUBLIC_HOST);
const OPEN = /^\/(theme\.css|app\.css|art\/[\w.-]+|fonts\/[\w.-]+)$/; // what the sign-in page itself needs

function readForm(req) {
  return new Promise((resolve, reject) => {
    let size = 0; const chunks = [];
    req.on("data", (c) => { size += c.length; if (size > 4096) { reject(new HttpError(413, "Too large")); req.destroy(); } else chunks.push(c); });
    req.on("end", () => resolve(new URLSearchParams(Buffer.concat(chunks).toString("utf8"))));
    req.on("error", reject);
  });
}

async function signIn(req, res, url) {
  const redirect = (to, cookie) => { res.writeHead(303, { location: to, "cache-control": "no-store", ...(cookie ? { "set-cookie": cookie } : {}) }); res.end(); };
  if (url.pathname === "/logout") return redirect("/login", auth.clearCookie(SECURE));
  if (req.method === "POST") {
    const origin = req.headers.origin;
    if (origin && !allowedHosts.has(origin.replace(/^https?:\/\//, ""))) return send(res, 403, "Forbidden", "text/plain");
    const form = await readForm(req);
    if (auth.check(form.get("password"))) return redirect("/", auth.sessionCookie(SECURE));
    return redirect(auth.waitSeconds() ? "/login?wait=" + auth.waitSeconds() : "/login?wrong=1");
  }
  if (auth.signedIn(req)) return redirect("/");
  const wait = Number(url.searchParams.get("wait")) || 0;
  const note = wait ? `Too many wrong tries. Wait ${wait} seconds, then try again.` : url.searchParams.has("wrong") ? "That password is not right." : "";
  const html = await readFile(path.join(PUBLIC, "login.html"), "utf8");
  return send(res, 200, html.replace("__NOTE__", note ? `<p class="note" role="alert">${note}</p>` : ""), TYPES[".html"]);
}

const server = http.createServer(async (req, res) => {
  try {
    // Only this computer's browser, on this address, may talk to the server:
    // the API runs code, so a web page elsewhere must not be able to reach it.
    if (!allowedHosts.has(req.headers.host || "")) return send(res, 403, "Forbidden", "text/plain");
    const url = new URL(req.url, `http://${req.headers.host}`);

    if (auth.enabled) {
      if (url.pathname === "/login" || url.pathname === "/logout") return await signIn(req, res, url);
      if (!auth.signedIn(req) && !OPEN.test(url.pathname)) {
        if (url.pathname.startsWith("/api/")) return send(res, 401, { error: "Sign in again: your session has ended." });
        res.writeHead(303, { location: "/login", "cache-control": "no-store" }); return res.end();
      }
    }

    if (url.pathname.startsWith("/api/")) {
      const origin = req.headers.origin;
      if (origin && !allowedHosts.has(origin.replace(/^https?:\/\//, ""))) return send(res, 403, { error: "Forbidden" });
      if (req.headers["x-aeg-token"] !== TOKEN) return send(res, 403, { error: "Reload the page: the game server was restarted." });
      if (req.method !== "GET" && req.method !== "POST") return send(res, 405, { error: "Method not allowed" });
      return await api(req, res, url);
    }
    if (req.method !== "GET" && req.method !== "HEAD") return send(res, 405, "Method not allowed", "text/plain");
    if (url.pathname === "/" || url.pathname === "/index.html") {
      const html = await readFile(path.join(PUBLIC, "index.html"), "utf8");
      return send(res, 200, html.replace("__AEG_TOKEN__", TOKEN).replace("__AEG_AUTH__", auth.enabled ? "1" : ""), TYPES[".html"]);
    }
    if (url.pathname.startsWith("/course/")) return serveFile(res, COURSE_DIR, decodeURIComponent(url.pathname.slice("/course/".length)));
    return serveFile(res, PUBLIC, decodeURIComponent(url.pathname));
  } catch (e) {
    if (e instanceof HttpError) return send(res, e.code, { error: e.message });
    console.error(e);
    send(res, 500, { error: "The game server hit an error: " + e.message });
  }
});

server.on("error", (e) => {
  if (e.code === "EADDRINUSE") console.error(`Port ${PORT} is busy. Is the game already running? Otherwise start it with PORT=4174 npm start`);
  else console.error(e);
  process.exit(1);
});

server.listen(PORT, HOST, () => {
  const ready = Object.values(content.lessons).filter((l) => l.ready).length;
  console.log(`\n  AI Engineer: the game\n  Open  ${PUBLIC_HOST ? "https://" + PUBLIC_HOST : "http://localhost:" + PORT}\n`);
  if (auth.enabled) console.log(`  Sign-in       on${auth.weak ? "  (WARNING: the password is shorter than 12 characters)" : ""}`);
  console.log(`  Lessons from  ${COURSE_DIR}${existsSync(COURSE_DIR) ? "" : "  (NOT FOUND: set AEG_COURSE_DIR)"}`);
  console.log(`  Missions      ${ready} of ${content.order.length} ready, ${Object.keys(content.cert.byId).length} certification questions`);
  console.log(`  Your code     ${WORK}`);
  console.log(`  Python        ${tool("python")?.version || "not found"}`);
  console.log(`  Rust          ${tool("rustc")?.version || "not found (lesson 1 installs it)"}\n`);
});

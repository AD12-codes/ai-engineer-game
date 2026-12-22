#!/usr/bin/env node
// Checks the game's content. For every code challenge it really runs the
// reference solution (must pass every test) and the starter (must compile or
// load, and must NOT pass).
//
//   node tools/verify-content.mjs            every lesson and the cert bank
//   node tools/verify-content.mjs 0003 0009  only these lessons
//   node tools/verify-content.mjs cert       only the cert bank
import { loadAll } from "../server/content.mjs";
import { grade, tool } from "../server/runner.mjs";
import { checkLab, smokeTest } from "../server/lab.mjs";
import { mkdtemp, writeFile, rm } from "node:fs/promises";
import os from "node:os";
import path from "node:path";

const args = process.argv.slice(2);
const content = loadAll();
let problems = 0, checked = 0;
const fail = (where, msg) => { problems++; console.log(`  FAIL ${where}: ${msg}`); };

function checkQuestion(where, q) {
  if (typeof q.q !== "string" || q.q.trim().length < 12) fail(where, "question text missing or too short");
  if (!Array.isArray(q.options) || q.options.length !== 4) fail(where, "needs exactly 4 options");
  else if (new Set(q.options.map((o) => o.trim())).size !== 4) fail(where, "options must be different");
  if (!Number.isInteger(q.answer) || q.answer < 0 || q.answer > 3) fail(where, "answer must be 0, 1, 2 or 3");
  if (typeof q.explain !== "string" || q.explain.trim().length < 40) fail(where, "explain missing or too short (say why the answer is right and why the tempting wrong one is wrong)");
}

async function checkLesson(id) {
  const l = content.lessons[id];
  if (!l) return fail(id, "not in content/programme.json");
  if (!l.ready) return fail(id, "content/lessons/" + id + "/lesson.json is missing");
  checked++;
  console.log(`${id} ${l.title}`);
  if (!l.summary) fail(id, "summary missing");
  if (!l.concepts.length) fail(id, "concepts missing");
  if (l.challenges.length < 1) fail(id, "needs at least one challenge");
  const ids = new Set();
  for (const c of l.challenges) {
    const where = `${id}/${c.id}`;
    if (ids.has(c.id)) fail(where, "duplicate challenge id"); ids.add(c.id);
    if (!c.title) fail(where, "title missing");
    if (c.brief.trim().length < 80) fail(where, `${c.id}.brief.md missing or too short`);
    if (c.explain.trim().length < 200) fail(where, `${c.id}.explain.md missing or too short`);
    if (c.kind === "env") {
      if (!Array.isArray(c.requires) || !c.requires.length) fail(where, "env challenge needs requires[]");
      continue;
    }
    if (!["python", "rust"].includes(c.kind)) { fail(where, `unknown kind ${c.kind}`); continue; }
    if (c.hints.length < 2 || c.hints.length > 3) fail(where, "needs 2 or 3 hints");
    if (!c.starter.trim() || !c.solution.trim() || !c.tests.trim()) { fail(where, "starter, solution or tests file missing"); continue; }
    if (c.kind === "rust" && !tool("rustc")) { fail(where, "rustc not found, cannot verify"); continue; }

    const sol = await grade(c, c.solution);
    if (!sol.ok) fail(where, `SOLUTION does not pass [${sol.stage}] ${sol.error || sol.tests.filter((t) => !t.ok).map((t) => t.name + ": " + t.message).join(" | ")}`.slice(0, 1500));
    else if (sol.tests.length < 3) fail(where, `only ${sol.tests.length} tests; write at least 3`);
    else console.log(`  ok   ${where} solution passes ${sol.tests.length} tests`);
    if (sol.tests.some((t) => t.doc === t.name.replace(/_/g, " "))) fail(where, "every test needs a one-sentence doc (docstring in Python, /// above the fn in Rust)");

    if (c.lab) {
      if (c.kind !== "python") fail(where, "only a python challenge can carry a lab");
      const bad = checkLab(c.lab);
      bad.forEach((m) => fail(where, m));
      if (!bad.length && c.kind === "python") {
        const dir = await mkdtemp(path.join(os.tmpdir(), "aeg-lab-"));
        try {
          for (const [name, code] of [["solution", c.solution], ["starter", c.starter]]) {
            const f = path.join(dir, `${name}.py`);
            await writeFile(f, code);
            const err = await smokeTest(f, c.lab);
            // The starter may raise NotImplementedError from the learner's part, but must define the entry.
            if (name === "solution" && err) fail(where, `LAB ${err}`.slice(0, 900));
            if (name === "starter" && /could not load/.test(err)) fail(where, `LAB starter must define ${c.lab.entry}: ${err}`.slice(0, 900));
          }
          console.log(`  ok   ${where} lab (${c.lab.instrument}, ${c.lab.steps.length} steps) runs on sample frames`);
        } finally { await rm(dir, { recursive: true, force: true }); }
      }
    }

    const st = await grade(c, c.starter);
    if (st.stage !== "tests") fail(where, `STARTER must compile/load so the learner sees failing tests, not a crash [${st.stage}] ${st.error}`.slice(0, 1200));
    else if (st.ok) fail(where, "STARTER already passes every test");
  }
  if (l.exam.length < 5) fail(id, `exam has ${l.exam.length} questions; needs at least 5`);
  l.exam.forEach((q, i) => checkQuestion(`${id}/exam[${i}]`, q));
  const spread = new Set(l.exam.map((q) => q.answer)).size;
  if (l.exam.length >= 5 && spread < 3) fail(id, "exam answers sit in too few positions; spread the right answer across 0..3");
}

function checkCert() {
  console.log(`cert bank: ${Object.keys(content.cert.byId).length} questions in ${content.cert.domains.length} domains`);
  const seen = new Set();
  let weight = 0;
  for (const d of content.cert.domains) {
    weight += d.weight;
    if (!d.name || !d.weight) fail(`cert/d${d.domain}`, "name or weight missing");
    for (const q of d.questions) {
      const where = `cert/${q.id}`;
      if (!q.id || seen.has(q.id)) fail(where, "id missing or duplicate"); seen.add(q.id);
      checkQuestion(where, q);
    }
    const counts = [0, 1, 2, 3].map((i) => d.questions.filter((q) => q.answer === i).length);
    console.log(`  d${d.domain} ${d.name}: ${d.questions.length} questions, answer positions ${counts.join("/")}`);
    if (d.questions.length >= 8 && Math.max(...counts) > d.questions.length * 0.4) fail(`cert/d${d.domain}`, "right answers are bunched in one position");
  }
  if (content.cert.domains.length && weight !== 100) fail("cert", `domain weights add up to ${weight}, not 100`);
  for (const g of content.cert.study) {
    const where = `cert/study/${g.slug}`;
    const have = new Set(g.course.sections.map((x) => x.n));
    const tasks = g.domains.flatMap((d) => d.tasks);
    console.log(`  study guide ${g.slug}: ${tasks.length} tasks, ${g.course.sections.length} course sections, ${tasks.reduce((n, t) => n + t.extra.length, 0)} extra readings`);
    if (g.domains.reduce((n, d) => n + d.weight, 0) !== 100) fail(where, "domain weights do not add up to 100");
    for (const t of tasks) {
      if (!t.title || !t.covers) fail(`${where}/${t.id}`, "title or covers missing");
      for (const n of t.sections) if (!have.has(n)) fail(`${where}/${t.id}`, `points at section ${n}, which the course does not have`);
      for (const x of t.extra) if (!/^https:\/\//.test(x.url) || !x.title || !x.why) fail(`${where}/${t.id}`, "an extra reading needs a title, an https url and a reason");
    }
  }
}

const lessonArgs = args.filter((a) => /^\d{4}$/.test(a));
const ids = lessonArgs.length ? lessonArgs : args.includes("cert") ? [] : content.order.filter((id) => content.lessons[id].ready);
for (const id of ids) await checkLesson(id);
if (!lessonArgs.length) {
  checkCert();
  const missing = content.order.filter((id) => !content.lessons[id].ready);
  if (missing.length) console.log(`not written yet: ${missing.join(" ")}`);
}
console.log(problems ? `\n${problems} problem(s).` : `\nAll good: ${checked} lesson(s) checked.`);
process.exit(problems ? 1 : 0);

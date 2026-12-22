// Game rules: points, stars, ranks, unlocking and badges. All state lives in
// save/progress.json so progress survives browsers and restarts.
import { readFileSync, writeFileSync, existsSync, mkdirSync, renameSync } from "node:fs";
import path from "node:path";
import { ROOT } from "./content.mjs";

export const SAVE_DIR = process.env.AEG_SAVE_DIR || path.join(ROOT, "save");
const SAVE = path.join(SAVE_DIR, "progress.json");

export const RULES = {
  study: 10,
  challenge: 100,
  env: 50,
  lab: 40,
  hintCost: 10,
  revealedMax: 40,
  flawlessBonus: 20,
  examPerQuestion: 20,
  retakeFactor: 0.7,
  clearExam: 0.6,
  bossPerQuestion: 15,
  bossSize: 10,
  certPerQuestion: 5,
  mockPerCorrect: 2,
  mockSize: 65,
  mockMinutes: 90,
  readyPct: 80,
};

export const RANKS = [
  [0, "Apprentice"], [300, "Tinkerer"], [900, "Builder"], [1800, "Retriever"],
  [3000, "Rustacean"], [4500, "Pipeline Smith"], [6000, "Agent Wrangler"],
  [7800, "Distiller"], [9600, "Inference Engineer"], [11500, "AI Engineer"],
];

const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

const fresh = () => ({
  version: 1, createdAt: new Date().toISOString(), settings: { freeRoam: false },
  lessons: {}, bosses: {}, cert: { answered: {}, mocks: [], passedReal: null },
  days: [], badges: {}, log: [],
});

export function load() {
  if (!existsSync(SAVE)) return fresh();
  try { return { ...fresh(), ...JSON.parse(readFileSync(SAVE, "utf8")) }; }
  catch { renameSync(SAVE, SAVE + ".broken-" + Date.now()); return fresh(); }
}

export function save(state) {
  mkdirSync(SAVE_DIR, { recursive: true });
  writeFileSync(SAVE + ".tmp", JSON.stringify(state, null, 1));
  renameSync(SAVE + ".tmp", SAVE);
}

export function resetAll() {
  if (existsSync(SAVE)) renameSync(SAVE, path.join(SAVE_DIR, `progress.backup-${Date.now()}.json`));
  return fresh();
}

// ---------- per-lesson records

export function rec(state, id) {
  return (state.lessons[id] ||= { studied: false, challenges: {}, exam: null });
}
export function chRec(state, id, ch) {
  return (rec(state, id).challenges[ch] ||= { runs: 0, passed: false, hints: 0, revealed: false, xp: 0, flawless: false });
}

function touch(state, xp, what) {
  const d = today();
  if (!state.days.includes(d)) state.days.push(d);
  if (xp > 0) { state.log.unshift({ at: new Date().toISOString(), xp, what }); state.log.length = Math.min(state.log.length, 60); }
}

export function markStudied(state, lesson) {
  const r = rec(state, lesson.id);
  if (r.studied) return 0;
  r.studied = true;
  touch(state, RULES.study, `Read lesson ${lesson.n}`);
  return RULES.study;
}

export function useHint(state, lesson, ch) {
  const c = chRec(state, lesson.id, ch.id);
  if (c.hints < ch.hints.length) { if (!c.passed) c.hints += 1; else c.hintsAfter = (c.hintsAfter || 0) + 1; }
  return Math.min(ch.hints.length, c.hints + (c.hintsAfter || 0));
}

export function reveal(state, lesson, ch) {
  const c = chRec(state, lesson.id, ch.id);
  if (!c.passed) c.revealed = true;
  c.seenSolution = true;
  touch(state, 0);
}

/** Record a test run. Returns the XP awarded by this run. */
export function recordRun(state, lesson, ch, passed) {
  const c = chRec(state, lesson.id, ch.id);
  c.runs += 1;
  if (!passed || c.passed) { touch(state, 0); return 0; }
  c.passed = true;
  c.passedAt = new Date().toISOString();
  c.failedRuns = c.runs - 1;
  const base = ch.kind === "env" ? RULES.env : RULES.challenge;
  let xp = c.revealed ? Math.round(base * RULES.revealedMax / 100) : base - RULES.hintCost * c.hints;
  if (c.runs === 1 && !c.revealed && c.hints === 0 && ch.kind !== "env") { c.flawless = true; xp += RULES.flawlessBonus; }
  c.xp = xp;
  touch(state, xp, `Passed "${ch.title}" (lesson ${lesson.n})`);
  return xp;
}

/** Record a finished live lab. A lab is a bonus: it is never needed to clear a lesson. */
export function recordLab(state, lesson, ch, passed) {
  const c = chRec(state, lesson.id, ch.id);
  const l = (c.lab ||= { runs: 0, passed: false, xp: 0 });
  l.runs += 1;
  if (!passed || l.passed) { touch(state, 0); return 0; }
  l.passed = true;
  l.passedAt = new Date().toISOString();
  l.xp = RULES.lab;
  touch(state, l.xp, `Live lab "${ch.lab.title}" (lesson ${lesson.n})`);
  return l.xp;
}

const examXp = (e) => Math.max(e.first * RULES.examPerQuestion, Math.round(e.best * RULES.examPerQuestion * RULES.retakeFactor));

export function recordExam(state, lesson, choices) {
  const r = rec(state, lesson.id);
  const total = lesson.exam.length;
  const wrong = [];
  let correct = 0;
  lesson.exam.forEach((q, i) => (choices[i] === q.answer ? correct++ : wrong.push(i)));
  const before = r.exam ? examXp(r.exam) : 0;
  if (!r.exam) r.exam = { attempts: 0, first: correct, best: correct, total };
  r.exam.attempts += 1;
  r.exam.best = Math.max(r.exam.best, correct);
  r.exam.total = total;
  r.exam.last = correct;
  r.exam.lastWrong = wrong;
  const gained = examXp(r.exam) - before;
  touch(state, gained, `Exam for lesson ${lesson.n}: ${correct} of ${total}`);
  return { correct, total, wrong, gained };
}

export function recordBoss(state, week, correct, total) {
  const b = (state.bosses[week] ||= { attempts: 0, best: 0, total });
  const before = b.best * RULES.bossPerQuestion;
  b.attempts += 1; b.total = total; b.last = correct;
  b.best = Math.max(b.best, correct);
  const gained = b.best * RULES.bossPerQuestion - before;
  touch(state, gained, `Week ${week} boss: ${correct} of ${total}`);
  return gained;
}

export function recordCertAnswers(state, graded) {
  let gained = 0;
  for (const g of graded) {
    const a = (state.cert.answered[g.id] ||= { seen: 0, right: false, everRight: false });
    a.seen += 1; a.right = g.ok;
    if (g.ok && !a.everRight) { a.everRight = true; gained += RULES.certPerQuestion; }
  }
  touch(state, gained, `Cert practice: ${graded.filter((g) => g.ok).length} of ${graded.length}`);
  return gained;
}

const mockXp = (state) => RULES.mockPerCorrect * Math.max(0, ...state.cert.mocks.map((m) => m.correct));

export function recordMock(state, graded, seconds, domains) {
  const before = mockXp(state);
  const byDomain = {};
  for (const g of graded) {
    const d = (byDomain[g.domain] ||= { correct: 0, total: 0 });
    d.total += 1; if (g.ok) d.correct += 1;
  }
  const correct = graded.filter((g) => g.ok).length;
  const mock = { at: new Date().toISOString(), correct, total: graded.length, pct: Math.round((100 * correct) / graded.length), seconds, byDomain };
  state.cert.mocks.push(mock);
  recordCertAnswers(state, graded);
  const gained = mockXp(state) - before;
  touch(state, gained, `Mock exam: ${mock.pct}%`);
  return mock;
}

// ---------- derived view

function streak(days) {
  const set = new Set(days);
  const d = new Date();
  const key = (x) => `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, "0")}-${String(x.getDate()).padStart(2, "0")}`;
  if (!set.has(key(d))) d.setDate(d.getDate() - 1); // yesterday still keeps a streak alive
  let n = 0;
  while (set.has(key(d))) { n++; d.setDate(d.getDate() - 1); }
  let best = 0, run = 0, prev = null;
  for (const s of [...set].sort()) {
    const t = new Date(s + "T00:00:00");
    run = prev && Math.round((t - prev) / 86400000) === 1 ? run + 1 : 1;
    best = Math.max(best, run); prev = t;
  }
  return { current: n, best };
}

export function lessonStatus(state, lesson) {
  const r = state.lessons[lesson.id] || { studied: false, challenges: {}, exam: null };
  const chMax = lesson.challenges.reduce((s, c) => s + (c.kind === "env" ? RULES.env : RULES.challenge), 0);
  const examMax = lesson.exam.length * RULES.examPerQuestion;
  const max = RULES.study + chMax + examMax;
  const chXp = lesson.challenges.reduce((s, c) => s + (r.challenges[c.id]?.xp || 0) + (r.challenges[c.id]?.lab?.xp || 0), 0);
  const labs = lesson.challenges.filter((c) => c.lab);
  const labsPassed = labs.filter((c) => r.challenges[c.id]?.lab?.passed).length;
  const eXp = r.exam ? examXp(r.exam) : 0;
  const xp = (r.studied ? RULES.study : 0) + chXp + eXp;
  const challengesPassed = lesson.challenges.filter((c) => r.challenges[c.id]?.passed).length;
  const examOk = lesson.exam.length === 0 || (r.exam && r.exam.best / r.exam.total >= RULES.clearExam);
  const cleared = lesson.ready && challengesPassed === lesson.challenges.length && Boolean(examOk);
  const frac = max ? Math.min(1, xp / max) : 0;
  const stars = !cleared ? 0 : frac >= 0.9 ? 3 : frac >= 0.7 ? 2 : 1;
  return { xp, max, stars, cleared, studied: r.studied, challengesPassed, challengeCount: lesson.challenges.length, labCount: labs.length, labsPassed, exam: r.exam, started: Boolean(state.lessons[lesson.id]) };
}

const BADGES = [
  ["first-steps", "First green run", "Pass your first code challenge.", "spark"],
  ["toolbox", "Toolbox ready", "Clear lesson 1: every tool installed and answering.", "wrench"],
  ["flawless", "First try", "Pass a challenge on the first run with no hints.", "bolt"],
  ["flawless-5", "Clean hands", "Pass five challenges on the first run with no hints.", "bolt"],
  ["own-hands-10", "Own two hands", "Pass ten challenges without opening the solution first.", "hand"],
  ["stubborn", "Stubborn", "Pass a challenge after five or more failed runs.", "anvil"],
  ["ace", "Ace", "Score 100% on a lesson exam at the first attempt.", "target"],
  ["ace-5", "Sharpshooter", "Five lesson exams at 100% on the first attempt.", "target"],
  ["debrief-10", "Reads the answer key", "Study the worked solution of ten challenges.", "book"],
  ["rustacean", "Rustacean", "Pass ten Rust challenges.", "crab"],
  ["pythonista", "Pythonista", "Pass ten Python challenges.", "snake"],
  ["stars-10", "Constellation", "Earn three stars on ten lessons.", "star"],
  ["streak-3", "Three in a row", "Play on three days in a row.", "flame"],
  ["streak-7", "A full week", "Play on seven days in a row.", "flame"],
  ["streak-14", "Fortnight", "Play on fourteen days in a row.", "flame"],
  ["boss-1", "Boss down", "Score 80% or more against a week boss.", "skull"],
  ["boss-all", "No bosses left", "Score 80% or more against every week boss.", "crown"],
  ["ship-vecsearch", "Shipped: vecsearch", "Clear every lesson of week 1.", "ship"],
  ["ship-ragdocs", "Shipped: ragdocs", "Clear every lesson of weeks 2 to 5.", "ship"],
  ["ship-nod", "Shipped: Nod", "Clear every lesson of weeks 6 to 8.", "ship"],
  ["ship-mirror", "Shipped: Mirror", "Clear every lesson of weeks 9 to 11.", "ship"],
  ["lab-1", "On camera", "Pass your first live lab: your own code, judged on your own camera or microphone.", "camera"],
  ["lab-all", "Seen and heard", "Pass every live lab.", "camera"],
  ["cert-100", "Question grinder", "Answer 100 certification questions correctly.", "cloud"],
  ["cert-domains", "Five for five", "Get 80% of every exam domain's questions right at least once.", "cloud"],
  ["cert-mock", "Mock passed", "Score 80% or more on a full mock exam.", "cloud"],
  ["cert-ready", "Book the exam", "Score 80% or more on two mock exams. This is your plan's signal to book AIF-C01.", "ticket"],
  ["certified", "AWS Certified AI Practitioner", "Pass the real AIF-C01 exam and record it here.", "medal"],
  ["graduate", "AI Engineer", "Clear all 41 lessons.", "crown"],
];

export function view(state, content) {
  const { programme, lessons, order, cert } = content;
  const status = {};
  let prevCleared = true;
  for (const id of order) {
    const s = lessonStatus(state, lessons[id]);
    s.unlocked = state.settings.freeRoam || prevCleared;
    status[id] = s;
    prevCleared = s.cleared;
  }

  const weeks = programme.weeks.map((w) => {
    const ls = w.lessons.map((id) => status[id]);
    const cleared = ls.every((s) => s.cleared);
    const b = state.bosses[w.n] || null;
    return {
      n: w.n, title: w.title, project: w.project, blurb: w.blurb, cleared,
      lessons: w.lessons.map((id) => ({ id, n: lessons[id].n, title: lessons[id].title, kicker: lessons[id].kicker, ready: lessons[id].ready, kinds: [...new Set(lessons[id].challenges.map((c) => c.kind))], ...status[id] })),
      boss: { unlocked: cleared || state.settings.freeRoam, attempts: b?.attempts || 0, best: b?.best || 0, total: b?.total || 0, beaten: Boolean(b && b.total && b.best / b.total >= 0.8), xp: (b?.best || 0) * RULES.bossPerQuestion },
    };
  });

  // certification summary
  const domains = cert.domains.map((d) => {
    const right = d.questions.filter((q) => state.cert.answered[q.id]?.everRight).length;
    const seen = d.questions.filter((q) => state.cert.answered[q.id]).length;
    return { domain: d.domain, name: d.name, weight: d.weight, total: d.questions.length, seen, right, pct: d.questions.length ? Math.round((100 * right) / d.questions.length) : 0 };
  });
  const certRight = Object.values(state.cert.answered).filter((a) => a.everRight).length;
  const certXp = certRight * RULES.certPerQuestion + mockXp(state);
  const goodMocks = state.cert.mocks.filter((m) => m.pct >= RULES.readyPct).length;

  const lessonXp = order.reduce((s, id) => s + status[id].xp, 0);
  const bossXp = weeks.reduce((s, w) => s + w.boss.xp, 0);
  const xp = lessonXp + bossXp + certXp;

  let rankIdx = 0;
  RANKS.forEach(([min], i) => { if (xp >= min) rankIdx = i; });
  const next = RANKS[rankIdx + 1] || null;

  // facts for badges
  const allCh = order.flatMap((id) => lessons[id].challenges.map((c) => ({ kind: c.kind, r: state.lessons[id]?.challenges[c.id] })));
  const passed = allCh.filter((c) => c.r?.passed);
  const labCount = order.reduce((s, id) => s + status[id].labCount, 0);
  const labsPassed = order.reduce((s, id) => s + status[id].labsPassed, 0);
  const exams = order.map((id) => state.lessons[id]?.exam).filter(Boolean);
  const aces = exams.filter((e) => e.total > 0 && e.first === e.total).length;
  const st = streak(state.days);
  const weekCleared = (from, to) => weeks.filter((w) => w.n >= from && w.n <= to).every((w) => w.cleared);
  const facts = {
    "first-steps": passed.length >= 1,
    toolbox: Boolean(status["0001"]?.cleared),
    flawless: passed.some((c) => c.r.flawless),
    "flawless-5": passed.filter((c) => c.r.flawless).length >= 5,
    "own-hands-10": passed.filter((c) => !c.r.revealed && c.kind !== "env").length >= 10,
    stubborn: passed.some((c) => (c.r.failedRuns || 0) >= 5),
    ace: aces >= 1,
    "ace-5": aces >= 5,
    "debrief-10": allCh.filter((c) => c.r?.seenSolution).length >= 10,
    rustacean: passed.filter((c) => c.kind === "rust").length >= 10,
    pythonista: passed.filter((c) => c.kind === "python").length >= 10,
    "stars-10": order.filter((id) => status[id].stars === 3).length >= 10,
    "streak-3": st.best >= 3, "streak-7": st.best >= 7, "streak-14": st.best >= 14,
    "boss-1": weeks.some((w) => w.boss.beaten),
    "boss-all": weeks.every((w) => w.boss.beaten),
    "ship-vecsearch": weekCleared(1, 1), "ship-ragdocs": weekCleared(2, 5),
    "ship-nod": weekCleared(6, 8), "ship-mirror": weekCleared(9, 11),
    "lab-1": labsPassed >= 1, "lab-all": labCount > 0 && labsPassed === labCount,
    "cert-100": certRight >= 100,
    "cert-domains": domains.length > 0 && domains.every((d) => d.pct >= 80),
    "cert-mock": goodMocks >= 1, "cert-ready": goodMocks >= 2,
    certified: Boolean(state.cert.passedReal),
    graduate: order.every((id) => status[id].cleared),
  };
  const newBadges = [];
  for (const [id, name, how, icon] of BADGES) {
    if (facts[id] && !state.badges[id]) { state.badges[id] = new Date().toISOString(); newBadges.push({ id, name, how, icon }); }
  }
  const badges = BADGES.map(([id, name, how, icon]) => ({ id, name, how, icon, earnedAt: state.badges[id] || null }));

  const nextLesson = order.find((id) => status[id].unlocked && !status[id].cleared) || null;
  const stars = order.reduce((s, id) => s + status[id].stars, 0);

  return {
    title: programme.title,
    player: {
      xp, rank: RANKS[rankIdx][1], rankIndex: rankIdx, rankMin: RANKS[rankIdx][0], nextRank: next ? next[1] : null, nextAt: next ? next[0] : null,
      streak: st.current, bestStreak: st.best, stars, maxStars: order.length * 3,
      cleared: order.filter((id) => status[id].cleared).length, lessonCount: order.length,
      challengesPassed: passed.length, labCount, labsPassed, badgeCount: badges.filter((b) => b.earnedAt).length,
    },
    ranks: RANKS.map(([min, name]) => ({ min, name })),
    weeks, nextLesson, badges, newBadges,
    cert: { domains, right: certRight, total: Object.keys(cert.byId).length, xp: certXp, mocks: state.cert.mocks.slice(-8), goodMocks, passedReal: state.cert.passedReal, canMock: Object.keys(cert.byId).length >= 20, study: (cert.study || []).map((g) => ({ slug: g.slug, code: g.code, name: g.name, course: g.course.title })) },
    settings: state.settings, log: state.log.slice(0, 12), rules: RULES,
  };
}

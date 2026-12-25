// AI Engineer: the game. One page, no build step, talks to server/server.mjs.

import { ICON } from "./icons.js";
import { mountLab } from "./lab.js";

const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const view = $("#view");
const art = (name) => `<img class="twelve" src="/art/twelve-${name}.svg" alt="">`;
const KIND = { rust: "Rust", python: "Python", env: "Toolbox" };

let S = null; // game state from the server
let cleanup = () => {}; // undo for the current view's timers and listeners

// ---------- server

async function api(path, body) {
  const res = await fetch("/api" + path, {
    method: body === undefined ? "GET" : "POST",
    headers: { "x-aeg-token": window.AEG_TOKEN, ...(body === undefined ? {} : { "content-type": "application/json" }) },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({ error: "The server sent something unreadable." }));
  if (res.status === 401) { location.href = "/login"; throw new Error("signed out"); }
  if (!res.ok) { toast(`<b>Hmm.</b> ${esc(data.error || res.statusText)}`, "err"); throw new Error(data.error || res.statusText); }
  if (data.state) setState(data.state);
  if (data.gained > 0) toast(`<b>+${data.gained} XP</b>`);
  return data;
}

function setState(s) {
  const tools = S?.tools;
  S = s.tools ? s : { ...s, tools };
  for (const b of s.newBadges || []) toast(`<span class="ico">${ICON[b.icon] || ICON.medal}</span><span><b>Badge earned: ${esc(b.name)}</b><br><span class="small muted">${esc(b.how)}</span></span>`, "badge-toast", 7000);
  renderTop();
}

function toast(html, cls = "", ms = 3800) {
  const t = document.createElement("div");
  t.className = "toast " + cls;
  t.innerHTML = html;
  $("#toasts").append(t);
  setTimeout(() => t.remove(), ms);
}

// ---------- small markdown renderer (the subset content/AUTHORING.md allows)

function inline(text) {
  // Code spans are set aside first, so bold or italic may wrap them: **`y` grows downward**.
  const codes = [];
  const held = String(text).replace(/`([^`\n]+)`/g, (m, code) => { codes.push(`<code>${esc(code)}</code>`); return `\u0000${codes.length - 1}\u0000`; });
  return esc(held)
    .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/\*\*(\S(?:[^*]*?\S)?)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[\s(])\*(\S(?:[^*]*?\S)?)\*(?=[\s).,;:!?]|$)/g, "$1<em>$2</em>")
    .replace(/\u0000(\d+)\u0000/g, (m, i) => codes[+i]);
}

function md(src) {
  const blocks = [];
  src = String(src || "").replace(/\r/g, "").replace(/```[\w-]*\n([\s\S]*?)```/g, (m, code) => {
    blocks.push(`<pre><code>${esc(code.replace(/\n$/, ""))}</code></pre>`);
    return `\n@@B${blocks.length - 1}@@\n`;
  });
  const out = [];
  let cur = null; // { type: "p" | "ul" | "ol" | "table", items: [] }
  const item = (i) => `<li>${inline(i.text)}${i.sub.length ? `<ul>${i.sub.map((x) => `<li>${inline(x)}</li>`).join("")}</ul>` : ""}</li>`;
  const cells = (row) => row.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
  const flush = () => {
    if (!cur) return;
    if (cur.type === "p") out.push(`<p>${inline(cur.items.join(" "))}</p>`);
    else if (cur.type === "table") {
      const rows = cur.items.filter((r) => !/^\|?[\s:|-]+\|?$/.test(r.trim())).map(cells);
      out.push(`<table class="t">${rows.map((r, k) => `<tr>${r.map((c) => (k ? `<td>${inline(c)}</td>` : `<th>${inline(c)}</th>`)).join("")}</tr>`).join("")}</table>`);
    } else out.push(`<${cur.type}>${cur.items.map(item).join("")}</${cur.type}>`);
    cur = null;
  };
  const isList = () => cur && (cur.type === "ul" || cur.type === "ol");
  for (const line of src.split("\n")) {
    let m;
    if (!line.trim()) flush();
    else if ((m = line.match(/^@@B(\d+)@@$/))) { flush(); out.push(blocks[+m[1]]); }
    else if ((m = line.match(/^(#{1,4})\s+(.*)$/))) { flush(); const n = Math.min(4, Math.max(2, m[1].length)); out.push(`<h${n}>${inline(m[2])}</h${n}>`); }
    else if (/^\s*\|.*\|\s*$/.test(line)) { if (cur?.type !== "table") { flush(); cur = { type: "table", items: [] }; } cur.items.push(line); }
    else if (isList() && cur.items.length && (m = line.match(/^\s{2,}(?:[-*]|\d+[.)])\s+(.*)$/))) cur.items[cur.items.length - 1].sub.push(m[1]);
    else if ((m = line.match(/^\s*[-*]\s+(.*)$/))) { if (cur?.type !== "ul") { flush(); cur = { type: "ul", items: [] }; } cur.items.push({ text: m[1], sub: [] }); }
    else if ((m = line.match(/^\s*\d+[.)]\s+(.*)$/))) { if (cur?.type !== "ol") { flush(); cur = { type: "ol", items: [] }; } cur.items.push({ text: m[1], sub: [] }); }
    else if (isList() && /^\s+/.test(line)) { const last = cur.items[cur.items.length - 1]; if (last.sub.length) last.sub[last.sub.length - 1] += " " + line.trim(); else last.text += " " + line.trim(); }
    else if (cur?.type === "p") cur.items.push(line.trim());
    else { flush(); cur = { type: "p", items: [line.trim()] }; }
  }
  flush();
  return `<div class="md">${out.join("")}</div>`;
}

const stars = (n, of = 3) => `<span class="stars" title="${n} of ${of} stars">${"★".repeat(n)}<span class="off">${"★".repeat(of - n)}</span></span>`;
const shuffle = (list) => { const a = [...list]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const allLessons = () => S.weeks.flatMap((w) => w.lessons);
const fmtTime = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

// ---------- top bar

function renderTop() {
  if (!S) return;
  const p = S.player;
  const span = p.nextAt ? p.nextAt - p.rankMin : 1;
  const pct = p.nextAt ? Math.round((100 * (p.xp - p.rankMin)) / span) : 100;
  const at = location.hash.split("/")[1] || "";
  const tab = (href, name, key) => `<a href="${href}" class="${at === key || (key === "" && (at === "lesson" || at === "boss")) ? "on" : ""}">${name}</a>`;
  $("#top").innerHTML = `<div class="bar">
    <a class="brand" href="#/"><img class="logo" src="/art/ad12-mark.svg" alt=""><span>AI Engineer<small>the 90-day game</small></span></a>
    <nav class="tabs">${tab("#/", "Quest map", "")}${tab("#/cert", "Certification", "cert")}${tab("#/badges", "Badges", "badges")}${tab("#/help", "How it works", "help")}${window.AEG_AUTH ? `<a href="/logout">Sign out</a>` : ""}</nav>
    <div class="hud">
      <div class="rank"><div class="row"><b>${esc(p.rank)}</b><span>${p.xp.toLocaleString()} XP${p.nextAt ? ` · ${(p.nextAt - p.xp).toLocaleString()} to ${esc(p.nextRank)}` : ""}</span></div><div class="xpbar"><i style="width:${pct}%"></i></div></div>
      <div class="stat"><b>${ICON.flame} ${p.streak}</b><span>day streak</span></div>
      <div class="stat"><b><span style="color:var(--gold)">★</span> ${p.stars}</b><span>of ${p.maxStars}</span></div>
      <div class="stat"><b>${p.cleared}/${p.lessonCount}</b><span>lessons</span></div>
    </div></div>`;
}

// ---------- quest map

function viewMap() {
  const next = allLessons().find((l) => l.id === S.nextLesson);
  const hero = next
    ? `<div class="hero">${art("working")}<div class="grow"><div class="kick">${next.started ? "Continue" : "Next mission"} · Lesson ${next.n}</div><h1>${esc(next.title)}</h1><div class="muted">${esc(next.kicker || "")}</div></div><a class="btn primary highlight" href="#/lesson/${next.id}">${next.started ? "Continue" : "Start"} mission →</a></div>`
    : `<div class="hero">${art("done")}<div class="grow"><div class="kick">Every mission cleared</div><h1>You finished the path.</h1><div class="muted">Replay any lesson for more stars, beat the bosses, or sit a mock exam.</div></div></div>`;

  const weeks = S.weeks.map((w) => {
    const nodes = w.lessons.map((l) => {
      const cls = ["node", l.cleared ? "cleared" : "", !l.unlocked || !l.ready ? "locked" : "", l.id === S.nextLesson ? "current" : ""].join(" ");
      const kinds = l.kinds.map((k) => `<span class="chip ${k}">${KIND[k]}</span>`).join("") + (l.labCount ? `<span class="chip lab ${l.labsPassed === l.labCount ? "done" : ""}" title="This mission has a live lab on your camera or microphone">${ICON.camera} Lab</span>` : "");
      const foot = !l.ready ? "Mission not written yet" : !l.unlocked ? `${ICON.lock} Locked` : `${l.xp} / ${l.max} XP`;
      const body = `<div class="num"><span>LESSON ${l.n}</span>${l.cleared ? stars(l.stars) : ""}</div><div class="t">${esc(l.title)}</div><div class="foot"><span>${foot}</span><span>${kinds}</span></div>`;
      return l.unlocked && l.ready ? `<a class="${cls}" href="#/lesson/${l.id}">${body}</a>` : `<div class="${cls}">${body}</div>`;
    }).join("");
    const b = w.boss;
    const bossBody = `<div class="num"><span>WEEK ${w.n} BOSS</span><span>${ICON.skull}</span></div><div class="t">Mixed questions from this week and earlier</div><div class="foot"><span>${!b.unlocked ? `${ICON.lock} Clear the week first` : b.attempts ? `Best ${b.best} of ${b.total}` : "Ready to fight"}</span><span>${b.beaten ? "✔ beaten" : ""}</span></div>`;
    const boss = b.unlocked ? `<a class="node boss ${b.beaten ? "beaten" : ""}" href="#/boss/${w.n}">${bossBody}</a>` : `<div class="node boss locked">${bossBody}</div>`;
    return `<section class="panel week"><div class="week-head"><span class="wn">Week ${w.n}</span><h2>${esc(w.title)}</h2><span class="chip">${esc(w.project)}</span>${w.cleared ? '<span class="done">✔ cleared</span>' : ""}</div><div class="muted small">${esc(w.blurb)}</div><div class="nodes">${nodes}${boss}</div></section>`;
  }).join("");

  const c = S.cert;
  const doms = c.domains.map((d) => `<div class="dom"><div class="row"><span>${esc(d.name)}</span><span class="muted">${d.pct}%</span></div><div class="meter"><i style="width:${d.pct}%"></i></div></div>`).join("");
  const earned = S.badges.filter((b) => b.earnedAt);
  const mini = [...earned, ...S.badges.filter((b) => !b.earnedAt)].slice(0, 14).map((b) => `<span class="${b.earnedAt ? "" : "off"}" title="${esc(b.name)}: ${esc(b.how)}">${ICON[b.icon]}</span>`).join("");
  const log = S.log.length ? S.log.map((e) => `<li><span>${esc(e.what)}</span><b>+${e.xp}</b></li>`).join("") : '<li class="muted">Nothing yet. Start the first mission.</li>';
  const t = S.tools || {};
  const tools = ["python", "rustc", "cargo", "uv", "git"].map((k) => `<div><span>${k}</span><span class="${t[k] ? "yes" : "no"}">${t[k] ? esc(t[k].replace(/^(Python|rustc|cargo|uv|git version)\s*/i, "").split(" ")[0]) : "missing"}</span></div>`).join("");

  view.innerHTML = `${hero}<div class="grid2"><div>${weeks}</div><aside class="side">
    <div class="panel"><h3>AWS AI Practitioner</h3>${doms || '<p class="muted small">Question bank not loaded.</p>'}<p class="small muted" style="margin:10px 0">${c.right} of ${c.total} questions mastered · ${c.goodMocks} mock${c.goodMocks === 1 ? "" : "s"} at 80%+</p><a class="btn sm" href="#/cert">Open the arena</a></div>
    <div class="panel"><h3>Badges · ${earned.length} of ${S.badges.length}</h3><div class="mini-badges">${mini}</div><p style="margin:10px 0 0"><a class="btn sm" href="#/badges">See all</a></p></div>
    <div class="panel"><h3>Recent points</h3><ul class="log">${log}</ul></div>
    <div class="panel"><h3>Your toolbox</h3><div class="tools">${tools}</div></div>
  </aside></div>`;
}

// ---------- quiz engine (lesson exams, bosses, cert practice, mock exam)

/**
 * questions: [{ q, options, answer, explain, tag? }]
 * mode "learn": answer, see the explanation, move on. mode "exam": no feedback until the end, timer, free navigation.
 * onDone(picks, seconds) -> { headline, sub, extra }  (picks are original option indices, or null)
 */
function runQuiz(el, { questions, mode = "learn", title, minutes = 0, onDone, again, back }) {
  const order = questions.map((q) => shuffle(q.options.map((_, i) => i)));
  const picks = questions.map(() => null);
  const flags = new Set();
  const started = Date.now();
  let i = 0, finished = false, timer = null;

  const optionHtml = (qi, reveal) => order[qi].map((orig, pos) => {
    const q = questions[qi];
    let cls = "opt";
    if (reveal) { if (orig === q.answer) cls += " right"; else if (picks[qi] === orig) cls += " wrong"; }
    else if (picks[qi] === orig) cls += " picked";
    return `<button class="${cls}" data-pick="${orig}" ${reveal ? "disabled" : ""}><span class="k">${"ABCD"[pos]}</span>${md(q.options[orig])}</button>`;
  }).join("");
  const whyHtml = (qi) => {
    const q = questions[qi], ok = picks[qi] === q.answer;
    return `<div class="why"><b class="v ${ok ? "ok" : "no"}">${ok ? "Correct." : picks[qi] === null ? "Not answered." : "Not quite."}</b>${md(q.explain)}</div>`;
  };

  function draw() {
    if (finished) return;
    const q = questions[i];
    const answered = picks[i] !== null;
    const learn = mode === "learn";
    const prog = questions.length <= 30 ? `<div class="qprog">${questions.map((qq, k) => `<i class="${k === i ? "cur" : picks[k] === null ? "" : learn ? (picks[k] === qq.answer ? "ok" : "no") : "seen"}"></i>`).join("")}</div>` : "";
    const grid = !learn ? `<div class="qgrid">${questions.map((_, k) => `<button data-go="${k}" class="${k === i ? "cur" : ""} ${picks[k] !== null ? "ans" : ""} ${flags.has(k) ? "flag" : ""}">${k + 1}</button>`).join("")}</div>` : "";
    const last = i === questions.length - 1;
    const left = picks.filter((p) => p === null).length;
    el.innerHTML = `<div class="quiz">
      <div class="qnav" style="margin:0 0 12px"><h2>${esc(title)}</h2>${minutes ? '<span class="timer" id="clock"></span>' : ""}</div>
      ${prog}
      <div class="qcard"><div class="qn"><span>Question ${i + 1} of ${questions.length}</span><span>${esc(q.tag || "")}</span></div>
        <div class="qt">${md(q.q)}</div>${optionHtml(i, learn && answered)}${learn && answered ? whyHtml(i) : ""}</div>
      <div class="qnav">
        ${learn ? "<span></span>" : `<span><button class="btn sm" data-go="${i - 1}" ${i === 0 ? "disabled" : ""}>← Back</button> <button class="btn sm ghost" data-flag>${flags.has(i) ? "Unflag" : "Flag for review"}</button></span>`}
        ${learn
          ? `<button class="btn primary" data-next ${answered ? "" : "disabled"}>${last ? "Finish" : "Next question →"}</button>`
          : `<span>${last ? "" : `<button class="btn" data-go="${i + 1}">Next →</button> `}<button class="btn primary" data-submit>Submit exam${left ? ` (${left} unanswered)` : ""}</button></span>`}
      </div>${grid}</div>`;
    tick();
  }

  function tick() {
    const clock = $("#clock", el);
    if (!clock || !minutes) return;
    const left = Math.max(0, minutes * 60 - (Date.now() - started) / 1000);
    clock.textContent = "⏱ " + fmtTime(left);
    clock.classList.toggle("low", left < 300);
    if (left <= 0 && !finished) finish();
  }

  async function finish() {
    if (finished) return;
    finished = true;
    clearInterval(timer);
    el.removeEventListener("click", onClick);
    el.innerHTML = '<p class="loading">Marking…</p>';
    const seconds = Math.round((Date.now() - started) / 1000);
    let r;
    try { r = await onDone([...picks], seconds); } catch { r = { headline: "Could not save", sub: "The answers were not recorded. Is the game server still running?" }; }
    const correct = questions.filter((q, k) => picks[k] === q.answer).length;
    const review = questions.map((q, k) => `<div class="qcard"><div class="qn"><span>Question ${k + 1}</span><span>${esc(q.tag || "")}</span></div><div class="qt">${md(q.q)}</div>${optionHtml(k, true)}${whyHtml(k)}</div>`).join("");
    el.innerHTML = `<div class="quiz"><div class="panel scorecard"><div class="muted">${esc(title)}</div><div class="big">${correct} / ${questions.length}</div><h2>${esc(r.headline || "")}</h2><p class="muted">${r.sub || ""}</p>${r.extra || ""}
      <p style="margin-top:16px"><button class="btn" data-again>Try again</button> <button class="btn primary" data-back>${esc(back?.label || "Back")}</button></p></div>
      <h2 style="margin:22px 0 12px">Review: every answer explained</h2><div class="review">${review}</div></div>`;
    $("[data-again]", el).onclick = again;
    $("[data-back]", el).onclick = back?.go;
    window.scrollTo(0, 0);
  }

  function onClick(e) {
    const b = e.target.closest("button");
    if (!b || finished) return;
    if (b.dataset.pick !== undefined) { picks[i] = Number(b.dataset.pick); draw(); }
    else if (b.dataset.next !== undefined) { if (i === questions.length - 1) finish(); else { i++; draw(); window.scrollTo(0, 0); } }
    else if (b.dataset.go !== undefined) { i = Math.max(0, Math.min(questions.length - 1, Number(b.dataset.go))); draw(); }
    else if (b.dataset.flag !== undefined) { flags.has(i) ? flags.delete(i) : flags.add(i); draw(); }
    else if (b.dataset.submit !== undefined) {
      const left = picks.filter((p) => p === null).length;
      if (!left || confirm(`${left} question${left === 1 ? " is" : "s are"} unanswered and will count as wrong. Submit anyway?`)) finish();
    }
  }
  el.addEventListener("click", onClick);
  if (minutes) timer = setInterval(tick, 1000);
  draw();
  return () => { clearInterval(timer); el.removeEventListener("click", onClick); };
}

// ---------- lesson (mission)

async function viewLesson(id, tabArg) {
  const me = allLessons().find((l) => l.id === id);
  if (!me) return (view.innerHTML = '<p class="loading">No such lesson.</p>');
  if (!me.unlocked) return (view.innerHTML = `<div class="panel">${art("blocked")}<h2>Lesson ${me.n} is locked</h2><p class="muted">Clear the lesson before it first: pass its code challenges and score 60% or more on its exam. You can also switch on free roam under <a href="#/help">How it works</a>.</p><a class="btn" href="#/">Back to the map</a></div>`);
  let L = await api("/lesson/" + id);
  if (!L.ready) return (view.innerHTML = `<div class="panel"><h2>Lesson ${L.n}: ${esc(L.title)}</h2><p class="muted">This mission has not been written yet. You can still read the lesson.</p>${L.url ? `<a class="btn" href="${L.url}" target="_blank">Open the lesson</a>` : ""}</div>`);

  const tabs = ["study", ...L.challenges.map((c) => c.id), "exam", "debrief"];
  let tab = tabs.includes(tabArg) ? tabArg : !L.studied ? "study" : L.challenges.find((c) => !c.record.passed)?.id || (L.examRecord ? "debrief" : "exam");
  let stopQuiz = () => {};
  let stopLab = () => {}; // frees the camera or microphone of a running live lab
  const run = {}; // per challenge: { busy, result }
  const synced = Object.fromEntries(L.challenges.map((c) => [c.id, c.code]));
  let saveTimer = null;

  const status = () => allLessons().find((l) => l.id === id);
  const examOk = () => L.examRecord && L.examRecord.best / L.examRecord.total >= S.rules.clearExam;

  function frame() {
    const s = status();
    const label = { study: "1 · Study", exam: `${L.challenges.length + 2} · Exam`, debrief: `${L.challenges.length + 3} · Debrief` };
    const done = { study: L.studied, exam: examOk(), debrief: s.cleared };
    const steps = tabs.map((t) => {
      const c = L.challenges.find((x) => x.id === t);
      const name = c ? `${L.challenges.indexOf(c) + 2} · ${KIND[c.kind]} challenge${c.lab ? ` ${ICON[c.lab.instrument === "mic" ? "mic" : "camera"]}` : ""}` : label[t];
      const ok = c ? c.record.passed : done[t];
      return `<button data-tab="${t}" class="${t === tab ? "on" : ""}"><span class="dot ${ok ? "ok" : ""}">${ok ? "✓" : ""}</span>${name}</button>`;
    }).join("");
    view.innerHTML = `<div class="lhead"><div><div class="kick"><a href="#/">Quest map</a> · Week ${L.week} · Lesson ${L.n}</div><h1>${esc(L.title)}</h1><div class="muted">${esc(L.summary)}</div><div style="margin-top:6px">${L.concepts.map((c) => `<span class="chip">${esc(c)}</span>`).join("")}</div></div>
      <div class="lscore"><div class="stars">${stars(s.stars)}</div><div class="big">${s.xp} <span class="muted small">/ ${s.max} XP</span></div><div class="small ${s.cleared ? "" : "muted"}" style="${s.cleared ? "color:var(--ok)" : ""}">${s.cleared ? "✔ Lesson cleared" : "Clear it: pass the challenges, 60% on the exam"}</div></div></div>
      <div class="steps">${steps}</div><div id="pane"></div>`;
    $$("[data-tab]", view).forEach((b) => (b.onclick = () => go(b.dataset.tab)));
    pane();
  }

  function go(t) {
    stopQuiz(); stopQuiz = () => {};
    tab = t;
    history.replaceState(null, "", `#/lesson/${id}/${t}`);
    frame();
    window.scrollTo(0, 0);
  }

  function pane() {
    stopLab(); stopLab = () => {};
    const el = $("#pane", view);
    if (tab === "study") return paneStudy(el);
    if (tab === "exam") return paneExam(el);
    if (tab === "debrief") return paneDebrief(el);
    return paneChallenge(el, L.challenges.find((c) => c.id === tab));
  }

  // --- study
  function paneStudy(el) {
    const first = tabs[1];
    el.innerHTML = `<div class="study"><div class="studybar">
      ${L.studied ? '<span class="chip" style="color:var(--ok)">✓ Read</span>' : `<button class="btn primary" id="read">I have worked through it (+${S.rules.study} XP)</button>`}
      <a class="btn" href="${L.url}" target="_blank" rel="noopener">Open in its own tab ↗</a>
      <button class="btn" data-goto="${first}">Go to the ${first === "exam" ? "exam" : "code challenge"} →</button>
      <span class="muted small">Do the lesson's predictions and "your turn" steps in your own editor first. The game then tests the idea with a fresh challenge.</span></div>
      ${L.url ? `<iframe src="${L.url}" title="Lesson ${L.n}"></iframe>` : '<p class="muted">The lesson file was not found in the course folder.</p>'}</div>`;
    const read = $("#read", el);
    if (read) read.onclick = async () => { await api(`/lesson/${id}/studied`, {}); L.studied = true; frame(); };
    $("[data-goto]", el).onclick = (e) => go(e.target.dataset.goto);
  }

  // --- challenge
  function solutionHtml(c) {
    const lang = c.kind === "rust" ? "rust" : "python";
    return `<div class="solution"><h2>Worked solution</h2>${c.solution ? md("```" + lang + "\n" + c.solution + "\n```") : ""}${md(c.explain)}</div>`;
  }

  function resultsHtml(c) {
    const r = run[c.id]?.result;
    if (run[c.id]?.busy) return `<div class="results"><p class="muted">${c.kind === "rust" ? "Compiling and running the tests…" : c.kind === "env" ? "Checking your tools…" : "Running the tests…"}</p></div>`;
    if (!r) {
      if (c.kind === "env") return "";
      const names = [...c.tests.matchAll(c.kind === "rust" ? /((?:[ \t]*\/\/\/[^\n]*\n)+)(?:[ \t]*#\[[^\n]*\n)*[ \t]*fn\s+\w+/g : /def test_\w+\([^)]*\):\s*\n\s+(?:"""|''')([\s\S]*?)(?:"""|''')/g)]
        .map((m) => m[1].split("\n").map((l) => l.replace(/^\s*\/\/\/\s?/, "").trim()).join(" ").trim());
      return `<div class="results"><h3 class="muted small">${c.record.passed ? "Passed: the tests your code satisfied" : "The tests your code must pass"}</h3><ul class="tests">${names.map((n) => `<li class="${c.record.passed ? "ok" : "wait"}">${c.record.passed ? "✔ " : ""}${inline(n)}</li>`).join("")}</ul></div>`;
    }
    const passed = r.tests.filter((t) => t.ok).length;
    let head = "";
    if (r.stage === "compile") head = `<div class="notice bad"><b>It does not compile yet.</b> Read the first error from the top: the line with <code>--&gt;</code> says where, and the labels say why.</div><pre class="term">${esc(r.error)}</pre>`;
    else if (r.stage === "load") head = `<div class="notice bad"><b>Your file could not be loaded.</b> Fix this first; the tests have not run.</div><pre class="term">${esc(r.error)}</pre>`;
    else if (r.stage === "toolchain") head = `<div class="notice">${esc(r.error)}</div>`;
    else if (r.stage === "timeout") head = `<div class="notice bad">${esc(r.error)}</div>`;
    else if (r.ok) head = `<div class="notice good"><b>All ${r.tests.length} ${c.kind === "env" ? "checks" : "tests"} pass.</b> ${c.record.xp ? `You earned ${c.record.xp} XP for this challenge${c.record.flawless ? ", including the first-try bonus" : ""}.` : ""} Read the worked solution below and compare it with yours.</div>`;
    else head = `<div class="notice"><b>${passed} of ${r.tests.length} ${c.kind === "env" ? "checks" : "tests"} pass.</b> ${c.kind === "env" ? "Install what is missing, open a new terminal, restart the game and check again." : "Start with the first red one."}</div>`;
    const list = r.tests.map((t) => `<li class="${t.ok ? "ok" : "no"}">${t.ok ? "✔" : "✘"} ${inline(t.doc)}${t.message ? `<pre>${esc(t.message)}</pre>` : ""}</li>`).join("");
    const out = r.output ? `<details class="box" open><summary>What your code printed</summary><pre class="term out">${esc(r.output)}</pre></details>` : "";
    return `<div class="results">${head}<ul class="tests">${list}</ul>${out}</div>`;
  }

  function paneChallenge(el, c) {
    const rec = c.record;
    const open = Boolean(c.explain);
    const max = c.kind === "env" ? S.rules.env : S.rules.challenge;
    const worth = rec.passed ? `${rec.xp} XP earned` : rec.revealed ? `worth ${Math.round((max * S.rules.revealedMax) / 100)} XP now (solution opened)` : `worth ${max - S.rules.hintCost * rec.hints} XP${c.kind !== "env" && rec.runs === 0 && rec.hints === 0 ? `, +${S.rules.flawlessBonus} if the first run passes` : ""}`;
    const hints = c.hints.map((h, k) => `<div class="hint"><b>Hint ${k + 1}.</b> ${inline(h)}</div>`).join("");
    const moreHints = c.hints.length < c.hintCount ? `<button class="btn sm" id="hint">Show hint ${c.hints.length + 1} of ${c.hintCount}${rec.passed ? "" : ` (−${S.rules.hintCost} XP)`}</button>` : "";
    const reveal = open ? "" : `<button class="btn sm ghost" id="reveal">Show me the solution</button>`;
    const left = `<div><div class="panel"><div class="muted small" style="display:flex;justify-content:space-between"><span><span class="chip ${c.kind}">${KIND[c.kind]}</span></span><span>${worth}</span></div><h2 style="margin-top:6px">${esc(c.title)}</h2>${md(c.brief)}
      ${hints}<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px">${moreHints}${reveal}</div>
      ${open || c.kind === "env" ? "" : `<p class="small muted" style="margin:10px 0 0">Stuck is normal. The solution is always available with a full explanation. If you open it before passing, type it out yourself and run it: the challenge is then worth ${Math.round((max * S.rules.revealedMax) / 100)} XP.</p>`}</div>
      ${c.tests ? `<details class="box"><summary>Read the test code</summary><pre class="term out">${esc(c.tests)}</pre></details>` : ""}</div>`;

    const right = c.kind === "env"
      ? `<div><div class="panel"><p class="muted" style="margin-top:0">The game looks for each tool on your PATH and asks it for its version.</p><button class="btn primary" id="run">Check my toolbox</button></div><div id="res">${resultsHtml(c)}</div></div>`
      : `<div><div id="disk"></div><div class="filebar"><span title="Edit here or in your own editor: this is a real file">${esc(c.file)}</span><span>${c.kind === "rust" ? "rustc --test" : "python3"}</span></div>
        <div class="editor"><div class="gutter" id="gutter">1</div><textarea id="code" spellcheck="false" autocapitalize="off" autocomplete="off"></textarea></div>
        <div class="runbar"><button class="btn primary" id="run">▶ Run tests</button><span class="small muted"><kbd>Ctrl</kbd> + <kbd>Enter</kbd></span><span class="sp"></span><span class="small muted">${rec.runs} run${rec.runs === 1 ? "" : "s"}</span><button class="btn sm ghost" id="reload" title="Load the file again after editing it in VS Code">Reload from disk</button><button class="btn sm ghost danger" id="reset">Reset to starter</button></div>
        <div id="res">${resultsHtml(c)}</div></div>`;

    const labBox = !c.lab ? "" : rec.passed ? '<div id="lab"></div>' : `<div class="panel lab locked"><div class="lab-head"><span class="lab-ico">${ICON[c.lab.instrument === "mic" ? "mic" : "camera"]}</span><div><div class="kick">Live lab · bonus ${S.rules.lab} XP</div><h2>${esc(c.lab.title)}</h2></div></div><p class="muted" style="margin:0">Opens when the tests pass. The game then runs this same file on your ${c.lab.instrument === "mic" ? "microphone" : "camera"}.</p></div>`;
    el.innerHTML = `<div class="work">${left}${right}</div>${labBox}${open ? solutionHtml(c) : ""}${rec.passed ? `<p style="text-align:right;margin-top:16px"><button class="btn primary" id="onward">Continue →</button></p>` : ""}`;

    const ta = $("#code", el);
    if (ta) {
      const gutter = $("#gutter", el);
      const lines = () => { gutter.textContent = Array.from({ length: ta.value.split("\n").length }, (_, k) => k + 1).join("\n"); gutter.scrollTop = ta.scrollTop; };
      ta.value = c.code;
      lines();
      ta.oninput = () => { c.code = ta.value; lines(); clearTimeout(saveTimer); saveTimer = setTimeout(() => saveCode(c), 1200); };
      ta.onscroll = () => (gutter.scrollTop = ta.scrollTop);
      ta.onkeydown = (e) => {
        if (e.key === "Tab" && !e.shiftKey && !e.ctrlKey && !e.metaKey) { e.preventDefault(); document.execCommand("insertText", false, "    "); }
        else if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); doRun(c); }
        else if (e.key === "Enter") {
          const before = ta.value.slice(0, ta.selectionStart);
          const line = before.slice(before.lastIndexOf("\n") + 1);
          const indent = line.match(/^\s*/)[0] + (/[{:(\[]\s*$/.test(line) ? "    " : "");
          if (indent) { e.preventDefault(); document.execCommand("insertText", false, "\n" + indent); }
        }
      };
      $("#reload", el).onclick = async () => { const d = await api("/code/load", { lesson: id, ch: c.id }); c.code = synced[c.id] = d.code; pane(); };
      $("#reset", el).onclick = async () => { if (!confirm("Replace your code with the starter? Your current code will be lost.")) return; const d = await api("/code/reset", { lesson: id, ch: c.id }); c.code = synced[c.id] = d.code; pane(); };
    }
    $("#run", el).onclick = () => doRun(c);
    const hb = $("#hint", el);
    if (hb) hb.onclick = async () => { const d = await api("/hint", { lesson: id, ch: c.id }); c.hints = d.hints; c.record = d.record; pane(); };
    const rb = $("#reveal", el);
    if (rb) rb.onclick = async () => {
      if (!rec.passed && !confirm(`Open the worked solution?\n\nThat is a fine way to learn. The challenge will then be worth ${Math.round((max * S.rules.revealedMax) / 100)} XP instead of ${max}, and you still need to type it in and make the tests pass.`)) return;
      const d = await api("/reveal", { lesson: id, ch: c.id });
      Object.assign(c, { solution: d.solution, explain: d.explain, record: d.record });
      frame();
      $(".solution", view)?.scrollIntoView({ behavior: "smooth" });
    };
    const on = $("#onward", el);
    if (on) on.onclick = () => go(tabs[tabs.indexOf(c.id) + 1]);
    const labEl = $("#lab", el);
    if (labEl) stopLab = mountLab(labEl, { lessonId: id, challenge: c, api, md, esc, icon: ICON[c.lab.instrument === "mic" ? "mic" : "camera"], xp: S.rules.lab, onPassed: () => {} });
  }

  async function saveCode(c) {
    clearTimeout(saveTimer);
    if (!c.file || c.code === synced[c.id]) return;
    const code = c.code;
    try { await api("/code/save", { lesson: id, ch: c.id, code }); synced[c.id] = code; } catch {}
  }

  async function doRun(c) {
    if (run[c.id]?.busy) return;
    clearTimeout(saveTimer);
    run[c.id] = { busy: true };
    const res = $("#res", view); if (res) res.innerHTML = resultsHtml(c);
    const btn = $("#run", view); if (btn) btn.disabled = true;
    const was = c.record.passed;
    try {
      const d = await api("/run", { lesson: id, ch: c.id, code: c.file ? c.code : undefined });
      synced[c.id] = c.code;
      c.record = d.record;
      if (d.explain) { c.solution = d.solution; c.explain = d.explain; }
      run[c.id] = { busy: false, result: d.result };
      if (!was && d.record.passed) { frame(); $("#res", view)?.scrollIntoView({ behavior: "smooth", block: "nearest" }); return; }
    } catch { run[c.id] = { busy: false }; }
    if (tab === c.id) pane();
  }

  // The file on disk is the source of truth, so pick up edits made in another editor.
  async function onFocus() {
    const c = L.challenges.find((x) => x.id === tab);
    if (!c || !c.file) return;
    let d; try { d = await api("/code/load", { lesson: id, ch: c.id }); } catch { return; }
    if (d.code === synced[c.id] || d.code === c.code) { synced[c.id] = d.code; return; }
    if (c.code === synced[c.id]) { c.code = synced[c.id] = d.code; const ta = $("#code", view); if (ta) { ta.value = d.code; ta.dispatchEvent(new Event("scroll")); pane(); } return; }
    const box = $("#disk", view);
    if (box) {
      box.innerHTML = `<div class="notice">This file changed on disk while you also have unsaved edits here. <button class="btn sm" id="takeDisk">Use the version on disk</button> <button class="btn sm ghost" id="keepMine">Keep what is here</button></div>`;
      $("#takeDisk", box).onclick = () => { c.code = synced[c.id] = d.code; pane(); };
      $("#keepMine", box).onclick = () => { synced[c.id] = d.code; box.innerHTML = ""; saveCode(c); };
    }
  }
  window.addEventListener("focus", onFocus);

  // --- exam
  function paneExam(el) {
    const e = L.examRecord;
    const perQ = S.rules.examPerQuestion;
    el.innerHTML = `<div class="quiz"><div class="panel"><h2>Lesson ${L.n} exam</h2>
      <p>${L.exam.length} questions. You see the right answer and the reason straight after each one.</p>
      <ul><li>${perQ} XP per correct answer at the <b>first attempt</b>.</li><li>Retakes are free and earn up to ${Math.round(S.rules.retakeFactor * 100)}% of the points, so a retake can only help.</li><li>${Math.round(S.rules.clearExam * 100)}% or more clears the exam.</li></ul>
      ${e ? `<p class="notice ${examOk() ? "good" : ""}">First attempt ${e.first} of ${e.total} · best ${e.best} of ${e.total} · ${e.attempts} attempt${e.attempts === 1 ? "" : "s"}</p>` : ""}
      <button class="btn primary" id="start">${e ? "Take it again" : "Start the exam"}</button></div></div>`;
    $("#start", el).onclick = () => startExam(el);
  }

  function startExam(el) {
    stopQuiz();
    stopQuiz = runQuiz(el, {
      questions: L.exam, title: `Lesson ${L.n} exam`,
      onDone: async (picks) => {
        const d = await api("/exam", { lesson: id, choices: picks.map((p) => (p === null ? -1 : p)) });
        L.examRecord = d.record;
        const pass = d.correct / d.total >= S.rules.clearExam;
        return { headline: d.correct === d.total ? "Perfect." : pass ? "Exam cleared." : "Not there yet.", sub: pass ? "Read the review below, especially any you got wrong, then open the debrief." : "Go through the review below, then take it again. Retakes can only add points." };
      },
      again: () => startExam(el),
      back: { label: "Debrief →", go: () => go("debrief") },
    });
  }

  // --- debrief: every solution and every answer, in one place
  function paneDebrief(el) {
    const s = status();
    const chs = L.challenges.map((c, k) => `<h2 style="margin:22px 0 0">Challenge ${k + 1}: ${esc(c.title)} <span class="chip ${c.kind}">${KIND[c.kind]}</span></h2>${c.explain ? solutionHtml(c) : `<div class="panel" style="margin-top:10px"><p class="muted" style="margin-top:0">The worked solution opens when you pass the challenge, or when you ask for it.</p><button class="btn sm" data-goto="${c.id}">Go to the challenge</button></div>`}`).join("");
    const exam = L.examRecord
      ? L.exam.map((q, k) => `<div class="qcard"><div class="qn"><span>Question ${k + 1}</span><span>${L.examRecord.lastWrong?.includes(k) ? '<span style="color:var(--bad)">missed last time</span>' : ""}</span></div><div class="qt">${md(q.q)}</div>${q.options.map((o, j) => `<div class="opt ${j === q.answer ? "right" : ""}"><span class="k">${"ABCD"[j]}</span>${md(o)}</div>`).join("")}<div class="why">${md(q.explain)}</div></div>`).join("")
      : `<div class="panel"><p class="muted" style="margin-top:0">The answers and explanations appear here after your first attempt.</p><button class="btn sm" data-goto="exam">Go to the exam</button></div>`;
    const nextL = L.next && allLessons().find((l) => l.id === L.next);
    const onward = s.cleared
      ? `<div class="hero" style="margin-top:22px">${art("done")}<div class="grow"><div class="kick">Lesson cleared · ${s.xp} of ${s.max} XP</div><h1>${stars(s.stars)}</h1><div class="muted">${s.stars < 3 ? "Three stars need 90% of the points." : "Full marks."} Now tell your teacher how the predictions went, as the lesson asks.</div></div>${nextL ? `<a class="btn primary" href="#/lesson/${nextL.id}">Lesson ${nextL.n}: ${esc(nextL.title)} →</a>` : '<a class="btn primary" href="#/">Back to the map</a>'}</div>`
      : `<div class="notice" style="margin-top:22px">To clear this lesson and unlock the next: pass every code challenge and score ${Math.round(S.rules.clearExam * 100)}% or more on the exam.</div>`;
    el.innerHTML = `<p class="muted">Everything this mission asked of you, with the reference answer and the reasoning. Compare each with what you wrote.</p>${chs}<h2 style="margin:26px 0 12px">Exam answers</h2><div class="quiz review" style="max-width:none">${exam}</div>${onward}`;
    $$("[data-goto]", el).forEach((b) => (b.onclick = () => go(b.dataset.goto)));
  }

  cleanup = () => { stopQuiz(); stopLab(); window.removeEventListener("focus", onFocus); const c = L.challenges.find((x) => x.id === tab); if (c) saveCode(c); };
  frame();
}

// ---------- week boss

async function viewBoss(weekN) {
  const w = S.weeks.find((x) => x.n === Number(weekN));
  if (!w) return (view.innerHTML = '<p class="loading">No such week.</p>');
  const start = async () => {
    cleanup();
    const d = await api("/boss/" + w.n);
    const questions = d.questions.map((q) => ({ ...q, tag: `from lesson ${q.lessonN}` }));
    cleanup = runQuiz(view, {
      questions, title: `Week ${w.n} boss: ${w.title}`,
      onDone: async (picks) => {
        const r = await api("/boss/" + w.n, { answers: questions.map((q, k) => ({ key: q.key, choice: picks[k] })) });
        const pct = r.correct / r.total;
        return { headline: pct >= 0.8 ? "Boss beaten." : "The boss is still standing.", sub: pct >= 0.8 ? "80% or more: that week is solid." : "80% beats it. The review below shows which lessons to revisit; the questions change each time." };
      },
      again: start, back: { label: "Back to the map", go: () => (location.hash = "#/") },
    });
  };
  const b = w.boss;
  view.innerHTML = `<div class="quiz"><div class="panel"><div class="lhead" style="margin:0"><div><div class="kick">Week ${w.n} boss</div><h1 style="margin:4px 0 8px">${ICON.skull} ${esc(w.title)}</h1></div></div>
    <p>Up to ${S.rules.bossSize} questions drawn from this week's exams, with a few from earlier weeks mixed in, in a new order with the options shuffled. Coming back to an idea after a gap is what makes it stay.</p>
    <ul><li>${S.rules.bossPerQuestion} XP per correct answer; your best run counts.</li><li>80% or more beats the boss.</li></ul>
    ${b.attempts ? `<p class="notice ${b.beaten ? "good" : ""}">Best so far: ${b.best} of ${b.total} in ${b.attempts} attempt${b.attempts === 1 ? "" : "s"}.</p>` : ""}
    <button class="btn primary" id="fight">${b.attempts ? "Fight again" : "Fight"}</button> <a class="btn" href="#/">Back</a></div></div>`;
  $("#fight").onclick = start;
}

// ---------- certification arena

function viewCert() {
  const c = S.cert;
  const cards = c.domains.map((d) => `<div class="domcard"><div class="muted small">Domain ${d.domain} · ${d.weight}% of the exam</div><h3>${esc(d.name)}</h3><div class="pct">${d.pct}%</div><div class="meter"><i style="width:${d.pct}%"></i></div><div class="small muted">${d.right} of ${d.total} answered correctly at least once · ${d.total - d.seen} not seen yet</div><button class="btn sm" data-practice="${d.domain}">Practise 10 questions</button></div>`).join("");
  const mocks = c.mocks.length
    ? `<table class="t"><tr><th>When</th><th>Score</th><th>Time</th><th>By domain</th></tr>${[...c.mocks].reverse().map((m) => `<tr><td>${new Date(m.at).toLocaleString()}</td><td style="color:${m.pct >= S.rules.readyPct ? "var(--ok)" : "var(--bad)"}"><b>${m.pct}%</b> (${m.correct}/${m.total})</td><td>${fmtTime(m.seconds)}</td><td class="small muted">${Object.entries(m.byDomain).map(([k, v]) => `D${k} ${v.correct}/${v.total}`).join(" · ")}</td></tr>`).join("")}</table>`
    : '<p class="muted">No mock exams yet.</p>';
  view.innerHTML = `<div class="lhead"><div><div class="kick">AWS Certified AI Practitioner · AIF-C01</div><h1>Certification arena</h1><div class="muted">Practice questions for the exam in your plan (sit it by Sat Jan 9). Learn the theory on your Udemy course; use this to find out what has not stuck. Every question is explained.</div></div>
    <div class="lscore"><div class="big">${c.xp} <span class="muted small">XP here</span></div><div class="small muted">${c.right} of ${c.total} questions mastered</div></div></div>
    ${c.total ? "" : '<div class="notice">The question bank is empty. Add content/cert/d1.json to d5.json and restart.</div>'}
    <div class="domcards">${cards}<div class="domcard"><div class="muted small">All domains</div><h3>Mixed practice</h3><p class="small muted" style="margin:0">Ten questions across every domain: unseen ones first, then the ones you last got wrong.</p><span style="flex:1"></span><button class="btn sm" data-practice="0">Practise 10 mixed</button></div></div>
    ${(c.study || []).length ? `<h2 style="font-size:18px;margin:4px 0 0">Study guides</h2><div class="muted small">Which Udemy sections cover each exam topic, and what to read on top of them.</div><div class="domcards">${c.study.map((g) => `<a class="domcard study" href="#/cert/study/${g.slug}"><div class="muted small">${esc(g.code)}</div><h3>${esc(g.name)}</h3><div class="small muted">${esc(g.course)}</div><span style="flex:1"></span><span class="btn sm">Open the study guide</span></a>`).join("")}</div>` : ""}
    <div class="grid2"><div class="panel"><h2 style="font-size:18px;margin-bottom:8px">Full mock exam</h2><p>${S.rules.mockSize} questions in the exam's domain proportions, ${S.rules.mockMinutes} minutes, no feedback until you submit. Then every answer is explained.</p>
      <p class="muted small">The real exam is scored from 100 to 1000 and passes at 700. Your plan's rule is stricter and simpler: book the exam once you have scored ${S.rules.readyPct}% or more twice. So far: <b style="color:${c.goodMocks >= 2 ? "var(--ok)" : "var(--gold)"}">${c.goodMocks} of 2</b>.</p>
      <button class="btn primary" id="mock" ${c.canMock ? "" : "disabled"}>Start a mock exam</button><h3 style="margin:22px 0 8px;font-size:15px">Your mock exams</h3>${mocks}</div>
      <aside class="panel"><h3 style="font-size:15px;margin-bottom:8px">The real thing</h3><p class="small muted">When you pass AIF-C01, record it here for the last badge.</p>${c.passedReal ? `<p class="notice good">${ICON.medal} Passed, recorded ${new Date(c.passedReal).toLocaleDateString()}.</p><button class="btn sm ghost" id="real" data-v="0">Undo</button>` : '<button class="btn sm" id="real" data-v="1">I passed the real exam</button>'}
      <h3 style="font-size:15px;margin:20px 0 8px">How points work here</h3><ul class="small muted" style="padding-left:18px;margin:0"><li>${S.rules.certPerQuestion} XP the first time you get each question right.</li><li>${S.rules.mockPerCorrect} XP per correct answer in your best mock.</li></ul></aside></div>`;

  const practise = async (domain) => {
    cleanup();
    const d = await api(`/cert/practice?domain=${domain}&n=10`);
    const name = domain ? c.domains.find((x) => x.domain === domain)?.name : "Mixed practice";
    const questions = d.questions.map((q) => ({ ...q, tag: `Domain ${q.domain}` }));
    cleanup = runQuiz(view, {
      questions, title: name,
      onDone: async (picks) => {
        const r = await api("/cert/practice", { answers: questions.map((q, k) => ({ id: q.id, choice: picks[k] })) });
        return { headline: "Round done.", sub: r.gained ? `New questions mastered: ${r.gained / S.rules.certPerQuestion}.` : "No new questions mastered this round. The ones you missed will come back first." };
      },
      again: () => practise(domain), back: { label: "Back to the arena", go: () => route() },
    });
  };
  const mock = async () => {
    if (!confirm(`Start a ${S.rules.mockMinutes}-minute mock exam with ${S.rules.mockSize} questions? Leaving the page abandons it.`)) return;
    cleanup();
    const d = await api("/cert/mock");
    const questions = d.questions.map((q) => ({ ...q, tag: `Domain ${q.domain}` }));
    cleanup = runQuiz(view, {
      questions, mode: "exam", minutes: d.minutes, title: "AIF-C01 mock exam",
      onDone: async (picks, seconds) => {
        const r = await api("/cert/mock", { seconds, answers: questions.map((q, k) => ({ id: q.id, choice: picks[k] })) });
        const m = r.mock;
        const rows = S.cert.domains.map((dm) => { const v = m.byDomain[dm.domain] || { correct: 0, total: 0 }; return `<tr><td>${esc(dm.name)}</td><td>${v.correct} / ${v.total}</td><td>${v.total ? Math.round((100 * v.correct) / v.total) : 0}%</td></tr>`; }).join("");
        return { headline: `${m.pct}%. ${m.pct >= S.rules.readyPct ? "That is exam-ready form." : m.pct >= 70 ? "Close to the pass line. Not yet at your 80% bar." : "Below the pass line for now."}`, sub: `Finished in ${fmtTime(seconds)}. Your weakest domain is where the next Udemy hour should go.`, extra: `<table class="t" style="max-width:520px;margin:14px auto 0">${rows}</table>` };
      },
      again: mock, back: { label: "Back to the arena", go: () => route() },
    });
  };
  $$("[data-practice]", view).forEach((b) => (b.onclick = () => practise(Number(b.dataset.practice))));
  $("#mock").onclick = mock;
  $("#real").onclick = async (e) => { await api("/cert/real", { passed: e.target.dataset.v === "1" }); route(); };
}

// ---------- certification study guide (course sections and extra reading per exam task)

async function viewStudy(slug) {
  const { guide: g } = await api(`/cert/study/${slug}`);
  const secs = Object.fromEntries(g.course.sections.map((s) => [s.n, s]));
  const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(text)}</a>`;
  const sec = (n) => { const s = secs[n]; return s ? `<li><b>Section ${s.n}</b> ${esc(s.title)}${s.lectures ? ` <span class="muted small">· ${s.lectures} lectures${s.length ? `, ${esc(s.length)}` : ""}</span>` : ""}</li>` : ""; };
  const task = (t) => `<div class="task"><div class="task-head"><span class="chip">Task ${esc(t.id)}</span><b>${esc(t.title)}</b></div>
      <p class="small muted">${esc(t.covers)}</p>
      <div class="cols"><div><h4>Watch on Udemy</h4>${t.sections.length ? `<ul>${t.sections.map(sec).join("")}</ul>` : '<p class="small muted">No section of the course is aimed at this task.</p>'}${t.note ? `<p class="small muted">${esc(t.note)}</p>` : ""}</div>
      <div><h4>Read as well</h4>${t.extra.length ? `<ul>${t.extra.map((x) => `<li>${link(x.url, x.title)}<br><span class="small muted">${esc(x.why)}</span></li>`).join("")}</ul>` : '<p class="small muted">The lecture titles cover what the guide names here.</p>'}</div></div></div>`;
  const doms = g.domains.map((d) => `<section class="panel study-dom"><div class="week-head"><span class="wn">Domain ${d.n}</span><h2>${esc(d.name)}</h2><span class="chip">${d.weight}% of the exam</span></div><div class="small muted">${link(d.guideUrl, "This domain in the official exam guide")}</div>${d.tasks.map(task).join("")}</section>`).join("");
  const used = new Set(g.domains.flatMap((d) => d.tasks.flatMap((t) => t.sections)));
  const all = g.course.sections.map((s) => `<tr><td>${s.n}</td><td>${esc(s.title)}</td><td class="muted small">${s.lectures || ""}</td><td class="muted small">${esc(s.length || "")}</td><td class="muted small">${used.has(s.n) ? "" : esc(s.role || "Not tied to an exam task")}</td></tr>`).join("");
  view.innerHTML = `<div class="lhead"><div><div class="kick">${esc(g.name)} · ${esc(g.code)}</div><h1>Study guide</h1><div class="muted">${esc(g.intro)}</div></div>
    <div class="lscore"><a class="btn sm" href="#/cert">Back to the arena</a></div></div>
    <div class="grid2"><div>${doms}</div><aside class="side">
      <div class="panel"><h3>The course</h3><p class="small">${link(g.course.url, g.course.title)}</p><p class="small muted">${esc(g.course.by)} · updated ${esc(g.course.updated)}</p></div>
      <div class="panel"><h3>The exam</h3><p class="small muted">${esc(g.exam)}</p><p class="small">${link(g.guideUrl, "Official exam guide")}</p>${(g.links || []).map((x) => `<p class="small">${link(x.url, x.title)}</p>`).join("")}</div>
      <div class="panel"><h3>Every section</h3><table class="t study-secs"><tr><th>#</th><th>Section</th><th></th><th></th><th></th></tr>${all}</table></div>
    </aside></div>`;
}

// ---------- badges and help

function viewBadges() {
  const b = S.badges;
  const card = (x) => `<div class="badge ${x.earnedAt ? "" : "off"}"><div class="ico">${ICON[x.icon]}</div><div><b>${esc(x.name)}</b><span>${esc(x.how)}</span>${x.earnedAt ? `<br><em>Earned ${new Date(x.earnedAt).toLocaleDateString()}</em>` : ""}</div></div>`;
  const ranks = S.ranks.map((r, i) => `<tr><td>${i === S.player.rankIndex ? "▶" : i < S.player.rankIndex ? "✔" : ""}</td><td><b style="color:${i <= S.player.rankIndex ? "var(--gold)" : "var(--dim)"}">${esc(r.name)}</b></td><td class="muted">${r.min.toLocaleString()} XP</td></tr>`).join("");
  view.innerHTML = `<div class="lhead"><div><div class="kick">Trophy room</div><h1>${S.player.badgeCount} of ${b.length} badges</h1></div></div>
    <div class="grid2"><div><div class="badges">${b.filter((x) => x.earnedAt).map(card).join("")}${b.filter((x) => !x.earnedAt).map(card).join("")}</div></div>
    <aside class="panel"><h3 style="font-size:15px;margin-bottom:8px">Ranks</h3><table class="t">${ranks}</table></aside></div>`;
}

function viewHelp() {
  const r = S.rules;
  view.innerHTML = `<div class="grid2"><div class="panel help">
    <h2>How a mission works</h2>
    <p>Each of the ${S.player.lessonCount} lessons is one mission, played in order. The lesson page opens from the mission (it lives in this repo under <code>course/lessons</code>), and you still do its predictions and build steps in your own editor, in <code>~/learnings/ai-course-projects</code>, outside this repo.</p>
    <ol><li><b>Study.</b> Work through the lesson. Mark it read for ${r.study} XP.</li>
    <li><b>Code challenge.</b> A fresh, small problem on the lesson's core idea, in Rust or Python. Your code is a real file under <code>workspace/</code>; write it in the game or in VS Code, then run the tests.</li>
    <li><b>Exam.</b> Five or six questions, each explained the moment you answer.</li>
    <li><b>Debrief.</b> The reference solution and the reasoning for everything, in one place.</li></ol>
    <p>A lesson is <b>cleared</b> when every challenge passes and the exam is at ${Math.round(r.clearExam * 100)}% or more. That unlocks the next one.</p>
    <h2>Points</h2>
    <ul><li>Code challenge: <b>${r.challenge} XP</b>, minus ${r.hintCost} per hint used. <b>+${r.flawlessBonus}</b> if your very first run passes with no hints.</li>
    <li>Opening the solution before you pass is allowed and encouraged when you are stuck. Type it in, make it pass, and the challenge is worth ${r.revealedMax} XP.</li>
    <li>Exam: <b>${r.examPerQuestion} XP</b> per correct answer at the first attempt. Retakes earn up to ${Math.round(r.retakeFactor * 100)}% and can only raise your score.</li>
    <li>Week boss: ${r.bossPerQuestion} XP per correct answer, best run counts.</li>
    <li>Certification: ${r.certPerQuestion} XP the first time you get a question right, ${r.mockPerCorrect} XP per correct answer in your best mock.</li>
    <li>Stars: one for clearing a lesson, two at 70% of its points, three at 90%.</li></ul>
    <h2>Live labs</h2>
    <p>From week 8 the projects use your microphone and camera: <b>Nod</b> is an agent you talk to, which waits for a thumbs-up before it changes anything, and <b>Mirror</b> is a small model that reads your posture from landmarks. Some of their challenges carry a live lab, marked ${ICON.camera} or ${ICON.mic}. Once the tests pass, the game runs the same file on frames from your own device and judges a few short steps ("stay silent", "hold a thumbs-up").</p>
    <ul><li>A lab is a bonus of <b>${r.lab} XP</b>. It is never needed to clear a lesson, because a camera can fail for reasons that are not your code.</li>
    <li>Open the game at <code>http://localhost</code> so the browser may use the devices, and allow them when it asks.</li>
    <li>Sound and video stay on this computer. Landmarks are worked out in the browser; the landmark model is downloaded once from Google's servers.</li>
    <li>Before the steps begin you see what your code says, live. Use that to tune a threshold.</li></ul>
    <h2>Working in your own editor</h2>
    <p>Open the <code>ai-engineer-game/workspace</code> folder in VS Code. Each challenge is a file such as <code>workspace/0003/c1.rs</code>. Save there, switch back to the game and it picks up the change; then press <b>Run tests</b>. From a terminal you can check content with <code>npm run verify</code>.</p>
    <h2>Rust and Python</h2>
    <p>Python challenges run with <code>python3</code>; Rust challenges are compiled with <code>rustc --test</code>. Both use only the standard library, so nothing needs installing beyond the toolbox of lesson 1. If Rust is missing, lesson 1's first challenge tells you how to add it.</p>
    </div>
    <aside><div class="panel"><h3 style="font-size:15px;margin-bottom:8px">Settings</h3>
      <label style="display:flex;gap:10px;align-items:flex-start"><input type="checkbox" id="roam" ${S.settings.freeRoam ? "checked" : ""}><span><b>Free roam</b><br><span class="small muted">Open every lesson and boss now, instead of one by one. Useful for lessons you already did before the game existed.</span></span></label>
      <hr style="border:0;border-top:1px solid var(--line);margin:16px 0">
      <button class="btn sm" id="reload">Reload missions from disk</button>
      <p class="small muted">After editing files under <code>content/</code>.</p>
      <button class="btn sm danger" id="reset">Reset all progress</button>
      <p class="small muted">Keeps a backup of the old save file in <code>save/</code>. Your code in <code>workspace/</code> is not touched.</p></div></aside></div>`;
  $("#roam").onchange = async (e) => { await api("/settings", { freeRoam: e.target.checked }); };
  $("#reload").onclick = async () => { await api("/reload", {}); toast("<b>Reloaded.</b>"); };
  $("#reset").onclick = async () => { if (prompt("This sets XP, stars and badges back to zero. Type RESET to confirm.") === "RESET") { await api("/reset", { confirm: "RESET" }); location.hash = "#/"; route(); } };
}

// ---------- router

async function route() {
  cleanup(); cleanup = () => {};
  const [, page = "", a, b] = location.hash.split("/");
  try {
    S = { ...(await api("/state")), };
    renderTop();
    if (page === "lesson" && a) await viewLesson(a, b);
    else if (page === "boss" && a) await viewBoss(a);
    else if (page === "cert" && a === "study" && b) await viewStudy(b);
    else if (page === "cert") viewCert();
    else if (page === "badges") viewBadges();
    else if (page === "help") viewHelp();
    else viewMap();
  } catch (e) {
    console.error(e);
    if (!view.innerHTML.trim() || $(".loading", view)) view.innerHTML = `<div class="panel"><h2>The game server is not answering</h2><p class="muted">Start it with <code>npm start</code> in the <code>ai-engineer-game</code> folder, then reload this page.</p></div>`;
  }
  window.scrollTo(0, 0);
}

window.addEventListener("hashchange", route);
route();

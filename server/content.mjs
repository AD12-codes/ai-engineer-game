// Loads the game's content from disk: the week map, one folder per lesson,
// and the certification question bank. See content/AUTHORING.md for the format.
import { readFileSync, readdirSync, existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
// The course lives in this repo under ./course. An older checkout kept it next door in ../ai-engineer.
const OWN_COURSE = path.join(ROOT, "course");
export const COURSE_DIR = path.resolve(
  process.env.AEG_COURSE_DIR || (existsSync(path.join(OWN_COURSE, "lessons")) ? OWN_COURSE : path.join(ROOT, "..", "ai-engineer")),
);
const CONTENT = path.join(ROOT, "content");
export const EXT = { python: "py", rust: "rs" };

const read = (p) => readFileSync(p, "utf8");
const readIf = (p) => (existsSync(p) ? read(p) : "");

function lessonFiles() {
  const dir = path.join(COURSE_DIR, "lessons");
  const map = {};
  if (!existsSync(dir)) return map;
  for (const f of readdirSync(dir)) {
    const m = f.match(/^(\d{4})-.*\.html$/);
    if (!m) continue;
    const html = read(path.join(dir, f));
    const title = (html.match(/<h1>([\s\S]*?)<\/h1>/) || [, ""])[1].replace(/<[^>]+>/g, "").trim();
    const kicker = (html.match(/class="kicker">([\s\S]*?)<\/div>/) || [, ""])[1].replace(/<[^>]+>/g, "").trim();
    map[m[1]] = { file: f, title, kicker };
  }
  return map;
}

export function loadLesson(id) {
  const dir = path.join(CONTENT, "lessons", id);
  const metaPath = path.join(dir, "lesson.json");
  if (!existsSync(metaPath)) return null;
  const meta = JSON.parse(read(metaPath));
  const challenges = (meta.challenges || []).map((c) => {
    const ext = EXT[c.kind];
    const f = (part, e) => readIf(path.join(dir, `${c.id}.${part}.${e}`));
    return {
      ...c,
      hints: c.hints || [],
      brief: f("brief", "md"),
      explain: f("explain", "md"),
      starter: ext ? f("starter", ext) : "",
      solution: ext ? f("solution", ext) : "",
      tests: ext ? f("tests", ext) : "",
    };
  });
  return { ...meta, id, challenges, exam: meta.exam || [] };
}

export function loadAll() {
  const programme = JSON.parse(read(path.join(CONTENT, "programme.json")));
  const files = lessonFiles();
  const lessons = {};
  const order = [];
  for (const week of programme.weeks) {
    for (const id of week.lessons) {
      const content = loadLesson(id);
      const src = files[id] || { file: null, title: "", kicker: "" };
      lessons[id] = {
        id,
        week: week.n,
        n: Number(id),
        file: src.file,
        title: src.title || content?.title || `Lesson ${Number(id)}`,
        kicker: src.kicker,
        ready: Boolean(content),
        summary: content?.summary || "",
        concepts: content?.concepts || [],
        challenges: content?.challenges || [],
        exam: content?.exam || [],
      };
      order.push(id);
    }
  }

  const cert = { domains: [], byId: {} };
  const certDir = path.join(CONTENT, "cert");
  if (existsSync(certDir)) {
    for (const f of readdirSync(certDir).filter((f) => /^d\d+\.json$/.test(f)).sort()) {
      const d = JSON.parse(read(path.join(certDir, f)));
      d.questions.forEach((q) => { q.domain = d.domain; cert.byId[q.id] = q; });
      cert.domains.push(d);
    }
  }
  // Study guides: one file per exam, mapping each exam-guide task to course sections and extra reading.
  cert.study = [];
  const studyDir = path.join(certDir, "study");
  if (existsSync(studyDir)) {
    for (const f of readdirSync(studyDir).filter((f) => f.endsWith(".json")).sort()) cert.study.push(JSON.parse(read(path.join(studyDir, f))));
  }
  return { programme, lessons, order, cert };
}

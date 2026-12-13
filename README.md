# AI Engineer: the game

A local game over the 13-week course in `../ai-engineer`. The course is not changed: the game reads its lessons and adds a mission to each one.

```
cd ~/learnings/ai-engineer-game
npm start
```

Then open http://localhost:4173. Nothing to install: it needs Node 20+, `python3`, and (from lesson 1 on) Rust.

## What a mission is

1. **Study**: the lesson itself, shown inside the game.
2. **Code challenge**: one or two small problems on the lesson's core idea, in Rust or Python, graded by real tests. Your code is a real file under `workspace/NNNN/`, so you can write it in the game or in VS Code.
3. **Exam**: five or six questions, each explained as soon as you answer.
4. **Debrief**: the reference solution and the reasoning for everything.

Clear a lesson (all challenges pass, 60% on the exam) to unlock the next. Each week ends with a boss that mixes that week's questions with earlier ones. The Certification tab has 130 practice questions for AWS AIF-C01 by exam domain, and a timed 65-question mock exam.

Points, stars, ranks and badges are explained under "How it works" in the game.

## Where things are

| Path | What |
|---|---|
| `server/` | the game server, test runners and scoring rules (no dependencies) |
| `public/` | the page you play in |
| `content/lessons/NNNN/` | each mission: brief, starter, tests, solution, explanation, exam |
| `content/cert/` | the certification question bank |
| `content/AUTHORING.md` | how missions are written |
| `workspace/` | your code, one folder per lesson |
| `save/progress.json` | your progress |

`npm run verify` runs every reference solution against its tests and checks every question.

Settings: `PORT=4174 npm start` for another port; `AEG_COURSE_DIR=/path/to/ai-engineer` if the course moves.

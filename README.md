# AI Engineer: the game

A local game over the 13-week AI engineer course, which lives in this repo under `course/`. The game reads its lessons and adds a mission to each one.

The course is the **AWS track**: the projects are written in Python and Rust and call AWS for the AI work (Amazon Bedrock for models, embeddings, rerank, Knowledge Bases and Guardrails, S3 and S3 Vectors for storage, Transcribe and Polly for voice, CloudWatch for traces), in `us-east-1`. Lessons 1 to 41 keep their numbers; six AWS lessons, numbered 42 to 47, sit inside the weeks where they belong.

```
cd ~/learnings/ai-engineer-game
npm start
```

Then open http://localhost:4173. Nothing to install: it needs Node 20+, `python3`, and (from lesson 1 on) Rust. Use the `localhost` address, not an IP address, or the browser will not let the live labs use your camera and microphone.

## What a mission is

1. **Study**: the lesson itself, shown inside the game.
2. **Code challenge**: one or two small problems on the lesson's core idea, in Rust or Python, graded by real tests. Your code is a real file under `workspace/NNNN/`, so you can write it in the game or in VS Code.
3. **Exam**: five or six questions, each explained as soon as you answer.
4. **Debrief**: the reference solution and the reasoning for everything.

From week 8 the projects are **Nod** (an agent you talk to, which waits for a thumbs-up before it changes anything) and **Mirror** (a small model that reads your posture from webcam landmarks). Some of their challenges carry a **live lab**: once the tests pass, the game runs the same file on frames from your own microphone or camera and judges a few short steps, such as "stay silent" or "hold a thumbs-up". A lab is a 40 XP bonus and never blocks a lesson. Sound and video stay on this computer; the landmark model is downloaded once from Google's servers.

Clear a lesson (all challenges pass, 60% on the exam) to unlock the next. Each week ends with a boss that mixes that week's questions with earlier ones. The Certification tab has 130 practice questions for AWS AIF-C01 by exam domain, and a timed 65-question mock exam. It also has a study guide for AIF-C01 and for AIP-C01 (Generative AI Developer - Professional): for each task in the official exam guide, the Udemy sections that cover it and what to read on top.

Points, stars, ranks and badges are explained under "How it works" in the game.

## Where things are

| Path | What |
|---|---|
| `server/` | the game server, test runners, the live lab runner (`lab.mjs`, `lab_py.py`) and scoring rules (no dependencies) |
| `public/` | the page you play in; `lab.js` captures the camera and microphone |
| `course/` | the course itself: `index.html`, `lessons/NNNN-*.html`, `reference/` |
| `content/programme.json` | which lessons are in which week, in the order they are played |
| `content/lessons/NNNN/` | each mission: brief, starter, tests, solution, explanation, exam |
| `content/cert/` | the certification question bank |
| `content/cert/study/` | one study guide per exam: exam-guide tasks mapped to Udemy sections and extra reading |
| `content/AUTHORING.md` | how missions and live labs are written |
| `workspace/` | your code, one folder per lesson |
| `save/progress.json` | your progress |

`npm run verify` runs every reference solution against its tests and checks every question.

Settings: `PORT=4174 npm start` for another port; `AEG_COURSE_DIR=/path/to/course` to read the lessons from somewhere other than `./course`.

## Put it on a server (Dokploy)

The game runs the code it is sent, so a deployed copy is for **one person behind a password**. It is not safe to open to strangers.

1. Commit and push. This one repo holds everything the image needs, the course pages included.
2. In Dokploy, create an Application from the repo with build type **Dockerfile** (path `Dockerfile`, context `.`).
3. Under **Environment**, set `AEG_PASSWORD` (12 characters or more) and `AEG_PUBLIC_HOST` (the domain, without `https://`).
4. Under **Advanced, Volumes**, add a **Volume Mount** (not a bind mount) with mount path `/data`. Progress and your challenge code live there; without it they are lost on every deploy.
5. Under **Domains**, add the domain with container port `4173` and HTTPS on. Camera and microphone labs only work over HTTPS.
6. Deploy. The build runs every mission's solution, so a broken toolchain fails the build. The first build takes a few minutes because it installs Rust.

After the course changes, commit and push, and deploy again.

To carry over local progress, copy `save/progress.json` and the `workspace/` folder into the container's `/data/save/` and `/data/workspace/` with `docker cp`, then restart it.

Settings the server reads: `AEG_PASSWORD` (turns sign-in on), `AEG_PUBLIC_HOST` (the name it answers to; also makes the session cookie HTTPS-only), `AEG_HOST` (address to listen on; the image sets `0.0.0.0`, and the server refuses to start that way without a password).

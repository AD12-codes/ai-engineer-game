// Live labs: capture frames from the camera or microphone in the browser and
// send them to the game server, which runs the learner's own challenge file on
// them (server/lab.mjs). Nothing leaves this computer except the one-time
// download of the landmark model.

const MP_VERSION = "1.4.0";
const MP = `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${MP_VERSION}`;
const MODELS = {
  hand: "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
  face: "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
  pose: "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",
};
const CAMERA_FPS = 10;
const GET_READY_S = 3;

const r4 = (n) => Math.round(n * 1e4) / 1e4;
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function why(e) {
  if (e?.name === "NotAllowedError") return "The browser was not allowed to use it. Click the camera or microphone icon in the address bar, allow it for localhost, then start again.";
  if (e?.name === "NotFoundError" || e?.name === "OverconstrainedError") return "No camera or microphone was found. Plug one in, or check that Windows lets the browser use it (Settings, Privacy and security).";
  if (e?.name === "NotReadableError") return "Another program is using it (a video call, perhaps). Close that and start again.";
  return String(e?.message || e);
}

// ---------- camera instruments (hand, face, pose)

async function openCamera(kind, stage, onFrame, clock) {
  const stream = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" }, audio: false });
  const video = stage.querySelector("video");
  const canvas = stage.querySelector("canvas");
  video.srcObject = stream;
  await video.play();

  let landmarker;
  try {
    const V = await import(`${MP}/vision_bundle.mjs`);
    const files = await V.FilesetResolver.forVisionTasks(`${MP}/wasm`);
    const Task = { hand: V.HandLandmarker, face: V.FaceLandmarker, pose: V.PoseLandmarker }[kind];
    const extra = { hand: { numHands: 1 }, face: { numFaces: 1, outputFaceBlendshapes: true }, pose: { numPoses: 1 } }[kind];
    const make = (delegate) => Task.createFromOptions(files, { baseOptions: { modelAssetPath: MODELS[kind], delegate }, runningMode: "VIDEO", ...extra });
    try { landmarker = await make("GPU"); } catch { landmarker = await make("CPU"); }
  } catch (e) {
    stream.getTracks().forEach((t) => t.stop());
    throw new Error(`The landmark model could not be loaded (${e?.message || e}). It is downloaded from the internet the first time, so check your connection.`);
  }

  const ctx = canvas.getContext("2d");
  const point = (p, withVis) => (withVis ? [r4(p.x), r4(p.y), r4(p.z), r4(p.visibility ?? 0)] : [r4(p.x), r4(p.y), r4(p.z)]);
  let lastTime = -1;

  function read() {
    if (video.readyState < 2 || video.currentTime === lastTime) return;
    lastTime = video.currentTime;
    let res;
    try { res = landmarker.detectForVideo(video, performance.now()); } catch { return; }
    const t = r4(clock());
    let frame, sets;
    if (kind === "hand") {
      sets = res.landmarks || [];
      const sides = res.handedness || res.handednesses || [];
      frame = { t, hands: sets.map((lm, i) => ({ handedness: sides[i]?.[0]?.categoryName || "Unknown", landmarks: lm.map((p) => point(p)) })) };
    } else if (kind === "face") {
      sets = res.faceLandmarks || [];
      frame = { t, faces: sets.map((lm, i) => ({ landmarks: lm.map((p) => point(p)), blendshapes: Object.fromEntries((res.faceBlendshapes?.[i]?.categories || []).map((c) => [c.categoryName, r4(c.score)])) })) };
    } else {
      sets = res.landmarks || [];
      frame = { t, poses: sets.map((lm) => ({ landmarks: lm.map((p) => point(p, true)) })) };
    }
    if (canvas.width !== video.videoWidth) { canvas.width = video.videoWidth; canvas.height = video.videoHeight; }
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = css("--pink") || "#f95d9b";
    const size = kind === "face" ? 1.2 : 4;
    for (const lm of sets) for (const p of lm) { ctx.beginPath(); ctx.arc(p.x * canvas.width, p.y * canvas.height, size, 0, 6.3); ctx.fill(); }
    onFrame(frame, sets.length ? `${sets.length} ${kind} in view` : `no ${kind} in view`);
  }

  // One read at a time, with a pause after each, so a slow machine still has time to draw and count down.
  let timer = null, stopped = false;
  const loop = () => {
    const began = performance.now();
    read();
    if (!stopped) timer = setTimeout(loop, Math.max(40, 1000 / CAMERA_FPS - (performance.now() - began)));
  };
  loop();
  return () => { stopped = true; clearTimeout(timer); stream.getTracks().forEach((t) => t.stop()); video.srcObject = null; try { landmarker.close(); } catch {} };
}

// ---------- microphone instrument: 16 kHz mono, 20 ms frames of 320 int16 samples

const WORKLET = `
class Frames extends AudioWorkletProcessor {
  constructor() { super(); this.step = sampleRate / 16000; this.pos = 0; this.prev = 0; this.out = new Int16Array(320); this.n = 0; }
  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    // linear resampling to 16 kHz; a no-op when the context already runs at 16 kHz
    for (let i = 0; i < ch.length; i++) {
      const cur = ch[i];
      while (this.pos < 1) {
        const v = this.prev + (cur - this.prev) * this.pos;
        this.out[this.n++] = Math.max(-32768, Math.min(32767, Math.round(v * 32767)));
        if (this.n === 320) { this.port.postMessage(this.out.slice()); this.n = 0; }
        this.pos += this.step;
      }
      this.pos -= 1;
      this.prev = cur;
    }
    return true;
  }
}
registerProcessor("aeg-frames", Frames);`;

async function openMic(stage, onFrame, clock) {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true }, video: false });
  let ctx;
  try { ctx = new AudioContext({ sampleRate: 16000 }); } catch { ctx = new AudioContext(); }
  const url = URL.createObjectURL(new Blob([WORKLET], { type: "text/javascript" }));
  let node, src;
  try {
    await ctx.audioWorklet.addModule(url);
    src = ctx.createMediaStreamSource(stream);
    node = new AudioWorkletNode(ctx, "aeg-frames", { numberOfInputs: 1, numberOfOutputs: 0, channelCount: 1 });
    src.connect(node);
  } catch (e) {
    // Firefox refuses a stream whose rate differs from the context: use the default rate and resample in the worklet.
    await ctx.close().catch(() => {});
    ctx = new AudioContext();
    await ctx.audioWorklet.addModule(url);
    src = ctx.createMediaStreamSource(stream);
    node = new AudioWorkletNode(ctx, "aeg-frames", { numberOfInputs: 1, numberOfOutputs: 0, channelCount: 1 });
    src.connect(node);
  } finally { URL.revokeObjectURL(url); }
  if (ctx.state === "suspended") await ctx.resume();

  const canvas = stage.querySelector("canvas");
  canvas.width = 640; canvas.height = 160;
  const g = canvas.getContext("2d");
  const levels = [];
  node.port.onmessage = (e) => {
    const samples = Array.from(e.data);
    let sum = 0;
    for (const s of samples) sum += s * s;
    const level = Math.round(Math.sqrt(sum / samples.length));
    levels.push(level); if (levels.length > 160) levels.shift();
    g.clearRect(0, 0, canvas.width, canvas.height);
    g.fillStyle = css("--lavender") || "#c6b8ff";
    levels.forEach((v, i) => { const h = Math.min(canvas.height, (Math.log10(v + 1) / 4.5) * canvas.height); g.fillRect(i * 4, canvas.height - h, 3, h); });
    onFrame({ t: r4(clock()), samples }, `level ${level}`);
  };
  return () => { node.port.onmessage = null; try { src.disconnect(); } catch {} stream.getTracks().forEach((t) => t.stop()); ctx.close().catch(() => {}); };
}

// ---------- the lab panel

/**
 * Mounts a lab in `el`. Returns a function that stops it and frees the camera.
 * api(path, body) is the game's API call; md and esc are its renderers; onPassed() runs after a first pass.
 */
export function mountLab(el, { lessonId, challenge, api, md, esc, icon, xp, onPassed }) {
  const lab = challenge.lab;
  const isMic = lab.instrument === "mic";
  const thing = isMic ? "microphone" : "camera";
  let close = null; // frees the device
  let labId = null;
  let alive = true;
  let queue = [];
  let sending = Promise.resolve();
  let recording = false;
  let failed = null;
  let last = { out: undefined, note: "" };

  const done = () => challenge.record.lab?.passed;
  const stepList = (results, cur = -1, left = 0) => `<ol class="lab-steps">${lab.steps.map((s, i) => {
    const r = results?.[i];
    const cls = r ? (r.ok ? "ok" : "no") : i === cur ? "cur" : "";
    return `<li class="${cls}"><div><b>${r ? (r.ok ? "✔" : "✘") : i + 1}</b><span>${esc(s.prompt)}</span><em>${i === cur ? `${Math.ceil(left)} s` : `${s.seconds} s`}</em></div>${r ? `<p>${esc(r.detail)}</p>` : ""}${i === cur ? '<div class="lab-bar"><i></i></div>' : ""}</li>`;
  }).join("")}</ol>`;

  function idle(results, error) {
    stopDevice();
    const head = results
      ? results.every((r) => r.ok)
        ? `<div class="notice good"><b>Lab passed.</b> Your code held up on the real thing.</div>`
        : `<div class="notice"><b>${results.filter((r) => r.ok).length} of ${results.length} steps passed.</b> Read what your code said below, adjust the code or the threshold, run the tests again, then repeat the lab.</div>`
      : "";
    el.innerHTML = `<div class="panel lab"><div class="lab-head"><span class="lab-ico">${icon}</span><div><div class="kick">Live lab · bonus ${xp} XP${done() ? " · passed" : ""}</div><h2>${esc(lab.title)}</h2></div></div>
      ${md(lab.intro)}${error ? `<div class="notice bad"><b>The lab stopped.</b> ${esc(error.text)}</div>${error.trace ? `<pre class="term">${esc(error.trace)}</pre>` : ""}` : ""}${head}${stepList(results)}
      <p class="lab-actions"><button class="btn primary" data-start>${results || done() ? "Run the lab again" : `Turn on the ${thing}`}</button>
      <span class="small muted">The game runs your file from this challenge on every frame. ${isMic ? "Sound" : "Video"} stays on this computer${isMic ? "" : "; the landmark model is downloaded once from Google's servers"}. A lab is a bonus and never blocks a lesson.</span></p></div>`;
    el.querySelector("[data-start]").onclick = start;
  }

  function stopDevice() {
    recording = false;
    if (close) { try { close(); } catch {} close = null; }
    if (labId) { const id = labId; labId = null; api("/lab/stop", { id }).catch(() => {}); }
  }

  // Frames go to the server in order, one request at a time.
  function pump() {
    if (!queue.length || !labId || failed) return sending;
    const frames = queue.splice(0, 60);
    const id = labId;
    sending = sending.then(async () => {
      if (failed || id !== labId) return;
      let d;
      try { d = await api("/lab/frames", { id, frames }); } catch (e) { failed = { text: "The game server did not answer." }; return; }
      if (d.error) { failed = { text: "Your code raised an error on a frame from the real device.", trace: d.error }; return; }
      if (d.outputs.length) { last.out = d.outputs[d.outputs.length - 1]; paint(); }
    });
    return sending;
  }
  async function flush() { while (queue.length && !failed) await pump(); await sending; }

  function paint() {
    const out = el.querySelector("[data-out]");
    if (out) out.textContent = last.out === undefined ? "…" : typeof last.out === "string" ? last.out : JSON.stringify(last.out);
    const note = el.querySelector("[data-note]");
    if (note) note.textContent = last.note;
  }

  async function start() {
    failed = null; queue = []; last = { out: undefined, note: "" };
    el.innerHTML = `<div class="panel lab"><div class="lab-head"><span class="lab-ico">${icon}</span><div><div class="kick">Live lab</div><h2>${esc(lab.title)}</h2></div></div>
      <div class="lab-live"><div class="lab-stage ${isMic ? "mic" : ""}">${isMic ? "" : '<video playsinline muted></video>'}<canvas></canvas><div class="lab-wait">Asking for the ${thing}…</div></div>
      <div class="lab-side"><div class="lab-read"><span class="small muted">Your code says</span><b data-out>…</b><span class="small muted" data-note></span></div><div data-steps>${stepList()}</div>
      <p class="lab-actions"><button class="btn primary" data-begin disabled>Begin the steps</button> <button class="btn ghost" data-cancel>Stop</button></p>
      <p class="small muted" data-tip>Try it out first: watch what your code says as you move${isMic ? " or speak" : ""}. Nothing is judged until you begin.</p></div></div></div>`;
    el.querySelector("[data-cancel]").onclick = () => idle();
    const stage = el.querySelector(".lab-stage");
    const t0 = performance.now();
    const clock = () => (performance.now() - t0) / 1000;
    const onFrame = (frame, note) => { last.note = note; paint(); if (!labId) return; queue.push(frame); if (queue.length > 400) queue.splice(0, queue.length - 400); pump(); };
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error("This browser cannot reach a camera or microphone here. Open the game at http://localhost, not through another address.");
      const d = await api("/lab/start", { lesson: lessonId, ch: challenge.id });
      if (d.error) return idle(null, { text: "Your file could not be loaded.", trace: d.error });
      if (!alive) return api("/lab/stop", { id: d.id }).catch(() => {});
      labId = d.id;
      stage.querySelector(".lab-wait").textContent = isMic ? "Starting the microphone…" : "Loading the landmark model…";
      close = isMic ? await openMic(stage, onFrame, clock) : await openCamera(lab.instrument, stage, onFrame, clock);
      if (!alive) return stopDevice();
    } catch (e) {
      return idle(null, { text: why(e) });
    }
    stage.querySelector(".lab-wait").remove();
    const begin = el.querySelector("[data-begin]");
    begin.disabled = false;
    begin.onclick = () => runSteps(begin);
    watchFailure();
  }

  function watchFailure() {
    const timer = setInterval(() => {
      if (!alive || !close) return clearInterval(timer);
      if (failed) { clearInterval(timer); idle(null, failed); }
    }, 300);
  }

  async function runSteps(begin) {
    begin.disabled = true;
    const tip = el.querySelector("[data-tip]");
    const steps = el.querySelector("[data-steps]");
    const id = labId;
    const still = () => alive && labId === id && !failed;
    for (let i = 0; i < lab.steps.length; i++) {
      const s = lab.steps[i];
      for (let n = GET_READY_S; n > 0 && still(); n--) { tip.innerHTML = `<b class="lab-next">Step ${i + 1} in ${n}…</b> ${esc(s.prompt)}`; steps.innerHTML = stepList(null, -1); await sleep(1000); }
      if (!still()) return;
      queue = []; await sending; // frames from before the step do not count
      try { const d = await api("/lab/step", { id, step: i }); if (d.error) { failed = { text: "Your lab_reset raised an error.", trace: d.error }; return; } } catch { failed = { text: "The game server did not answer." }; return; }
      tip.innerHTML = `<b class="lab-next">Now:</b> ${esc(s.prompt)}`;
      const end = performance.now() + s.seconds * 1000;
      steps.innerHTML = stepList(null, i, s.seconds);
      while (performance.now() < end && still()) {
        const left = (end - performance.now()) / 1000;
        const em = steps.querySelector("li.cur em"); if (em) em.textContent = `${Math.ceil(left)} s`;
        const bar = steps.querySelector(".lab-bar i"); if (bar) bar.style.width = `${100 * (1 - left / s.seconds)}%`;
        await sleep(100);
      }
      if (!still()) return;
      await flush(); // everything captured during the step reaches the server before the next one starts
    }
    if (!still()) return;
    tip.textContent = "Marking…";
    let d;
    try { d = await api("/lab/finish", { id }); } catch { return idle(null, { text: "The game server did not answer." }); }
    labId = null;
    const first = !challenge.record.lab?.passed && d.record.lab?.passed;
    challenge.record = d.record;
    idle(d.steps);
    if (first) onPassed?.();
  }

  idle();
  return () => { alive = false; stopDevice(); };
}

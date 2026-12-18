// Sign-in for a deployed game. Off by default: on your own computer the server
// only listens on 127.0.0.1 and needs no password. Set AEG_PASSWORD to turn it
// on; the server refuses to listen on any other address without it, because
// the API runs the code it is sent.
import { createHmac, createHash, randomBytes, timingSafeEqual } from "node:crypto";
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import path from "node:path";

const PASSWORD = process.env.AEG_PASSWORD || "";
const COOKIE = "aeg_session";
const DAYS = 30;

export const enabled = PASSWORD.length > 0;
export const weak = enabled && PASSWORD.length < 12;

let secret = null;
// The signing key lives beside the progress file, so a restart keeps you signed in.
export function init(saveDir) {
  if (!enabled) return;
  const file = path.join(saveDir, "session.key");
  if (existsSync(file)) secret = Buffer.from(readFileSync(file, "utf8").trim(), "hex");
  if (!secret || secret.length !== 32) {
    secret = randomBytes(32);
    mkdirSync(saveDir, { recursive: true });
    writeFileSync(file, secret.toString("hex"), { mode: 0o600 });
  }
}

const sign = (text) => createHmac("sha256", secret).update(text).digest("hex");
const sha = (text) => createHash("sha256").update(text).digest();
const same = (a, b) => { const x = sha(a), y = sha(b); return timingSafeEqual(x, y); };

function cookieOf(req) {
  for (const part of (req.headers.cookie || "").split(";")) {
    const i = part.indexOf("=");
    if (i > 0 && part.slice(0, i).trim() === COOKIE) return part.slice(i + 1).trim();
  }
  return "";
}

export function signedIn(req) {
  if (!enabled) return true;
  const [exp, mac] = cookieOf(req).split(".");
  if (!exp || !mac || !/^\d+$/.test(exp) || Number(exp) < Date.now()) return false;
  return same(mac, sign(exp));
}

// Wrong guesses slow everyone down: there is one account, so one counter is enough.
let fails = 0, lockedUntil = 0;
export function waitSeconds() { return Math.max(0, Math.ceil((lockedUntil - Date.now()) / 1000)); }

export function check(password) {
  if (waitSeconds() > 0) return false;
  if (typeof password === "string" && same(password, PASSWORD)) { fails = 0; return true; }
  fails += 1;
  if (fails >= 5) lockedUntil = Date.now() + Math.min(15 * 60, 30 * 2 ** (fails - 5)) * 1000;
  return false;
}

const attrs = (secure) => `Path=/; HttpOnly; SameSite=Strict${secure ? "; Secure" : ""}`;
export function sessionCookie(secure) {
  const exp = String(Date.now() + DAYS * 86400_000);
  return `${COOKIE}=${exp}.${sign(exp)}; Max-Age=${DAYS * 86400}; ${attrs(secure)}`;
}
export const clearCookie = (secure) => `${COOKIE}=; Max-Age=0; ${attrs(secure)}`;

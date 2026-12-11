/* Clip-Zentrale – Frontend (vanilla JS, kein Build-Schritt) */
"use strict";

/* ===================================================================== */
/* Grundlagen                                                             */
/* ===================================================================== */

const I = {
  plus: '<path d="M12 5v14M5 12h14"/>',
  film: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7 3v18M17 3v18M3 8h4M3 16h4M17 8h4M17 16h4M3 12h18"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  trash: '<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14M10 11v5M14 11v5"/>',
  sliders: '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
  scan: '<path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3"/><circle cx="12" cy="10" r="3"/><path d="M7 18a5 5 0 0 1 10 0"/>',
  move: '<path d="M5 9l-3 3 3 3M9 5l3-3 3 3M15 19l-3 3-3-3M19 9l3 3-3 3M2 12h20M12 2v20"/>',
  reset: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
  flame: '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.4-.5-2-1-3-1.1-2.1-.2-4 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.2.4-2.3 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
  mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 17v5"/>',
  spark: '<path d="M12 3l1.8 4.7 4.7 1.8-4.7 1.8L12 16l-1.8-4.7-4.7-1.8 4.7-1.8z"/><path d="M19 15l.8 2.2 2.2.8-2.2.8L19 21l-.8-2.2-2.2-.8 2.2-.8z"/>',
  cut: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4L8.1 15.9M14.5 14.5L20 20M8.1 8.1L12 12"/>',
  phone: '<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M6 10h12"/>',
  captions: '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M7 15h4M15 15h2M7 11h2M13 11h4"/>',
  play: '<path d="M7 4v16l13-8z" fill="currentColor"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="1.5" fill="currentColor"/>',
  download: '<path d="M12 3v12M7 10l5 5 5-5M5 21h14"/>',
  upload: '<path d="M12 15V3M7 8l5-5 5 5M5 21h14"/>',
  check: '<path d="M5 12l5 5L20 7"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  left: '<path d="M15 18l-6-6 6-6"/>',
  right: '<path d="M9 18l6-6-6-6"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
  gauge: '<path d="M12 14l4-4"/><path d="M3.3 19a10 10 0 1 1 17.4 0"/>',
  bolt: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
  terminal: '<path d="M4 17l6-5-6-5M12 19h8"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
  alert: '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18h.01"/>',
  layers: '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
  hd: '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M7 9v6M7 12h4M11 9v6M15 9v6h1.5a3 3 0 0 0 0-6z"/>',
  key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="M10.7 12.3L21 2M17 6l3 3M15 8l2 2"/>',
  up: '<path d="M18 15l-6-6-6 6"/>',
};
const ic = (n, cls = "") => `<svg class="i ${cls}" viewBox="0 0 24 24">${I[n] || ""}</svg>`;
function hydrate(root = document) { root.querySelectorAll("[data-i]").forEach((el) => { el.outerHTML = ic(el.dataset.i); }); }

const S = {
  projects: [], cur: null, proj: null, step: 1, newMode: false,
  job: null, lastJobId: null, lastJobStatus: null, lines: [], since: 0, dockOpen: false, dockClosed: null,
  prev: null, frameT: null, edit: false, boxes: null, tab: "layout", pending: {},
  clips: [], clipsFor: null, sort: "score", hype: null, settings: null, runForm: {},
  hist: { cpu: [], gpu: [], ram: [], vram: [] },
  newSrc: { mode: "file", path: "", url: "", start: "", end: "", name: "" },
};
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const enc = encodeURIComponent;
const P = () => `/api/projects/${enc(S.cur)}`;

function fmtT(s, frac = false) {
  s = Math.max(0, +s || 0);
  const whole = Math.floor(s), h = Math.floor(whole / 3600), m = Math.floor((whole % 3600) / 60), x = whole % 60;
  const tail = frac ? `.${Math.floor((s - whole) * 10)}` : "";
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(x).padStart(2, "0")}${tail}` : `${m}:${String(x).padStart(2, "0")}${tail}`;
}
function fmtB(b) {
  if (!b && b !== 0) return "–";
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
  while (b >= 1024 && i < u.length - 1) { b /= 1024; i++; }
  return `${b.toFixed(b < 10 && i ? 1 : 0)} ${u[i]}`;
}
const pct = (x) => `${Math.round(x * 100)}%`;
function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }
function fillRange(el) { const p = ((+el.value - +el.min) / ((+el.max - +el.min) || 1)) * 100; el.style.setProperty("--p", `${p}%`); }
document.addEventListener("input", (e) => { if (e.target.type === "range") fillRange(e.target); });

async function api(method, url, body) {
  const r = await fetch(url, {
    method, headers: body !== undefined ? { "Content-Type": "application/json" } : {},
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    let m = r.statusText;
    try { const j = await r.json(); m = j.detail || m; } catch (_) { /* keine JSON-Antwort */ }
    throw new Error(m);
  }
  return r.json();
}
function toast(msg, err = false) {
  const d = document.createElement("div");
  if (err) d.className = "err";
  d.innerHTML = ic(err ? "alert" : "check") + `<span>${esc(msg)}</span>`;
  $("#toast").appendChild(d);
  setTimeout(() => d.remove(), err ? 7000 : 3500);
}
async function guard(fn) { try { return await fn(); } catch (e) { toast(e.message || String(e), true); } }
const on = (sel, ev, fn, root = document) => { const el = typeof sel === "string" ? $(sel, root) : sel; if (el) el[`on${ev}`] = fn; return el; };

/* ===================================================================== */
/* System-Anzeige                                                         */
/* ===================================================================== */

function meter(id, val, text) {
  const el = $(`#mt-${id}`), h = S.hist[id];
  h.push(Math.max(0, Math.min(100, val))); if (h.length > 40) h.shift();
  $(".v", el).textContent = text;
  el.classList.toggle("hot", val > 85);
  const n = h.length, pts = h.map((v, i) => `${((i / Math.max(1, n - 1)) * 56).toFixed(1)},${(24 - (v / 100) * 22).toFixed(1)}`);
  $("polyline", el).setAttribute("points", pts.join(" "));
  $("path", el).setAttribute("d", n > 1 ? `M0,26 L${pts.join(" L")} L56,26 Z` : "");
}

async function pollSystem() {
  try {
    const s = await api("GET", "/api/system");
    meter("cpu", s.cpu, `${Math.round(s.cpu)}%`);
    meter("ram", (s.ram_used / s.ram_total) * 100, `${(s.ram_used / 2 ** 30).toFixed(1)} G`);
    if (s.gpu) {
      meter("gpu", s.gpu.util, `${Math.round(s.gpu.util)}% · ${Math.round(s.gpu.temp)}°`);
      meter("vram", (s.gpu.mem_used / s.gpu.mem_total) * 100, `${(s.gpu.mem_used / 1024).toFixed(1)} G`);
    }
    $$("#perf button").forEach((b) => b.classList.toggle("on", b.dataset.p === s.settings.performance));
    S.settings = { ...(S.settings || {}), ...s.settings };
    onJob(s.job);
  } catch (_) { /* Server startet neu */ }
}

/* ===================================================================== */
/* Aufträge                                                               */
/* ===================================================================== */

const STEP_INFO = {
  transcribe: ["Transkription", "Sprache wird zu Text (WhisperX)", "mic"],
  hype: ["Hype-Erkennung", "Laute Momente im Stream finden", "flame"],
  ai: ["KI-Auswahl", "Gemini wählt die besten Stellen", "spark"],
  cut: ["Schnitt", "Clips aus dem Stream schneiden", "cut"],
  layout: ["Facecam-Layout", "Cam oben, Bild unten, 9:16", "phone"],
  subs: ["Untertitel", "Wort für Wort einbrennen", "captions"],
};
const JOB_DONE = { prepare: "Quelle ist bereit", detect: "Facecam erkannt", hype: "Hype-Analyse fertig", pipeline: "Clips sind fertig!" };

function jobFraction(job) {
  if (job.status === "done") return 1;
  if (job.kind !== "pipeline" || !job.step) return null;
  if (job.step === "done") return 1;
  const keys = job.steps.map((s) => s[0]), i = keys.indexOf(job.step);
  const part = job.progress && job.progress.total ? job.progress.cur / job.progress.total : 0;
  return i < 0 ? null : (i + part) / keys.length;
}

function onJob(job) {
  S.job = job;
  const dock = $("#dock");
  if (!job) { dock.classList.add("hidden"); return; }
  if (job.id !== S.lastJobId) { S.lastJobId = job.id; S.lines = []; S.since = 0; S.lastJobStatus = null; renderConsoles(); }
  const running = job.status === "running";
  const recent = S.dockClosed !== job.id && job.ended && Date.now() / 1000 - job.ended < 60;
  dock.classList.toggle("hidden", !(running || recent || S.dockOpen));
  dock.classList.toggle("open", S.dockOpen);
  const frac = jobFraction(job), ring = $("#dock-ring"), ind = running && frac === null;
  ring.className = `ring ${ind ? "ind" : ""} ${job.status === "done" ? "ok" : ["failed", "cancelled"].includes(job.status) ? "bad" : ""}`;
  $(".fg", ring).setAttribute("stroke-dashoffset", String(113.1 * (1 - (ind ? 0.25 : frac ?? 1))));
  $("#dock-ic").innerHTML = ic(running ? (STEP_INFO[job.step] || [0, 0, job.kind === "detect" ? "scan" : job.kind === "hype" ? "flame" : "layers"])[2] : job.status === "done" ? "check" : "x");
  $("#dock-label").textContent = job.label;
  let st = running
    ? ((STEP_INFO[job.step] || [])[0] || ({ detect: "Facecam wird gesucht", hype: "Lautstärke wird analysiert", prepare: "Quelle wird vorbereitet" }[job.kind]) || "läuft")
    : { done: "Fertig", failed: "Fehlgeschlagen – Protokoll ansehen", cancelled: "Abgebrochen" }[job.status];
  if (running && job.progress && job.progress.total) st += ` · ${job.progress.cur}/${job.progress.total}`;
  $("#dock-step").innerHTML = `${esc(st)} · <b>${fmtT(job.elapsed)}</b>${frac !== null && running ? ` · <b>${Math.round(frac * 100)}%</b>` : ""}`;
  $("#dock-cancel").classList.toggle("hidden", !running);
  $("#dock-close").classList.toggle("hidden", running);
  if (S.lastJobStatus === "running" && !running) jobFinished(job);
  S.lastJobStatus = job.status;
  if (S.cur === job.project && S.step === 4 && job.kind === "pipeline") updatePipe(job);
  renderSidebarBusy();
}

async function jobFinished(job) {
  const ok = job.status === "done";
  toast(ok ? JOB_DONE[job.kind] || "Fertig" : `${job.label}: ${job.status === "cancelled" ? "abgebrochen" : "fehlgeschlagen – siehe Protokoll"}`, !ok);
  if (job.status === "failed") { S.dockOpen = true; $("#dock").classList.add("open"); renderConsoles(); pollLog(); }
  await loadProjects();
  if (S.cur !== job.project) return;
  await loadProject(S.cur, false);
  if (ok && job.kind === "prepare") S.step = 2;
  if (ok && job.kind === "pipeline") S.step = 5;
  if (job.kind === "hype") S.hype = null;
  render();
}

async function pollLog() {
  if (!S.job || !(S.dockOpen || $("#run-console"))) return;
  if (S.job.status !== "running" && S.since >= S.job.line_no) return;
  try {
    const j = await api("GET", `/api/job?since=${S.since}`);
    if (!j || j.id !== S.lastJobId) return;
    const add = j.lines || [];
    S.since = j.from + add.length;
    S.lines.push(...add);
    if (S.lines.length > 3000) S.lines.splice(0, S.lines.length - 3000);
    appendConsole(add);
  } catch (_) { /* ignorieren */ }
}
function lineHtml(l) {
  let c = "";
  if (/error|fehler|traceback|exception|failed/i.test(l)) c = "e";
  else if (/warn/i.test(l)) c = "w";
  else if (/^\[(hype|facecam|stream_layout|prepare)\]|Stream layout \[|Done:|Generated segment|Process completed/.test(l)) c = "g";
  else if (/Enviando chunk|Creating viral|Encontrados/.test(l)) c = "m";
  return `<div class="${c}">${esc(l)}</div>`;
}
function appendConsole(lines) {
  if (!lines.length) return;
  for (const el of $$(".console[data-live]")) {
    if (el.dataset.empty) { el.innerHTML = ""; delete el.dataset.empty; }
    const atEnd = el.scrollTop + el.clientHeight >= el.scrollHeight - 30;
    el.insertAdjacentHTML("beforeend", lines.map(lineHtml).join(""));
    while (el.childElementCount > 1500) el.firstChild.remove();
    if (atEnd) el.scrollTop = el.scrollHeight;
  }
}
function renderConsoles() {
  for (const el of $$(".console[data-live]")) {
    const html = S.lines.slice(-1500).map(lineHtml).join("");
    el.innerHTML = html || '<div style="color:var(--mute)">Noch keine Ausgabe.</div>';
    if (html) delete el.dataset.empty; else el.dataset.empty = "1";
    el.scrollTop = el.scrollHeight;
  }
}
const jobBusy = (kind) => !!(S.job && S.job.status === "running" && S.job.project === S.cur && (!kind || S.job.kind === kind));
const anyBusy = () => !!(S.job && S.job.status === "running");

/* ===================================================================== */
/* Projekte                                                               */
/* ===================================================================== */

async function loadProjects() {
  S.projects = await api("GET", "/api/projects");
  renderSidebar();
}
function renderSidebar() {
  $("#proj-count").textContent = S.projects.length || "";
  $("#projects").innerHTML = S.projects.map((p) => {
    const m = p.meta || {}, bits = [];
    if (p.busy) bits.push('<span class="busy">läuft…</span>');
    if (m.duration) bits.push(`<span>${fmtT(m.duration)}</span>`);
    if (p.clips) bits.push(`<span class="ok">${p.clips} Clips</span>`);
    else if (p.segments) bits.push(`<span>${p.segments} Momente</span>`);
    const th = p.has_input ? `style="background-image:url('/api/projects/${enc(p.name)}/thumb.jpg?v=${m.size || 0}')"` : "";
    return `<div class="proj ${p.name === S.cur ? "on" : ""}" data-n="${esc(p.name)}" title="${esc(p.name)}">
      <div class="th ${p.busy ? "busy" : ""}" ${th}></div>
      <div><div class="n">${esc(p.name.replace(/_/g, " "))}</div><div class="s">${bits.join("")}</div></div></div>`;
  }).join("") || '<div class="sub small" style="padding:6px">Noch keine Projekte.</div>';
  $$(".proj").forEach((el) => el.onclick = () => openProject(el.dataset.n));
}
function renderSidebarBusy() {
  $$(".proj").forEach((el) => {
    const busy = !!(S.job && S.job.status === "running" && S.job.project === el.dataset.n);
    $(".th", el).classList.toggle("busy", busy);
  });
}
async function loadProject(name, pickStep = true) {
  S.proj = await api("GET", `/api/projects/${enc(name)}`);
  if (pickStep) {
    const p = S.proj;
    S.step = !p.has_input ? 1 : !(p.detected || (p.layout && p.layout.cam)) ? 2 : p.clips ? 5 : 4;
  }
}
async function openProject(name) {
  S.cur = name; S.newMode = false; S.edit = false; S.prev = null; S.hype = null; S.frameT = null;
  renderSidebar();
  await guard(() => loadProject(name));
  render();
}

/* ===================================================================== */
/* Grundgerüst                                                            */
/* ===================================================================== */

const STEPS = [
  { n: 1, t: "Quelle", d: "Stream laden" },
  { n: 2, t: "Facecam & Layout", d: "Erkennen und einstellen" },
  { n: 3, t: "Highlights", d: "Hype-Zeitleiste" },
  { n: 4, t: "Produktion", d: "KI schneidet die Clips" },
  { n: 5, t: "Clips", d: "Ansehen und feilen" },
];
function stepDone(n) {
  const p = S.proj; if (!p) return false;
  return !!{ 1: p.has_input, 2: p.detected || !!(p.layout && p.layout.cam), 3: p.hype, 4: p.clips > 0, 5: p.clips > 0 }[n];
}
function go(step) { S.step = step; render(); $("#main").scrollTop = 0; }

function render() {
  const main = $("#main");
  const hash = S.cur && !S.newMode ? `#p=${enc(S.cur)}&s=${S.step}` : "";
  if (location.hash !== hash) history.replaceState(null, "", hash || location.pathname);
  $("#crumb").innerHTML = S.cur && !S.newMode ? `/&nbsp; <b>${esc(S.cur.replace(/_/g, " "))}</b> &nbsp;/&nbsp; ${STEPS[S.step - 1].t}` : "";
  if (S.newMode || !S.cur) { main.innerHTML = `<div class="wrap">${S.newMode ? viewNew() : viewWelcome()}</div>`; bindNew(); finish(main); return; }
  const p = S.proj;
  if (!p) { main.innerHTML = ""; return; }
  const m = p.meta || {};
  main.innerHTML = `<div class="wrap">
    <div class="ph"><div class="grow"><h1>${esc(p.name.replace(/_/g, " "))}</h1>
      <div class="sub">${m.duration ? `<span>${ic("clock")}${fmtT(m.duration)}</span><span>${ic("hd")}${m.width}×${m.height} · ${m.fps} fps</span><span>${ic("film")}${fmtB(m.size)}</span>` : "<span>Quelle wird vorbereitet…</span>"}
      ${p.clips ? `<span>${ic("phone")}${p.clips} Clips</span>` : ""}</div></div>
      <div class="btns"><button class="btn sm ghost" id="p-open">${ic("folder")}Projektordner</button></div></div>
    <div class="stepper">${STEPS.map((s) => `
      <div class="step ${S.step === s.n ? "on" : ""} ${stepDone(s.n) ? "done" : ""}" data-s="${s.n}">
        <div class="num">${stepDone(s.n) && S.step !== s.n ? ic("check") : s.n}</div>
        <div><div class="t">${s.t}</div><div class="d">${s.d}</div></div></div>`).join("")}</div>
    <div id="view"></div></div>`;
  $$(".step").forEach((el) => el.onclick = () => go(+el.dataset.s));
  on("#p-open", "click", () => guard(() => api("POST", `${P()}/open`)));
  const v = $("#view");
  ({ 1: viewSource, 2: viewLayout, 3: viewHype, 4: viewRun, 5: viewClips })[S.step](v);
  finish(main);
}
function finish(root) { $$('input[type="range"]', root).forEach(fillRange); }

/* ---------- Willkommen / neues Projekt ---------- */

function viewWelcome() {
  return `<div class="hero">
    <div>
      <h1>Aus einem Stream werden virale Clips.</h1>
      <p>Facecam oben mit Untertiteln, darunter das ganze Bild ohne Cam. Die Facecam wird automatisch gefunden, die KI wählt die besten Momente.</p>
      <ol>
        <li><i>${ic("upload")}</i><span><b>Quelle</b> – Aufnahme vom PC oder Twitch-/YouTube-Link</span></li>
        <li><i>${ic("scan")}</i><span><b>Facecam</b> – automatisch erkennen, Layout live einstellen</span></li>
        <li><i>${ic("flame")}</i><span><b>Highlights</b> – sehen, wo im Stream etwas los war</span></li>
        <li><i>${ic("spark")}</i><span><b>Produktion</b> – Transkript, KI-Auswahl, Schnitt, Untertitel</span></li>
        <li><i>${ic("phone")}</i><span><b>Clips</b> – ansehen, Titel und Schnitt feilen, exportieren</span></li>
      </ol>
      <button class="btn pri lg" id="w-new">${ic("plus")}Neues Projekt starten</button>
    </div>
    <div class="mock">
      <div class="src16"><div class="g"></div><div class="c"></div></div>
      <div class="arrow">${ic("arrow")}</div>
      <div class="v916"><div class="c"></div><div class="g"></div><div class="s">DAS IST <em>KOMPLETT</em> KRANK</div></div>
    </div>
  </div>`;
}

function viewNew() {
  const n = S.newSrc;
  return `<div style="max-width:860px">
  <h1>Neues Projekt</h1><p class="sub" style="margin:6px 0 20px">Woher kommt der Stream?</p>
  <div class="choice">
    <div class="opt ${n.mode === "file" ? "on" : ""}" data-mode="file"><div class="ic">${ic("film")}</div><b>Datei vom PC</b><span>MP4/MKV-Aufnahme – wird nur verknüpft, nicht kopiert</span></div>
    <div class="opt ${n.mode === "url" ? "on" : ""}" data-mode="url"><div class="ic">${ic("link")}</div><b>Twitch- oder YouTube-Link</b><span>VOD wird in 1080p heruntergeladen</span></div>
  </div>
  <div class="card">
    ${n.mode === "file" ? `
      <div class="field"><label for="n-path">Videodatei</label>
        <div class="row"><input id="n-path" class="grow" placeholder="C:\\…\\stream.mp4" value="${esc(n.path)}">
        <button class="btn" id="n-browse">${ic("folder")}Durchsuchen</button></div></div>` : `
      <div class="field"><label for="n-url">Link</label><input id="n-url" placeholder="https://www.twitch.tv/videos/…" value="${esc(n.url)}"></div>`}
    <div class="field"><label>Nur einen Teil verarbeiten? <span class="pill">optional</span></label>
      <div class="grid2"><input id="n-start" placeholder="Start, z. B. 1:00:00" value="${esc(n.start)}">
      <input id="n-end" placeholder="Ende, z. B. 1:30:00" value="${esc(n.end)}"></div>
      <div class="hint">Leer lassen = ganzer Stream. Ein Ausschnitt ist ideal zum Ausprobieren – dauert Sekunden, ohne Neu-Encoding.</div></div>
    <div class="field"><label for="n-name">Projektname <span class="pill">optional</span></label><input id="n-name" placeholder="wird aus dem Dateinamen gebildet" value="${esc(n.name)}"></div>
    <div class="btns" style="margin-top:6px"><button class="btn pri lg" id="n-create">Projekt anlegen${ic("arrow")}</button>
      <button class="btn ghost" id="n-cancel">Abbrechen</button></div>
  </div></div>`;
}

function bindNew() {
  on("#w-new", "click", startNew);
  $$(".choice .opt").forEach((el) => el.onclick = () => { syncNew(); S.newSrc.mode = el.dataset.mode; render(); });
  on("#n-browse", "click", () => { syncNew(); fileBrowser((p) => { S.newSrc.path = p; render(); }); });
  on("#n-cancel", "click", () => { S.newMode = false; render(); });
  const btn = on("#n-create", "click", () => guard(async () => {
    syncNew();
    const n = S.newSrc;
    const source = n.mode === "file" ? n.path : n.url;
    if (!source) throw new Error(n.mode === "file" ? "Bitte eine Datei wählen" : "Bitte einen Link einfügen");
    const range = n.start || n.end ? `${n.start || "0"}-${n.end || ""}` : "";
    btn.disabled = true;
    try {
      const r = await api("POST", "/api/projects", { source, range, name: n.name || undefined });
      S.newSrc = { mode: n.mode, path: "", url: "", start: "", end: "", name: "" };
      S.newMode = false; S.cur = r.name;
      await loadProjects(); await loadProject(r.name, false); S.step = 1;
      onJob(r.job); render();
    } finally { btn.disabled = false; }
  }));
}
function syncNew() {
  const n = S.newSrc, v = (id) => ($(id) ? $(id).value.trim() : null);
  if (v("#n-path") !== null) n.path = v("#n-path").replace(/^"|"$/g, "");
  if (v("#n-url") !== null) n.url = v("#n-url");
  if (v("#n-start") !== null) n.start = v("#n-start");
  if (v("#n-end") !== null) n.end = v("#n-end");
  if (v("#n-name") !== null) n.name = v("#n-name");
}
function startNew() { S.newMode = true; S.cur = null; S.proj = null; renderSidebar(); render(); }

/* ---------- Schritt 1: Quelle ---------- */

function viewSource(v) {
  const p = S.proj, m = p.meta || {}, src = p.source || {};
  const mid = Math.floor((m.duration || 0) * 0.5), busy = jobBusy("prepare");
  v.innerHTML = `<div class="cols">
    <div class="card">
      ${p.has_input ? `<div class="stage"><img id="src-frame" src="${P()}/frame.jpg?t=${mid}&w=1280" alt="Bild aus dem Stream"></div>
        <div class="scrub"><span id="src-t">${fmtT(mid)}</span><input type="range" id="src-scrub" min="0" max="${Math.floor(m.duration || 0)}" value="${mid}"><span>${fmtT(m.duration)}</span></div>`
      : `<div class="empty-state"><div class="big-ic">${ic(busy ? "download" : "alert")}</div><h2>${busy ? "Quelle wird vorbereitet…" : "Keine Quelle"}</h2>
         <p>${busy ? "Download bzw. Ausschnitt läuft. Den Fortschritt siehst du unten rechts." : "Dieses Projekt hat kein Video. Lege ein neues Projekt an."}</p></div>`}
    </div>
    <div class="card">
      <h2>Quelle</h2>
      <div class="figs" style="grid-template-columns:repeat(2,minmax(0,1fr))">
        <div class="fig"><b>${m.duration ? fmtT(m.duration) : "–"}</b><span>Länge</span></div>
        <div class="fig"><b>${fmtB(m.size)}</b><span>Größe</span></div>
      </div>
      <div class="kv">
        <div>Herkunft</div><div>${esc(src.source || "–")}</div>
        <div>Ausschnitt</div><div>${esc(src.range || "ganzer Stream")}</div>
        <div>Auflösung</div><div>${m.width ? `${m.width}×${m.height} · ${m.fps} fps` : "–"}</div>
        <div>Transkript</div><div>${p.transcribed ? '<span class="pill ok">vorhanden</span>' : '<span class="pill">noch nicht</span>'}</div>
      </div>
      <div class="btns" style="margin-top:20px">
        <button class="btn pri" id="s-next" ${p.has_input ? "" : "disabled"}>Weiter: Facecam${ic("arrow")}</button>
        <button class="btn danger" id="s-del">${ic("trash")}Projekt löschen</button>
      </div>
      <p class="hint" style="margin-top:12px">Löschen entfernt nur den Projektordner. Die Original-Aufnahme bleibt unangetastet.</p>
    </div></div>`;
  const sc = $("#src-scrub");
  if (sc) {
    const load = debounce(() => { $("#src-frame").src = `${P()}/frame.jpg?t=${sc.value}&w=1280`; }, 250);
    sc.oninput = () => { $("#src-t").textContent = fmtT(sc.value); load(); };
  }
  on("#s-next", "click", () => go(2));
  on("#s-del", "click", () => guard(async () => {
    if (!confirm(`Projekt "${p.name}" löschen?\n\nDie Original-Aufnahme bleibt erhalten.`)) return;
    await api("DELETE", P());
    S.cur = null; S.proj = null; await loadProjects(); render();
  }));
}

/* ---------- Schritt 2: Facecam & Layout ---------- */

const assToHex = (a) => {
  const h = String(a || "").replace(/&H|&/gi, "").padStart(8, "0").slice(-6);
  return `#${h.slice(4, 6)}${h.slice(2, 4)}${h.slice(0, 2)}`.toLowerCase();
};
const hexToAss = (x) => `&H00${x.slice(5, 7)}${x.slice(3, 5)}${x.slice(1, 3)}&`.toUpperCase();
const zoomF = (x) => `${(+x).toFixed(2)}×`;
const panF = (x) => (Math.abs(+x) < 0.005 ? "Mitte" : `${+x > 0 ? "+" : "−"}${Math.round(Math.abs(+x) * 100)}%`);
const FMT = { top_ratio: pct, content_zoom: zoomF, cam_zoom: zoomF, cam_pan_x: panF, cam_pan_y: panF, content_x: (x) => (Math.abs(+x - 0.5) < 0.01 ? "Mitte" : +x < 0.5 ? `links ${Math.round((0.5 - x) * 200)}%` : `rechts ${Math.round((x - 0.5) * 200)}%`), subtitle_offset: pct, base_size: (x) => x, words_per_block: (x) => x };
const HI_COLORS = ["#ffe000", "#3ddc97", "#35d6c5", "#ff4fa3", "#a874ff", "#ff6b4a", "#ffffff"];
const TX_COLORS = ["#ffffff", "#ffe000", "#e8e8e8"];
const PRESETS = [
  { n: "Automatisch", a: "1fr", b: "1fr", auto: true, v: { top_ratio: null, content_zoom: 1 } },
  { n: "Bild groß", a: "30fr", b: "70fr", v: { top_ratio: 0.30, content_fill: "crop", content_zoom: 1 } },
  { n: "Ausgewogen", a: "42fr", b: "58fr", v: { top_ratio: 0.42, content_fill: "crop", content_zoom: 1 } },
  { n: "Cam groß", a: "55fr", b: "45fr", v: { top_ratio: 0.55, content_fill: "crop", content_zoom: 1 } },
];

function slider(key, label, min, max, step, val, sub = false) {
  return `<div class="field"><label for="k-${key}">${label} <span class="val" id="v-${key}">${FMT[key](val)}</span></label>
    <input type="range" id="k-${key}" data-${sub ? "s" : "k"}="${key}" min="${min}" max="${max}" step="${step}" value="${val}"></div>`;
}

function viewLayout(v) {
  const p = S.proj, m = p.meta || {};
  if (!p.has_input) { v.innerHTML = `<div class="banner warn">${ic("alert")}<div class="grow">Zuerst muss die Quelle bereit sein (Schritt 1).</div></div>`; return; }
  p.layout = p.layout || {};
  const L = p.layout, manual = !!L.cam, det = p.detection, busy = jobBusy("detect");
  if (S.frameT === null) S.frameT = Math.floor((m.duration || 0) * 0.5);
  v.innerHTML = `
    ${!det && !manual && !busy ? `<div class="banner">${ic("scan")}<div class="grow"><b>Facecam noch nicht erkannt.</b> Ein Klick genügt – dauert etwa 20–40 Sekunden.</div>
      <button class="btn pri" id="l-detect2" ${anyBusy() ? "disabled" : ""}>${ic("scan")}Jetzt erkennen</button></div>` : ""}
    <div class="cols">
      <div class="card">
        <div class="bar-head"><h2>Quellbild</h2>
          ${manual ? '<span class="pill cam">manuell gesetzt</span>' : det ? `<span class="pill ok">${ic("check")}automatisch erkannt · ${Math.round(det.share * 100)}% Treffer</span>` : ""}
          <div class="grow"></div>
          <button class="btn sm" id="l-detect" ${anyBusy() ? "disabled" : ""}>${ic("scan")}${det ? "Neu erkennen" : "Erkennen"}</button>
          <button class="btn sm ${S.edit ? "active" : ""}" id="l-edit">${ic(S.edit ? "check" : "move")}${S.edit ? "Fertig" : "Boxen anpassen"}</button>
          ${manual ? `<button class="btn sm ghost" id="l-auto">${ic("reset")}Automatik</button>` : ""}
        </div>
        <div class="stage" id="stage"><img id="l-frame" src="${P()}/frame.jpg?t=${S.frameT}&w=1280" alt="Bild aus dem Stream"><div id="boxes"></div>
          ${busy ? `<div class="busy-veil"><div class="row">${ic("scan")}Facecam wird gesucht…</div></div>` : ""}</div>
        <div class="scrub"><span id="l-t">${fmtT(S.frameT)}</span><input type="range" id="l-scrub" min="0" max="${Math.floor(m.duration || 0)}" value="${S.frameT}"><span>${fmtT(m.duration)}</span></div>
        <div class="legend"><span><i style="background:var(--cam)"></i>Facecam – kommt nach oben</span><span><i style="background:var(--content)"></i>Bild – kommt nach unten</span>
          <span>${S.edit ? "Boxen ziehen oder an den Ecken größer/kleiner machen – speichert beim Loslassen." : "Mit dem Regler durch den Stream spulen, um andere Szenen zu prüfen."}</span></div>
        <div class="tabs" style="margin-top:20px"><button data-tab="layout" class="${S.tab === "layout" ? "on" : ""}">${ic("phone")}Layout</button><button data-tab="subs" class="${S.tab === "subs" ? "on" : ""}">${ic("captions")}Untertitel</button></div>
        <div id="tab-body" class="tab-body"></div>
      </div>
      <div class="sticky">
        <div class="card">
          <div class="phone"><div class="scr" id="phone">
            <img id="l-prev" alt="9:16-Vorschau"><div class="seam" id="l-seam"></div><div class="sub-demo" id="l-sub"></div>
            <div class="empty hidden" id="l-empty">Die Vorschau erscheint, sobald die Facecam erkannt ist.</div>
          </div></div>
          <div class="split" id="l-split"></div>
          <button class="btn pri wide" id="l-next" style="margin-top:14px">Weiter: Highlights${ic("arrow")}</button>
        </div>
      </div>
    </div>`;

  const scrub = $("#l-scrub");
  const load = debounce(() => { $("#l-frame").src = `${P()}/frame.jpg?t=${S.frameT}&w=1280`; refreshPreview(); }, 300);
  scrub.oninput = () => { S.frameT = +scrub.value; $("#l-t").textContent = fmtT(S.frameT); load(); };
  const detect = () => guard(async () => { onJob(await api("POST", `${P()}/detect`)); render(); });
  on("#l-detect", "click", detect); on("#l-detect2", "click", detect);
  on("#l-edit", "click", () => { S.edit = !S.edit; render(); });
  on("#l-auto", "click", () => guard(async () => { await api("PUT", `${P()}/layout`, { manual: false }); S.edit = false; await loadProject(S.cur, false); render(); }));
  on("#l-next", "click", () => go(3));
  $$(".tabs button").forEach((b) => b.onclick = () => { S.tab = b.dataset.tab; $$(".tabs button").forEach((x) => x.classList.toggle("on", x === b)); renderTab(); });
  renderTab();
  refreshPreview();
}

const flushLayout = debounce(() => guard(async () => {
  const patch = S.pending; S.pending = {};
  if (!Object.keys(patch).length) return;
  const lay = await api("PUT", `${P()}/layout`, patch);
  if (S.proj) S.proj.layout = lay;
  if (Object.keys(patch).some((k) => k !== "subtitle")) refreshPreview();
}), 350);
function setLayout(k, val) {
  const L = S.proj.layout;
  if (k === "subtitle") { S.pending.subtitle = { ...(S.pending.subtitle || {}), ...val }; L.subtitle = { ...(L.subtitle || {}), ...val }; drawSubDemo(); }
  else { S.pending[k] = val; L[k] = val; }
  flushLayout();
}

function renderTab() {
  const L = S.proj.layout || {}, sub = L.subtitle || {}, body = $("#tab-body");
  if (S.tab === "layout") {
    const fixed = !!L.top_ratio;
    const autoPct = S.prev ? S.prev.top_h / S.prev.output_height : 0.4;
    const cb = S.boxes ? S.boxes.cam.map((x) => Math.round(x)) : null;
    const preOn = (x) => (x.auto ? !fixed : fixed && Math.abs(L.top_ratio - x.v.top_ratio) < 0.005);
    body.innerHTML = `<div>
      <div class="lab">Aufteilung oben / unten</div>
      <div class="presets four">${PRESETS.map((x, i) => `<button data-pre="${i}" class="${preOn(x) ? "on" : ""}"><i style="--a:${x.a};--b:${x.b}"></i>${x.n}</button>`).join("")}</div>
      <div class="field"><label for="k-top_ratio">Facecam-Höhe <span class="val" id="v-top_ratio">${fixed ? pct(L.top_ratio) : `auto · ${pct(autoPct)}`}</span></label>
        <input type="range" id="k-top_ratio" min="0.15" max="0.7" step="0.01" value="${fixed ? L.top_ratio : autoPct.toFixed(2)}"></div>
      <p class="hint">${fixed ? "Feste Höhe. Ist das Bild unten dafür zu flach, wird es seitlich beschnitten – oder mit Unschärfe aufgefüllt." : "Automatisch: Das ganze Bild (ohne Facecam) passt in voller Breite nach unten, die Facecam bekommt den Rest."}</p>
      ${fixed ? `<div class="field"><div class="lab">Bild unten</div><div class="seg" id="cfill"><button data-v="crop" class="${L.content_fill !== "blur" ? "on" : ""}" style="flex:1">Ränder abschneiden</button><button data-v="blur" class="${L.content_fill === "blur" ? "on" : ""}" style="flex:1">Ganz + Unschärfe</button></div></div>
        ${L.content_fill !== "blur" ? slider("content_x", "Ausschnitt links / rechts", 0, 1, 0.01, L.content_x ?? 0.5) : ""}` : ""}
      ${slider("content_zoom", "Zoom ins Bild", 1, 1.8, 0.01, L.content_zoom ?? 1)}
      ${slider("subtitle_offset", "Untertitel über der Trennlinie", 0, 0.3, 0.005, L.subtitle_offset ?? 0.11)}</div><div>
      <div class="field"><div class="lab">Facecam</div>
        <div class="seg" id="camfit"><button data-v="cover" class="${L.cam_fit !== "fit" ? "on" : ""}" style="flex:1">Füllen, aufs Gesicht</button><button data-v="fit" class="${L.cam_fit === "fit" ? "on" : ""}" style="flex:1">Ganze Cam zeigen</button></div></div>
      ${slider("cam_zoom", "Zoom auf die Facecam", 1, 2.5, 0.01, L.cam_zoom ?? 1)}
      ${slider("cam_pan_x", "Ausschnitt links / rechts", -0.5, 0.5, 0.01, L.cam_pan_x ?? 0)}
      ${slider("cam_pan_y", "Ausschnitt hoch / runter", -0.5, 0.5, 0.01, L.cam_pan_y ?? 0)}
      ${cb ? `<div class="field"><div class="lab">Facecam-Box im Stream (Pixel) ${L.cam ? '<span class="pill cam" style="margin-left:6px">manuell</span>' : ""}</div>
        <div class="numbox" id="cam-num">${["X", "Y", "Breite", "Höhe"].map((n, i) => `<label><span>${n}</span><input type="number" data-i="${i}" value="${cb[i]}" step="2" min="0"></label>`).join("")}</div></div>` : ""}
      <div class="btns"><button class="btn sm ghost" id="cam-reset">${ic("reset")}Facecam-Ausschnitt zurücksetzen</button></div>
      <label class="switch"><span>Facecam nachschärfen</span><input type="checkbox" data-k="sharpen" ${L.sharpen !== false ? "checked" : ""}></label></div>`;
    $$("[data-pre]", body).forEach((b) => b.onclick = () => {
      Object.entries(PRESETS[+b.dataset.pre].v).forEach(([k, val]) => setLayout(k, val));
      renderTab();
    });
    $$("#camfit button", body).forEach((b) => b.onclick = () => { setLayout("cam_fit", b.dataset.v); $$("#camfit button", body).forEach((x) => x.classList.toggle("on", x === b)); });
    $$("#cfill button", body).forEach((b) => b.onclick = () => { setLayout("content_fill", b.dataset.v); renderTab(); });
    on("#cam-reset", "click", () => { ["cam_zoom", "cam_pan_x", "cam_pan_y"].forEach((k) => setLayout(k, k === "cam_zoom" ? 1 : 0)); renderTab(); }, body);
    const tr = $("#k-top_ratio", body);
    tr.oninput = () => { $("#v-top_ratio").textContent = pct(+tr.value); setLayout("top_ratio", +tr.value); };
    tr.onchange = () => renderTab();
    $$("#cam-num input", body).forEach((inp) => inp.onchange = () => {
      const m = S.proj.meta, b = [...S.boxes.cam], i = +inp.dataset.i;
      b[i] = Math.max(0, +inp.value || 0);
      b[2] = Math.max(40, Math.min(b[2], m.width)); b[3] = Math.max(40, Math.min(b[3], m.height));
      b[0] = Math.min(b[0], m.width - b[2]); b[1] = Math.min(b[1], m.height - b[3]);
      S.boxes.cam = b;
      saveBoxes();
    });
  } else {
    const hi = assToHex(sub.highlight_color || "&H0000FFFF&"), tx = assToHex(sub.base_color || "&H00FFFFFF&");
    body.innerHTML = `<div>
      <div class="field"><label for="s-font">Schrift</label><select id="s-font">${["Arial Black", "Impact", "Segoe UI Black", "Bahnschrift", "Montserrat", "Verdana"].map((f) => `<option ${sub.font === f ? "selected" : ""}>${f}</option>`).join("")}</select></div>
      ${slider("base_size", "Größe", 14, 40, 1, sub.base_size || 22, true)}
      ${slider("words_per_block", "Wörter pro Einblendung", 1, 6, 1, sub.words_per_block || 3, true)}</div><div>
      <div class="field"><div class="lab">Aktives Wort</div><div class="swatches" id="sw-hi">${HI_COLORS.map((c) => `<button data-c="${c}" class="${c === hi ? "on" : ""}" style="background:${c}" title="${c}"></button>`).join("")}<input type="color" value="${hi}" title="Eigene Farbe"></div></div>
      <div class="field"><div class="lab">Restlicher Text</div><div class="swatches" id="sw-tx">${TX_COLORS.map((c) => `<button data-c="${c}" class="${c === tx ? "on" : ""}" style="background:${c}" title="${c}"></button>`).join("")}<input type="color" value="${tx}" title="Eigene Farbe"></div></div>
      <label class="switch"><span>GROSSBUCHSTABEN</span><input type="checkbox" id="s-upper" ${sub.uppercase !== false ? "checked" : ""}></label></div>`;
    on("#s-font", "change", (e) => setLayout("subtitle", { font: e.target.value }), body);
    on("#s-upper", "change", (e) => setLayout("subtitle", { uppercase: e.target.checked }), body);
    const sw = (id, key) => {
      const root = $(id, body);
      const pick = (c) => { setLayout("subtitle", { [key]: hexToAss(c) }); $$("button", root).forEach((b) => b.classList.toggle("on", b.dataset.c === c)); };
      $$("button", root).forEach((b) => b.onclick = () => pick(b.dataset.c));
      $("input", root).oninput = (e) => pick(e.target.value);
    };
    sw("#sw-hi", "highlight_color"); sw("#sw-tx", "base_color");
  }
  $$("input[data-k]", body).forEach((el) => {
    const h = () => {
      const k = el.dataset.k, val = el.type === "checkbox" ? el.checked : +el.value;
      if ($(`#v-${k}`)) $(`#v-${k}`).textContent = FMT[k](val);
      setLayout(k, val);
    };
    if (el.type === "checkbox") el.onchange = h; else el.oninput = h;
  });
  $$("input[data-s]", body).forEach((el) => el.oninput = () => {
    const k = el.dataset.s, val = +el.value;
    $(`#v-${k}`).textContent = FMT[k](val);
    setLayout("subtitle", k === "base_size" ? { base_size: val, highlight_size: val + 3 } : { [k]: val });
  });
  finish(body);
}

async function refreshPreview() {
  if (!S.proj || S.step !== 2) return;
  let meta;
  try { meta = await api("GET", `${P()}/preview_meta`); } catch (e) { return; }
  if (S.step !== 2 || !$("#l-prev")) return;
  S.prev = meta.missing ? null : meta;
  $("#l-empty").classList.toggle("hidden", !!S.prev);
  drawBoxes();
  if (S.prev && S.tab === "layout" && $("#tab-body") && !$("#cam-num")) renderTab();
  if (S.prev && !(S.proj.layout || {}).top_ratio && $("#v-top_ratio")) {
    const ap = S.prev.top_h / S.prev.output_height;
    $("#v-top_ratio").textContent = `auto · ${pct(ap)}`;
    if (document.activeElement !== $("#k-top_ratio")) $("#k-top_ratio").value = ap.toFixed(2);
  }
  if (!S.prev) { $("#l-prev").removeAttribute("src"); $("#l-seam").style.display = "none"; $("#l-sub").innerHTML = ""; return; }
  $("#l-seam").style.display = "";
  $("#l-seam").style.top = `${(S.prev.top_h / S.prev.output_height) * 100}%`;
  $("#l-split").innerHTML = `<span><i style="background:var(--cam)"></i>Facecam ${Math.round((S.prev.top_h / S.prev.output_height) * 100)}%</span><span><i style="background:var(--content)"></i>Bild ${Math.round(((S.prev.output_height - S.prev.top_h) / S.prev.output_height) * 100)}%</span><span>${S.prev.output_width}×${S.prev.output_height}</span>`;
  drawSubDemo();
  const img = $("#l-prev");
  img.classList.add("loading");
  img.onload = () => img.classList.remove("loading");
  img.src = `${P()}/preview.jpg?t=${S.frameT}&_=${Date.now()}`;
}

function drawSubDemo() {
  const el = $("#l-sub"); if (!el || !S.prev) return;
  const sub = (S.proj.layout || {}).subtitle || {};
  const words = ["DAS", "IST", "JA", "KOMPLETT", "KRANK", "BRUDER"].slice(0, sub.words_per_block || 3);
  const scrH = $("#phone").clientHeight;
  const base = ((sub.base_size || 22) / 640) * scrH;
  const hi = ((sub.highlight_size || (sub.base_size || 22) + 3) / 640) * scrH;
  const o = Math.max(1, ((sub.outline_thickness || 2.5) / 640) * scrH);
  const shadow = [[o, 0], [-o, 0], [0, o], [0, -o], [o, o], [-o, -o], [o, -o], [-o, o]].map(([x, y]) => `${x}px ${y}px 0 #000`).join(",");
  el.style.top = `${(S.prev.subtitle_y / S.prev.output_height) * 100}%`;
  el.style.fontFamily = `"${sub.font || "Arial Black"}", "Arial Black", sans-serif`;
  el.style.fontWeight = "900";
  el.style.textShadow = shadow;
  el.innerHTML = words.map((w, i) => {
    const t = sub.uppercase === false ? w.charAt(0) + w.slice(1).toLowerCase() : w;
    const act = i === 1 || words.length === 1;
    return `<span style="font-size:${act ? hi : base}px;color:${assToHex(act ? sub.highlight_color || "&H0000FFFF&" : sub.base_color || "&H00FFFFFF&")}">${t}</span>`;
  }).join(" ");
}

function drawBoxes() {
  const wrap = $("#boxes"); if (!wrap) return;
  const m = S.proj.meta;
  if (!S.prev) { wrap.innerHTML = ""; return; }
  S.boxes = { cam: [...S.prev.cam], content: [...S.prev.content] };
  const pos = (b) => `left:${(b[0] / m.width) * 100}%;top:${(b[1] / m.height) * 100}%;width:${(b[2] / m.width) * 100}%;height:${(b[3] / m.height) * 100}%`;
  const hs = ["nw", "n", "ne", "e", "se", "s", "sw", "w"].map((h) => `<div class="h ${h}"></div>`).join("");
  wrap.innerHTML = `
    <div class="box content ${S.edit ? "edit" : ""}" data-b="content" style="${pos(S.boxes.content)}"><span class="tag">BILD</span>${hs}</div>
    <div class="box cam ${S.edit ? "edit" : ""}" data-b="cam" style="${pos(S.boxes.cam)}"><span class="tag">FACECAM</span>${hs}</div>`;
  if (S.edit) $$(".box", wrap).forEach(bindBoxDrag);
  syncCamNums();
}

function syncCamNums() {
  if (!S.boxes) return;
  $$("#cam-num input").forEach((inp) => { if (document.activeElement !== inp) inp.value = Math.round(S.boxes.cam[+inp.dataset.i]); });
}

function saveBoxes() {
  guard(async () => {
    S.proj.layout = await api("PUT", `${P()}/layout`, { cam: S.boxes.cam, content: S.boxes.content });
    refreshPreview();
  });
}

function bindBoxDrag(el) {
  const key = el.dataset.b;
  el.onpointerdown = (ev) => {
    ev.preventDefault(); ev.stopPropagation();
    const m = S.proj.meta, stage = $("#stage").getBoundingClientRect();
    const kx = m.width / stage.width, ky = m.height / stage.height;
    const start = [...S.boxes[key]], x0 = ev.clientX, y0 = ev.clientY;
    const handle = ev.target.classList.contains("h") ? [...ev.target.classList].find((c) => /^(n|s|e|w|nw|ne|sw|se)$/.test(c)) : null;
    el.setPointerCapture(ev.pointerId);
    el.onpointermove = (e) => {
      const dx = (e.clientX - x0) * kx, dy = (e.clientY - y0) * ky;
      let [x, y, w, h] = start;
      if (!handle) { x += dx; y += dy; } else {
        if (handle.includes("w")) { x += dx; w -= dx; }
        if (handle.includes("e")) w += dx;
        if (handle.includes("n")) { y += dy; h -= dy; }
        if (handle.includes("s")) h += dy;
      }
      w = Math.max(40, Math.min(w, m.width)); h = Math.max(40, Math.min(h, m.height));
      x = Math.max(0, Math.min(x, m.width - w)); y = Math.max(0, Math.min(y, m.height - h));
      S.boxes[key] = [x, y, w, h];
      Object.assign(el.style, { left: `${(x / m.width) * 100}%`, top: `${(y / m.height) * 100}%`, width: `${(w / m.width) * 100}%`, height: `${(h / m.height) * 100}%` });
      if (key === "cam") syncCamNums();
    };
    el.onpointerup = el.onpointercancel = () => {
      el.onpointermove = null; el.onpointerup = null; el.onpointercancel = null;
      if (S.boxes[key].every((v, i) => Math.abs(v - start[i]) < 0.5)) return;  // just a click
      saveBoxes();
    };
  };
}

/* ---------- Schritt 3: Highlights ---------- */

async function viewHype(v) {
  const p = S.proj, busy = jobBusy("hype");
  if (!p.hype) {
    v.innerHTML = `<div class="card"><div class="empty-state"><div class="big-ic">${ic("flame")}</div>
      <h2>${busy ? "Lautstärke wird analysiert…" : "Wo war im Stream etwas los?"}</h2>
      <p>Die Analyse misst die Lautstärke über den ganzen Stream und markiert Stellen, die deutlich lauter sind als das Gerede drumherum – Schreien, Lachflashs, Rage. Die KI bekommt sie bei der Produktion als Hinweis. Optional: sie läuft bei der Produktion ohnehin mit.</p>
      <div class="btns" style="justify-content:center"><button class="btn pri lg" id="h-run" ${anyBusy() ? "disabled" : ""}>${ic("flame")}Analyse starten</button>
      <button class="btn lg ghost" id="h-next">Überspringen${ic("arrow")}</button></div>
      <p class="hint">Dauert bei einem 5-Stunden-Stream etwa 1–2 Minuten.</p></div></div>`;
    bindHypeButtons();
    return;
  }
  v.innerHTML = '<div class="card"><div class="sub">Lade Zeitleiste…</div></div>';
  const [hype, clips] = await Promise.all([api("GET", `${P()}/hype`), api("GET", `${P()}/clips`)]);
  S.hype = hype;
  if (S.step !== 3 || hype.missing) return;
  const dur = (p.meta || {}).duration || hype.curve.length * hype.hop;
  const top = [...hype.events].sort((a, b) => b.excess - a.excess).slice(0, 12);
  const inClip = (t) => clips.some((c) => t >= c.start && t <= c.end);
  v.innerHTML = `
    <div class="card">
      <div class="bar-head"><h2>Hype-Zeitleiste</h2><span class="pill hype">${ic("flame")}${hype.events.length} Momente</span>
        <span class="pill brand">${clips.length} Clips</span><div class="grow"></div>
        <button class="btn sm" id="h-run" ${anyBusy() ? "disabled" : ""}>${ic("reset")}Neu analysieren</button>
        <button class="btn pri sm" id="h-next">Weiter: Produktion${ic("arrow")}</button></div>
      <div class="hype-wrap"><canvas class="hype" id="h-cv"></canvas></div>
      <div class="legend"><span><i style="background:#5a5a70"></i>Lautstärke</span><span><i style="background:var(--hype)"></i>Hype-Moment</span><span><i style="background:var(--brand)"></i>Clip</span><span>Klick in die Kurve zeigt das Bild an der Stelle.</span></div>
    </div>
    <div class="cols" style="margin-top:16px">
      <div class="card"><div class="bar-head"><h2>Lauteste Momente</h2><div class="grow"></div><span class="sub small">Lautstärke über der Umgebung</span></div>
        <div class="moments">${top.map((e) => `
          <div class="moment" data-t="${e.t}"><div class="im" style="background-image:url('${P()}/frame.jpg?t=${Math.max(0, e.t - 0.5)}&w=320')"></div>
          <div class="tx"><b>${fmtT(e.t)}</b><span>+${e.excess.toFixed(1)} dB${inClip(e.t) ? " · Clip" : ""}</span></div></div>`).join("") || '<div class="sub">Keine auffälligen Momente.</div>'}</div></div>
      <div class="card sticky"><h2 id="h-pos">Bild</h2><div class="stage"><img id="h-frame" alt=""></div>
        <p class="hint">Liegt ein lauter Moment in keinem Clip, kann eine neue KI-Auswahl (Schritt 4) mit mehr Clips helfen.</p></div>
    </div>`;
  bindHypeButtons();
  const cv = $("#h-cv");
  let mark;
  const draw = () => {
    const r = cv.getBoundingClientRect(), dpr = devicePixelRatio || 1;
    if (!r.width) return;
    cv.width = r.width * dpr; cv.height = r.height * dpr;
    const g = cv.getContext("2d"); g.scale(dpr, dpr);
    const W = r.width, H = r.height, c = hype.curve, base = H - 18;
    const valid = c.filter((x) => x > -80), lo = Math.min(...valid), hi = Math.max(...c);
    const y = (vv) => base - 4 - ((Math.max(vv, lo) - lo) / (hi - lo || 1)) * (base - 22);
    g.fillStyle = "rgba(145,70,255,.25)";
    for (const cl of clips) g.fillRect((cl.start / dur) * W, 0, Math.max(3, ((cl.end - cl.start) / dur) * W), base);
    g.beginPath(); g.moveTo(0, base);
    c.forEach((vv, i) => g.lineTo((i / (c.length - 1)) * W, y(vv)));
    g.lineTo(W, base); g.closePath();
    const grad = g.createLinearGradient(0, 0, 0, base); grad.addColorStop(0, "#6a6a82"); grad.addColorStop(1, "#1c1c24");
    g.fillStyle = grad; g.fill();
    for (const e of hype.events) {
      const x = (e.t / dur) * W;
      g.fillStyle = `rgba(255,107,74,${Math.min(1, 0.4 + e.excess / 20)})`;
      g.fillRect(x - 1, 10, 2, base - 10);
      g.beginPath(); g.arc(x, 10, 3.5, 0, 7); g.fill();
    }
    if (mark !== undefined) { g.fillStyle = "#fff"; g.fillRect((mark / dur) * W - 1, 0, 2, base); }
    g.fillStyle = "#8a8a98"; g.font = "11px Consolas, monospace"; g.textBaseline = "bottom";
    const ticks = Math.max(3, Math.min(10, Math.floor(W / 110)));
    for (let i = 0; i <= ticks; i++) { g.textAlign = i === 0 ? "left" : i === ticks ? "right" : "center"; g.fillText(fmtT((dur * i) / ticks), (W * i) / ticks, H); }
  };
  const show = (t) => {
    mark = t; draw();
    $("#h-frame").src = `${P()}/frame.jpg?t=${t}&w=960`;
    $("#h-pos").textContent = `Bild bei ${fmtT(t)}`;
    $$(".moment").forEach((el) => el.classList.toggle("on", Math.abs(+el.dataset.t - t) < 0.01));
  };
  const hypeObserver = new ResizeObserver(() => draw());
  hypeObserver.observe(cv);
  cv.onclick = (e) => { const r = cv.getBoundingClientRect(); show(((e.clientX - r.left) / r.width) * dur); };
  $$(".moment").forEach((el) => el.onclick = () => show(+el.dataset.t));
  if (top[0]) show(top[0].t); else draw();
}
function bindHypeButtons() {
  on("#h-run", "click", () => guard(async () => { onJob(await api("POST", `${P()}/hype`)); render(); }));
  on("#h-next", "click", () => go(4));
}

/* ---------- Schritt 4: Produktion ---------- */

const MODES = [
  ["", "play", "Fortsetzen", "Vorhandenes wiederverwenden, nur Fehlendes erzeugen"],
  ["render", "phone", "Nur neu rendern", "Nach Änderungen an Layout oder Untertiteln"],
  ["cut", "cut", "Neu schneiden", "Nach geänderten Start-/Endzeiten"],
  ["ai", "spark", "Neue KI-Auswahl", "Komplett neue Clips – ersetzt die bisherigen"],
];

function viewRun(v) {
  const p = S.proj, d = p.run_defaults || {};
  const busy = anyBusy(), mine = !!(S.job && S.job.project === p.name && S.job.kind === "pipeline");
  const st = S.settings || {};
  const f = S.runForm[p.name] = S.runForm[p.name] || { clips: d.clips || 8, min: d.min || 20, max: d.max || 60, language: d.language ?? "de", redo: p.recut_needed ? "cut" : "" };
  const perfTxt = { eco: "Schonend: CPU & GPU nachrangig – zocken geht nebenbei", balanced: "Mittel: CPU & GPU leicht reduziert", full: "Voll: alle Kerne" }[st.performance || "eco"];
  const running = mine && S.job.status === "running";
  v.innerHTML = `
    ${p.recut_needed ? `<div class="banner warn">${ic("cut")}<div class="grow">Clip-Zeiten wurden geändert. Mit <b>Neu schneiden</b> werden die Videos angepasst.</div></div>` : ""}
    <div class="cols">
      <div class="card">
        <div class="bar-head"><h2>Pipeline</h2><div class="grow"></div>${mine ? `<span class="pill ${running ? "brand" : S.job.status === "done" ? "ok" : ""}">${{ running: "läuft", done: "fertig", failed: "Fehler", cancelled: "abgebrochen" }[S.job.status]} · ${fmtT(S.job.elapsed)}</span>` : ""}</div>
        ${!busy && p.clips ? `<div class="banner">${ic("check")}<div class="grow"><b>${p.clips} Clips sind fertig.</b> Ansehen, Titel und Schnitt feilen in Schritt 5.</div><button class="btn pri sm" id="r-see">Zu den Clips${ic("arrow")}</button></div>` : ""}
        <div class="pipeline" id="pipe">${Object.entries(STEP_INFO).map(([k, [t, dsc, icn]]) => `
          <div class="pnode ${!mine && p.clips ? "done" : ""}" data-k="${k}"><div class="c">${ic(icn)}</div>
            <div class="t"><b>${t}</b><span>${dsc}</span><div class="mini hidden"><i></i></div></div><div class="pr"></div></div>`).join("")}</div>
        <details class="log" ${running || (mine && S.job.status === "failed") ? "open" : ""} style="margin-top:12px"><summary>${ic("terminal")}Live-Protokoll</summary>
          <div class="console" id="run-console" data-live></div></details>
      </div>
      <div class="card sticky">
        <h2>Auftrag</h2>
        <div class="field"><div class="lab">Anzahl Clips</div>
          <div class="count"><button class="btn" id="r-minus" aria-label="weniger">−</button><b id="r-clips">${f.clips}</b><button class="btn" id="r-plus" aria-label="mehr">+</button>
          <input type="range" id="r-clips-r" min="1" max="40" value="${f.clips}" style="flex:1"></div></div>
        <div class="grid2">
          <div class="field"><label for="r-min">Min. Länge (s)</label><input type="number" id="r-min" min="5" max="180" value="${f.min}"></div>
          <div class="field"><label for="r-max">Max. Länge (s)</label><input type="number" id="r-max" min="10" max="300" value="${f.max}"></div>
        </div>
        <div class="field"><label for="r-lang">Sprache im Stream</label><select id="r-lang">${[["de", "Deutsch"], ["en", "Englisch"], ["", "automatisch erkennen"]].map(([c, n]) => `<option value="${c}" ${f.language === c ? "selected" : ""}>${n}</option>`).join("")}</select></div>
        <div class="lab">Was soll passieren?</div>
        <div class="modes">${MODES.map(([k, icn, t, dsc]) => `<div class="mode ${f.redo === k ? "on" : ""}" data-m="${k}"><div class="ic">${ic(icn)}</div><b>${t}</b><span>${dsc}</span></div>`).join("")}</div>
        <p class="hint" style="margin:-4px 0 14px">${perfTxt}${st.performance !== "full" ? `, max. ${st.cores || "?"} Kerne` : ""}. Oben rechts umschaltbar – wirkt sofort, auch während es läuft.</p>
        ${running ? `<button class="btn danger lg wide" id="r-stop">${ic("stop")}Auftrag abbrechen</button>`
          : `<button class="btn pri lg wide" id="r-go" ${busy ? "disabled" : ""}>${busy ? "Anderer Auftrag läuft…" : `${ic("spark")}Clips erstellen`}</button>`}
      </div>
    </div>`;
  renderConsoles();
  if (mine) updatePipe(S.job);
  const setClips = (n) => { f.clips = Math.max(1, Math.min(40, n)); $("#r-clips").textContent = f.clips; const r = $("#r-clips-r"); r.value = f.clips; fillRange(r); };
  on("#r-minus", "click", () => setClips(f.clips - 1));
  on("#r-plus", "click", () => setClips(f.clips + 1));
  on("#r-clips-r", "input", (e) => { fillRange(e.target); setClips(+e.target.value); });
  on("#r-min", "change", (e) => (f.min = +e.target.value));
  on("#r-max", "change", (e) => (f.max = +e.target.value));
  on("#r-lang", "change", (e) => (f.language = e.target.value));
  $$(".mode").forEach((el) => el.onclick = () => { f.redo = el.dataset.m; $$(".mode").forEach((x) => x.classList.toggle("on", x === el)); });
  on("#r-see", "click", () => go(5));
  on("#r-go", "click", () => guard(async () => {
    if (f.min >= f.max) throw new Error("Die Mindestlänge muss kleiner als die Maximallänge sein");
    if (f.redo === "ai" && p.clips && !confirm("Alle bisherigen Clips dieses Projekts werden ersetzt. Fortfahren?")) return;
    const job = await api("POST", `${P()}/run`, { clips: f.clips, min: f.min, max: f.max, language: f.language, redo: f.redo });
    S.lastJobId = null; onJob(job); render();
  }));
  on("#r-stop", "click", () => guard(async () => { if (confirm("Laufenden Auftrag abbrechen?")) await api("POST", "/api/job/cancel"); }));
}

function updatePipe(job) {
  const keys = job.steps.map((s) => s[0]), cur = keys.indexOf(job.step), pr = job.progress || {};
  $$("#pipe .pnode").forEach((n) => {
    const k = n.dataset.k, i = keys.indexOf(k);
    const act = job.status === "running" && k === job.step;
    const fail = job.status === "failed" && k === job.step;
    const done = !act && !fail && (job.done_steps.includes(k) || job.step === "done" || job.status === "done" || (cur > -1 && i < cur));
    n.classList.toggle("done", done);
    n.classList.toggle("on", act);
    n.classList.toggle("fail", fail);
    $(".pr", n).textContent = act && pr.total ? `${pr.cur}/${pr.total}` : act ? "läuft…" : fail ? "Fehler" : "";
    const mini = $(".mini", n);
    mini.classList.toggle("hidden", !(act && pr.total));
    if (act && pr.total) $("i", mini).style.width = `${(pr.cur / pr.total) * 100}%`;
  });
}

/* ---------- Schritt 5: Clips ---------- */

const scoreCol = (sc) => (sc >= 90 ? "var(--ok)" : sc >= 75 ? "var(--warn)" : "#b0b0bc");
const MODE_TXT = { stack: "Facecam oben", fullcam: "Vollbild-Cam", content: "Nur Inhalt" };
function sortedClips() {
  const c = [...S.clips];
  return S.sort === "time" ? c.sort((a, b) => a.start - b.start) : c.sort((a, b) => (+b.score || 0) - (+a.score || 0));
}

async function viewClips(v) {
  const p = S.proj;
  if (S.clipsFor !== p.name) v.innerHTML = '<div class="sub">Lade Clips…</div>';
  S.clips = await api("GET", `${P()}/clips`); S.clipsFor = p.name;
  if (S.step !== 5 || !v.isConnected) return;
  if (!S.clips.length) {
    v.innerHTML = `<div class="card"><div class="empty-state"><div class="big-ic">${ic("phone")}</div><h2>Noch keine Clips</h2>
      <p>Starte die Produktion – danach erscheinen hier alle Clips zum Ansehen und Feilen.</p><button class="btn pri lg" id="c-go">${ic("spark")}Zur Produktion</button></div></div>`;
    on("#c-go", "click", () => go(4));
    return;
  }
  const ready = S.clips.filter((c) => c.video);
  const total = S.clips.reduce((a, c) => a + c.duration, 0);
  const avg = Math.round(S.clips.reduce((a, c) => a + (+c.score || 0), 0) / S.clips.length);
  const hype = S.clips.reduce((a, c) => a + (c.hype || 0), 0);
  const rank = Object.fromEntries([...S.clips].sort((a, b) => (+b.score || 0) - (+a.score || 0)).map((c, i) => [c.index, i + 1]));
  v.innerHTML = `
    ${p.recut_needed ? `<div class="banner warn">${ic("cut")}<div class="grow"><b>Zeiten geändert.</b> Die Videos zeigen noch die alten Schnitte.</div><button class="btn pri sm" id="c-recut">${ic("cut")}Jetzt neu schneiden</button></div>` : ""}
    <div class="figs">
      <div class="fig"><b>${ready.length}</b><span>fertige Clips</span></div>
      <div class="fig"><b style="color:${scoreCol(avg)}">${avg}</b><span>Ø KI-Score</span></div>
      <div class="fig"><b>${fmtT(total)}</b><span>Gesamtlänge</span></div>
      <div class="fig"><b style="color:var(--hype)">${p.hype ? hype : "–"}</b><span>${p.hype ? "Hype-Momente in Clips" : "Hype-Analyse noch nicht gelaufen"}</span></div>
    </div>
    <div class="toolbar">
      <div class="seg" id="c-sort"><button data-s="score" class="${S.sort === "score" ? "on" : ""}">Beste zuerst</button><button data-s="time" class="${S.sort === "time" ? "on" : ""}">Chronologisch</button></div>
      <div class="grow sub small">Maus drüber = Vorschau · Klick öffnet das Clip-Studio</div>
      <button class="btn sm" id="c-open">${ic("folder")}Ordner öffnen</button>
    </div>
    <div class="clips">${sortedClips().map((c) => {
      const sc = +c.score || 0;
      return `<div class="clip" data-i="${c.index}">
        <div class="th" ${c.video ? `style="background-image:url('${P()}/clips/${c.index}/thumb.jpg?v=${c.size}')"` : ""}>
          ${c.video ? "" : '<div class="novid">noch nicht gerendert</div>'}
          <span class="score" style="background:${scoreCol(sc)}">${sc}</span><span class="rank">#${rank[c.index]}</span>
          <div class="ov"><span>${ic("clock")} ${Math.round(c.duration)} s</span>${c.hype ? `<span style="color:var(--hype)">${ic("flame")} ${c.hype}</span>` : "<span></span>"}</div>
        </div>
        <div class="nm">${esc(c.title)}</div><div class="tm">${fmtT(c.start)} – ${fmtT(c.end)}</div></div>`;
    }).join("")}</div>`;
  on("#c-open", "click", () => guard(() => api("POST", `${P()}/open?sub=burned_sub`)));
  on("#c-recut", "click", () => { S.runForm[p.name] = { ...(S.runForm[p.name] || p.run_defaults), redo: "cut" }; go(4); });
  $$("#c-sort button").forEach((b) => b.onclick = () => { S.sort = b.dataset.s; viewClips(v); });
  $$(".clip").forEach((card) => {
    const c = S.clips.find((x) => x.index === +card.dataset.i);
    card.onclick = () => openStudio(c.index);
    if (!c.video) return;
    let vid, t;
    card.onmouseenter = () => { t = setTimeout(() => {
      vid = document.createElement("video");
      Object.assign(vid, { muted: true, autoplay: true, loop: true, playsInline: true, src: `${P()}/file?path=${enc(c.video)}#t=1` });
      $(".th", card).prepend(vid);
    }, 350); };
    card.onmouseleave = () => { clearTimeout(t); if (vid) { vid.pause(); vid.removeAttribute("src"); vid.load(); vid.remove(); vid = null; } };
  });
}

/* Clip-Studio: großer Player, Titel, Trimmen direkt im Stream */
async function openStudio(index) {
  const list = sortedClips();
  let pos = list.findIndex((c) => c.index === index);
  if (pos < 0) return;
  if (!S.hype && S.proj.hype) S.hype = await api("GET", `${P()}/hype`).catch(() => null);
  const m = modal("", "xl");
  const dur = (S.proj.meta || {}).duration || 0;
  let c, st, en, win, srcVid, stopAt = null;

  const keyNav = (e) => {
    if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
    if (e.key === "ArrowRight") step(1); else if (e.key === "ArrowLeft") step(-1);
  };
  document.addEventListener("keydown", keyNav);
  m.onClose = () => { document.removeEventListener("keydown", keyNav); if (S.step === 5) viewClips($("#view")); };

  function step(d) { const n = pos + d; if (n < 0 || n >= list.length) return; pos = n; show(); }
  const dirty = () => Math.abs(st - c.start) > 0.05 || Math.abs(en - c.end) > 0.05 || $("#st-title", m.win).value.trim() !== c.title;

  function show() {
    $$("video", m.win).forEach((vd) => { vd.pause(); vd.removeAttribute("src"); vd.load(); });
    c = list[pos]; st = c.start; en = c.end; stopAt = null;
    const pad = Math.max(12, (en - st) * 0.4);
    win = [Math.max(0, st - pad), Math.min(dur || en + pad, en + pad)];
    const sc = +c.score || 0;
    const hy = ((S.hype || {}).events || []).filter((e) => e.t >= win[0] && e.t <= win[1]);
    m.win.innerHTML = `
      <div class="head"><h2>Clip-Studio <span class="sub" style="font-weight:500">· ${pos + 1} von ${list.length}</span></h2>
        <button class="btn sm ghost" id="st-prev" ${pos ? "" : "disabled"} title="Vorheriger Clip (←)">${ic("left")}</button>
        <button class="btn sm ghost" id="st-next" ${pos < list.length - 1 ? "" : "disabled"} title="Nächster Clip (→)">${ic("right")}</button>
        <button class="btn sm ghost" data-close title="Schließen (Esc)">${ic("x")}</button></div>
      <div class="studio">
        <div class="player">${c.video ? `<video id="st-vid" controls autoplay src="${P()}/file?path=${enc(c.video)}"></video>` : '<div class="empty-state sub">Noch nicht gerendert</div>'}</div>
        <div class="side">
          <div class="field" style="margin:0"><label for="st-title">Titel</label><textarea id="st-title" rows="2" maxlength="120">${esc(c.title)}</textarea></div>
          <div class="row"><span class="pill" style="background:${scoreCol(sc)};color:#0c0c0f">KI-Score ${sc}</span>
            ${c.hype ? `<span class="pill hype">${ic("flame")}${c.hype} Hype</span>` : ""}${c.mode ? `<span class="pill">${MODE_TXT[c.mode] || esc(c.mode)}</span>` : ""}
            ${c.size ? `<span class="pill">${ic("film")}${fmtB(c.size)}</span>` : ""}</div>
          ${c.reasoning ? `<div class="why"><b style="color:var(--text)">Warum die KI ihn gewählt hat:</b> ${esc(c.reasoning)}</div>` : ""}
          <div class="cutbox">
            <div class="bar-head" style="margin-bottom:8px"><h2 style="margin:0">Schnitt im Stream</h2><div class="grow"></div>
              <button class="btn sm" id="st-play">${ic("play")}Ausschnitt abspielen</button>
              <button class="btn sm ghost" id="st-reset">${ic("reset")}Zurücksetzen</button></div>
            <div class="src"><video id="st-src" preload="metadata" src="${P()}/file?path=input.mp4#t=${st.toFixed(1)}"></video></div>
            <div class="trim" id="st-trim" style="margin-top:8px"><div class="strip">${Array.from({ length: 8 }, (_, i) => `<div style="background-image:url('${P()}/frame.jpg?t=${(win[0] + ((i + 0.5) / 8) * (win[1] - win[0])).toFixed(1)}&w=160')"></div>`).join("")}</div>
              ${hy.map((e) => `<div class="hy" style="left:${((e.t - win[0]) / (win[1] - win[0])) * 100}%"></div>`).join("")}
              <div class="sel" id="st-sel"><div class="hd a" data-h="a"></div><div class="hd b" data-h="b"></div></div><div class="play" id="st-ph"></div></div>
            <div class="trim-nums">
              <div class="nudge"><button data-n="a-0.5" title="Start 0,5 s früher">−</button><b id="st-a"></b><button data-n="a+0.5" title="Start 0,5 s später">+</button></div>
              <span class="pill" id="st-len"></span>
              <div class="nudge"><button data-n="b-0.5" title="Ende 0,5 s früher">−</button><b id="st-b"></b><button data-n="b+0.5" title="Ende 0,5 s später">+</button></div>
            </div>
            <p class="hint">Griffe ziehen oder ± nutzen. Klick in die Leiste spult das Quellvideo. Geänderte Zeiten werden beim nächsten <b>Neu schneiden</b> übernommen.</p>
          </div>
          <div class="btns st-foot">
            <button class="btn pri" id="st-save" disabled>${ic("check")}Speichern</button>
            ${c.video ? `<a class="btn" href="${P()}/file?path=${enc(c.video)}" download>${ic("download")}Download</a>` : ""}
            <div class="grow"></div>
            <button class="btn danger" id="st-del">${ic("trash")}Löschen</button>
          </div>
        </div>
      </div>`;
    srcVid = $("#st-src", m.win);
    drawTrim();
    on("#st-prev", "click", () => step(-1), m.win);
    on("#st-next", "click", () => step(1), m.win);
    $$("[data-close]", m.win).forEach((b) => b.onclick = m.close);
    $("#st-title", m.win).oninput = () => { $("#st-save", m.win).disabled = !dirty(); };
    on("#st-reset", "click", () => { st = c.start; en = c.end; $("#st-title", m.win).value = c.title; drawTrim(); }, m.win);
    on("#st-play", "click", () => { const vd = $("#st-vid", m.win); if (vd) vd.pause(); srcVid.currentTime = st; stopAt = en; srcVid.play(); }, m.win);
    srcVid.ontimeupdate = () => {
      const ph = $("#st-ph", m.win); if (!ph) return;
      ph.style.left = `${((srcVid.currentTime - win[0]) / (win[1] - win[0])) * 100}%`;
      if (stopAt !== null && srcVid.currentTime >= stopAt) { srcVid.pause(); stopAt = null; }
    };
    srcVid.onerror = () => { const s = $(".src", m.win); if (s) s.innerHTML = '<div class="empty-state sub small">Das Quellvideo kann im Browser nicht abgespielt werden – die Vorschaubilder unten zeigen den Ausschnitt.</div>'; };
    $$("[data-n]", m.win).forEach((b) => b.onclick = () => {
      const h = b.dataset.n[0], d = parseFloat(b.dataset.n.slice(1));
      if (h === "a") st = Math.max(0, Math.min(en - 2, st + d)); else en = Math.max(st + 2, Math.min(dur || 1e9, en + d));
      drawTrim(); if (srcVid.readyState) srcVid.currentTime = h === "a" ? st : Math.max(st, en - 3);
    });
    const trim = $("#st-trim", m.win);
    const tAt = (x) => { const r = trim.getBoundingClientRect(); return win[0] + Math.max(0, Math.min(1, (x - r.left) / r.width)) * (win[1] - win[0]); };
    trim.onpointerdown = (ev) => {
      const h = ev.target.dataset.h;
      if (!h) { if (srcVid.readyState) { stopAt = null; srcVid.currentTime = tAt(ev.clientX); } return; }
      ev.preventDefault(); trim.setPointerCapture(ev.pointerId);
      trim.onpointermove = (e) => {
        const t = Math.round(tAt(e.clientX) * 10) / 10;
        if (h === "a") st = Math.min(t, en - 2); else en = Math.max(t, st + 2);
        drawTrim(); if (srcVid.readyState) srcVid.currentTime = h === "a" ? st : en;
      };
      trim.onpointerup = () => { trim.onpointermove = null; trim.onpointerup = null; };
    };
    on("#st-save", "click", () => guard(async () => {
      const title = $("#st-title", m.win).value.trim();
      const r = await api("PUT", `${P()}/segments`, [{ index: c.index, title, start: st, end: en }]);
      Object.assign(c, { title, start: st, end: en, duration: en - st });
      toast(r.recut_needed ? "Gespeichert – unter Produktion „Neu schneiden“ starten, damit das Video passt" : "Gespeichert");
      if (r.recut_needed) S.proj.recut_needed = true;
      $("#st-save", m.win).disabled = true;
    }), m.win);
    on("#st-del", "click", () => guard(async () => {
      if (!confirm(`Clip "${c.title}" löschen?`)) return;
      await api("DELETE", `${P()}/clips/${c.index}`);
      toast("Clip gelöscht");
      list.splice(pos, 1); S.clips = S.clips.filter((x) => x.index !== c.index);
      await loadProject(S.cur, false); await loadProjects();
      if (!list.length) { m.close(); return; }
      pos = Math.min(pos, list.length - 1); show();
    }), m.win);
  }
  function drawTrim() {
    const sel = $("#st-sel", m.win); if (!sel) return;
    const L = win[1] - win[0];
    sel.style.left = `${((st - win[0]) / L) * 100}%`;
    sel.style.width = `${((en - st) / L) * 100}%`;
    $("#st-a", m.win).textContent = fmtT(st, true);
    $("#st-b", m.win).textContent = fmtT(en, true);
    $("#st-len", m.win).textContent = `${(en - st).toFixed(1)} s`;
    $("#st-save", m.win).disabled = !dirty();
  }
  show();
}

/* ===================================================================== */
/* Dialoge                                                                */
/* ===================================================================== */

function modal(html, size = "") {
  const root = $("#modal-root");
  root.innerHTML = `<div class="modal"><div class="win ${size}">${html}</div></div>`;
  const ctl = { root, win: $(".win", root), onClose: null };
  const onKey = (e) => { if (e.key === "Escape") ctl.close(); };
  ctl.close = () => {
    $$("video", root).forEach((vd) => { vd.pause(); vd.removeAttribute("src"); vd.load(); });
    root.innerHTML = ""; document.removeEventListener("keydown", onKey);
    if (ctl.onClose) ctl.onClose();
  };
  document.addEventListener("keydown", onKey);
  $(".modal", root).onmousedown = (e) => { if (e.target.classList.contains("modal")) ctl.close(); };
  $$("[data-close]", root).forEach((b) => b.onclick = ctl.close);
  return ctl;
}

function fileBrowser(onPick) {
  const m = modal(`<div class="head"><h2>Videodatei wählen</h2><button class="btn sm ghost" data-close>${ic("x")}</button></div>
    <div class="path" id="fb-path"></div><div class="fl" id="fb-list"></div>`);
  const goDir = (path) => guard(async () => {
    const r = await api("GET", `/api/browse?path=${enc(path)}`);
    $("#fb-path", m.root).textContent = r.path || "Orte";
    const rows = [];
    if (r.path) rows.push(`<div data-d="${esc(r.parent || "")}">${ic("up")}<span>Eine Ebene höher</span></div>`);
    r.dirs.forEach((d) => rows.push(`<div data-d="${esc(d.path)}">${ic("folder")}<span>${esc(d.name)}</span></div>`));
    r.files.forEach((f) => rows.push(`<div data-f="${esc(f.path)}">${ic("film")}<span>${esc(f.name)}</span><span class="sz">${fmtB(f.size)}</span></div>`));
    $("#fb-list", m.root).innerHTML = rows.join("") || '<div class="sub">Keine Videos in diesem Ordner.</div>';
    $$("#fb-list [data-d]", m.root).forEach((el) => el.onclick = () => goDir(el.dataset.d));
    $$("#fb-list [data-f]", m.root).forEach((el) => el.onclick = () => { m.close(); onPick(el.dataset.f); });
  });
  goDir("");
}

async function settingsModal() {
  const s = await api("GET", "/api/settings");
  const cores = navigator.hardwareConcurrency || 8;
  const m = modal(`<div class="head"><h2>Einstellungen</h2><button class="btn sm ghost" data-close>${ic("x")}</button></div>
    <h3>KI für die Clip-Auswahl</h3>
    <div class="grid2">
      <div class="field"><label for="st-backend">Anbieter</label><select id="st-backend">${[["gemini", "Google Gemini (empfohlen)"], ["g4f", "G4F (kostenlos, unzuverlässig)"], ["local", "Lokales Modell (GGUF)"]].map(([k, n]) => `<option value="${k}" ${s.ai_backend === k ? "selected" : ""}>${n}</option>`).join("")}</select></div>
      <div class="field"><label for="st-model">Gemini-Modell</label><input id="st-model" value="${esc(s.gemini_model)}"></div>
    </div>
    <div class="field"><label for="st-key">Gemini-API-Key ${s.gemini_key_set ? `<span class="pill ok">${ic("key")}gesetzt ${esc(s.gemini_key_hint)}</span>` : '<span class="pill" style="color:var(--bad)">fehlt</span>'}</label>
      <input id="st-key" type="password" placeholder="${s.gemini_key_set ? "leer lassen = behalten" : "Key von aistudio.google.com"}" autocomplete="off"></div>
    <h3 style="margin-top:18px">Leistung</h3>
    <div class="field"><div class="lab">Modus</div><div class="seg" id="st-perf">
      <button data-p="eco" class="${s.performance === "eco" ? "on" : ""}" style="flex:1">${ic("moon")}Schonend</button>
      <button data-p="balanced" class="${s.performance === "balanced" ? "on" : ""}" style="flex:1">${ic("gauge")}Mittel</button>
      <button data-p="full" class="${s.performance === "full" ? "on" : ""}" style="flex:1">${ic("bolt")}Voll</button></div></div>
    <div class="field"><label for="st-cores">Max. CPU-Kerne bei Schonend/Mittel <span class="val" id="st-cores-v">${s.cores}</span></label>
      <input type="range" id="st-cores" min="1" max="${cores}" value="${s.cores}"></div>
    <div class="field"><label for="st-whisper">Transkriptions-Modell</label><select id="st-whisper">${["large-v3-turbo", "large-v3", "medium", "small"].map((w) => `<option ${s.whisper_model === w ? "selected" : ""}>${w}</option>`).join("")}</select>
      <div class="hint">large-v3-turbo ist die beste Balance. Kleinere Modelle sind schneller, verstehen aber mehr falsch.</div></div>
    <div class="btns" style="margin-top:6px"><button class="btn pri" id="st-save">${ic("check")}Speichern</button><button class="btn ghost" data-close>Abbrechen</button></div>`);
  let perf = s.performance;
  $$("#st-perf button", m.root).forEach((b) => b.onclick = () => { perf = b.dataset.p; $$("#st-perf button", m.root).forEach((x) => x.classList.toggle("on", x === b)); });
  $("#st-cores", m.root).oninput = (e) => ($("#st-cores-v", m.root).textContent = e.target.value);
  finish(m.root);
  $("#st-save", m.root).onclick = () => guard(async () => {
    const body = { ai_backend: $("#st-backend", m.root).value, gemini_model: $("#st-model", m.root).value,
      performance: perf, cores: +$("#st-cores", m.root).value, whisper_model: $("#st-whisper", m.root).value };
    const key = $("#st-key", m.root).value.trim();
    if (key) body.gemini_key = key;
    S.settings = await api("PUT", "/api/settings", body);
    m.close(); toast("Einstellungen gespeichert"); pollSystem();
    if (S.step === 4 && S.cur) render();
  });
}

/* ===================================================================== */
/* Start                                                                  */
/* ===================================================================== */

hydrate();
$("#btn-new").onclick = startNew;
$("#btn-settings").onclick = () => guard(settingsModal);
$$("#perf button").forEach((b) => b.onclick = () => guard(async () => {
  S.settings = await api("PUT", "/api/settings", { performance: b.dataset.p });
  toast({ eco: "Schonend: Spiele bekommen CPU und Grafikkarte zuerst", balanced: "Mittlere Leistung", full: "Volle Leistung" }[b.dataset.p]);
  pollSystem();
  if (S.step === 4 && S.cur) render();
}));
$("#dock-log-btn").onclick = () => { S.dockOpen = !S.dockOpen; $("#dock").classList.toggle("open", S.dockOpen); renderConsoles(); pollLog(); };
$("#dock-cancel").onclick = () => guard(async () => { if (confirm("Laufenden Auftrag abbrechen?")) await api("POST", "/api/job/cancel"); });
$("#dock-close").onclick = () => { S.dockClosed = S.job && S.job.id; S.dockOpen = false; $("#dock").classList.add("hidden"); };
window.addEventListener("resize", debounce(() => { if (S.step === 2) drawSubDemo(); }, 200));

(async function boot() {
  await guard(loadProjects);
  await pollSystem();
  const h = new URLSearchParams(location.hash.slice(1));
  const want = h.get("p") || (S.job && S.job.status === "running" ? S.job.project : null);
  if (want && S.projects.some((p) => p.name === want)) {
    await openProject(want);
    if (h.get("s")) { S.step = Math.min(5, Math.max(1, +h.get("s"))); render(); }
  } else render();
  setInterval(pollSystem, 2000);
  setInterval(pollLog, 1000);
})();

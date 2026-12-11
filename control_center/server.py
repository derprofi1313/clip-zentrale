"""
Clip-Zentrale: browser control center for the stream -> viral clips pipeline.

    start.bat / ./start.sh   ->  http://127.0.0.1:7870

Only listens on localhost. One heavy job at a time (the GPU is shared); every job
runs at reduced priority on a limited number of CPU cores (setting "Leistung"),
so the PC stays usable.
"""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid

import psutil
from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VC = os.path.join(ROOT, "ViralCutter")
VIRALS = os.path.join(VC, "VIRALS")
SETTINGS_FILE = os.path.join(HERE, "settings.json")
sys.path[:0] = [ROOT, VC]
import clip_stream as _cs  # noqa: E402

VC_PY = _cs.venv_python()
IS_WIN = os.name == "nt"

from scripts import stream_layout as sl  # noqa: E402

VIDEO_EXT = {".mp4", ".mkv", ".mov", ".flv", ".ts", ".webm", ".m4v", ".avi"}
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

app = FastAPI(title="Clip-Zentrale")


# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #

DEFAULT_SETTINGS = {
    "performance": "eco",   # eco | balanced | full
    "cores": max(1, (os.cpu_count() or 4) // 2),
    "whisper_model": "large-v3-turbo",
}


def read_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def settings():
    s = dict(DEFAULT_SETTINGS)
    s.update(read_json(SETTINGS_FILE, {}) or {})
    return s


# --------------------------------------------------------------------------- #
# Jobs
# --------------------------------------------------------------------------- #

PIPELINE_STEPS = [
    ("transcribe", "Transkription"),
    ("hype", "Hype-Erkennung"),
    ("ai", "KI-Auswahl"),
    ("cut", "Schnitt"),
    ("layout", "Facecam-Layout"),
    ("subs", "Untertitel"),
]
STEP_PATTERNS = [
    ("transcribe", re.compile(r"Transcribing with model|Iniciando transcri|Carregando .udio|Pulando a transcri")),
    ("hype", re.compile(r"^\[hype\]")),
    ("ai", re.compile(r"Creating viral segments|Chunking content|Enviando chunk")),
    ("cut", re.compile(r"Cutting segments|Processing segment \d+/\d+|Skipping Video Rendering")),
    ("layout", re.compile(r"Editing video with stream layout|^\[stream_layout\]|Stream layout \[")),
    ("subs", re.compile(r"Processing subtitles|^Burning:")),
]
# GPU side of the performance modes: Windows GPU scheduling class + WhisperX batch size
# (smaller batches = less VRAM and shorter GPU bursts, so games keep running smoothly)
GPU_LEVEL = {"eco": 0, "balanced": 1, "full": 2}
GPU_BATCH = {"eco": "4", "balanced": "8", "full": ""}

PRIORITY = {
    "eco": getattr(subprocess, "IDLE_PRIORITY_CLASS", 0),
    "balanced": getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0),
    "full": 0,
}


class Job:
    def __init__(self, kind, project, cmd, label, env=None, on_done=None):
        self.id = uuid.uuid4().hex[:8]
        self.kind = kind
        self.project = project
        self.cmd = cmd
        self.label = label
        self.env = env
        self.on_done = on_done
        self.lines = collections.deque(maxlen=4000)
        self.line_no = 0
        self.status = "running"
        self.started = time.time()
        self.ended = None
        self.result = None
        self.proc = None
        self.step = None
        self.done_steps = set()
        self.progress = {"cur": 0, "total": 0}
        self.counts = {"layout": 0, "subs": 0}

    def info(self, since=None):
        out = {
            "id": self.id, "kind": self.kind, "project": self.project, "label": self.label,
            "status": self.status, "started": self.started, "ended": self.ended,
            "elapsed": (self.ended or time.time()) - self.started,
            "step": self.step, "steps": PIPELINE_STEPS if self.kind == "pipeline" else [],
            "done_steps": sorted(self.done_steps), "progress": self.progress,
            "result": self.result, "line_no": self.line_no,
        }
        if since is not None:
            first = self.line_no - len(self.lines)
            start = max(since, first)
            out["lines"] = list(self.lines)[start - first:]
            out["from"] = start
        return out

    def _track(self, line):
        if line.startswith("RESULT "):
            try:
                self.result = json.loads(line[7:])
            except Exception:
                pass
        if self.kind != "pipeline":
            return
        order = [s for s, _ in PIPELINE_STEPS]
        for key, pat in STEP_PATTERNS:
            if pat.search(line):
                if self.step != key and (self.step is None or order.index(key) >= order.index(self.step)):
                    if self.step:
                        self.done_steps.add(self.step)
                    self.step = key
                    self.progress = {"cur": 0, "total": self.progress.get("total", 0) if key != "transcribe" else 0}
                break
        m = re.search(r"Processing segment (\d+)/(\d+)", line)
        if m:
            self.progress = {"cur": int(m.group(1)), "total": int(m.group(2))}
        if line.startswith("Stream layout ["):
            self.counts["layout"] += 1
            self.progress = {"cur": self.counts["layout"], "total": self.progress.get("total", 0)}
        if line.startswith("Done: "):
            self.counts["subs"] += 1
            self.progress = {"cur": self.counts["subs"], "total": self.progress.get("total", 0)}
        if "Process completed" in line:
            if self.step:
                self.done_steps.add(self.step)
            self.step = "done"


JOB_LOCK = threading.Lock()
CURRENT = {"job": None}
HISTORY = collections.deque(maxlen=30)


def start_job(kind, project, cmd, label, env=None, on_done=None):
    with JOB_LOCK:
        cur = CURRENT["job"]
        if cur and cur.status == "running":
            raise HTTPException(409, f"Es läuft bereits ein Auftrag: {cur.label}")
        job = Job(kind, project, cmd, label, env, on_done)
        CURRENT["job"] = job
        HISTORY.appendleft(job)
    threading.Thread(target=_run_job, args=(job,), daemon=True).start()
    return job


def _run_job(job):
    st = settings()
    env = dict(os.environ)
    env.update({"PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"})
    env.update(job.env or {})
    if GPU_BATCH.get(st["performance"]):
        env.setdefault("VC_BATCH", GPU_BATCH[st["performance"]])
    log_path = os.path.join(VIRALS, job.project, "run.log") if job.project else None
    try:
        job.proc = subprocess.Popen(
            job.cmd, cwd=VC, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            creationflags=PRIORITY.get(st["performance"], 0) | NO_WINDOW,
        )
        _limit_cores(job.proc.pid, st)
        _set_cpu_priority(job.proc.pid, st["performance"])
        threading.Thread(target=_gpu_guard, args=(job,), daemon=True).start()
        log = open(log_path, "a", encoding="utf-8") if log_path and os.path.isdir(os.path.dirname(log_path)) else None
        for raw in job.proc.stdout:
            for line in raw.rstrip("\n").split("\r"):
                line = line.rstrip()
                if not line:
                    continue
                job.lines.append(line)
                job.line_no += 1
                job._track(line)
                if log:
                    log.write(line + "\n")
        code = job.proc.wait()
        if log:
            log.close()
        if job.status == "running":
            job.status = "done" if code == 0 else "failed"
    except Exception as e:
        job.lines.append(f"[Zentrale] Fehler: {e}")
        job.line_no += 1
        job.status = "failed"
    job.ended = time.time()
    if job.on_done and job.status == "done":
        try:
            job.on_done(job)
        except Exception as e:
            job.lines.append(f"[Zentrale] Nachbearbeitung fehlgeschlagen: {e}")
            job.line_no += 1


def _gpu_guard(job):
    """Keep the GPU scheduling class of the job and every child (ffmpeg, ...) in line with
    the current performance mode while the job runs."""
    import gpu_priority
    while job.status == "running" and job.proc and job.proc.poll() is None:
        level = GPU_LEVEL.get(settings().get("performance"), 2)
        gpu_priority.apply_tree(job.proc.pid, level)
        time.sleep(3)


NICE = {"eco": 19, "balanced": 10, "full": 0}  # Linux/macOS equivalent of the Windows classes


def _set_cpu_priority(pid, mode, recursive=False):
    """Windows gets its priority class at process creation; elsewhere use nice (+ idle I/O)."""
    if IS_WIN:
        return
    try:
        root = psutil.Process(pid)
        for p in [root] + (root.children(recursive=True) if recursive else []):
            try:
                p.nice(NICE.get(mode, 0))
            except psutil.AccessDenied:  # raising priority again needs root
                pass
            if hasattr(p, "ionice") and hasattr(psutil, "IOPRIO_CLASS_IDLE"):
                try:
                    p.ionice(psutil.IOPRIO_CLASS_IDLE if mode == "eco" else psutil.IOPRIO_CLASS_BE)
                except Exception:
                    pass
    except Exception:
        pass


def _limit_cores(pid, st):
    if st["performance"] == "full":
        return
    try:
        n = max(1, min(int(st.get("cores", 2)), os.cpu_count() or 1))
        psutil.Process(pid).cpu_affinity(list(range(n)))
    except Exception:
        pass


def cancel_job():
    job = CURRENT["job"]
    if not job or job.status != "running" or not job.proc:
        return False
    job.status = "cancelled"
    try:
        parent = psutil.Process(job.proc.pid)
        for child in parent.children(recursive=True):
            child.kill()
        parent.kill()
    except psutil.NoSuchProcess:
        pass
    return True


def py(*args):
    return [VC_PY, "-u", *args]


# --------------------------------------------------------------------------- #
# Projects
# --------------------------------------------------------------------------- #


def project_path(name, must_exist=True):
    if not name or "/" in name or "\\" in name or name.startswith(".") or ".." in name:
        raise HTTPException(400, "Ungültiger Projektname")
    path = os.path.join(VIRALS, name)
    if must_exist and not os.path.isdir(path):
        raise HTTPException(404, "Projekt nicht gefunden")
    return path


def inside(base, rel):
    full = os.path.realpath(os.path.join(base, rel))
    if not full.startswith(os.path.realpath(base) + os.sep):
        raise HTTPException(400, "Ungültiger Pfad")
    return full


def probe_meta(project):
    """Cached duration/size of a project's input.mp4."""
    video = os.path.join(project, "input.mp4")
    if not os.path.exists(video):
        return None
    size = os.path.getsize(video)
    cache = os.path.join(project, "cc_meta.json")
    meta = read_json(cache)
    if meta and meta.get("size") == size:
        return meta
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height,r_frame_rate:format=duration", "-of", "json", video],
            capture_output=True, text=True, encoding="utf-8", creationflags=NO_WINDOW, timeout=30,
        ).stdout
        d = json.loads(out)
        st = d["streams"][0]
        num, _, den = st.get("r_frame_rate", "30/1").partition("/")
        meta = {"size": size, "width": int(st["width"]), "height": int(st["height"]),
                "fps": round(float(num) / float(den or 1), 2),
                "duration": float(d["format"].get("duration", 0) or 0)}
    except Exception:
        return {"size": size, "width": 0, "height": 0, "fps": 0, "duration": 0}
    write_json(cache, meta)
    return meta


def load_segments(project):
    data = read_json(os.path.join(project, "viral_segments.txt"))
    return (data or {}).get("segments", []) if isinstance(data, dict) else []


def files_by_index(folder, suffix):
    out = {}
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            m = re.match(r"^(\d{3})_", f)
            if m and f.endswith(suffix):
                out[int(m.group(1))] = f
    return out


def project_summary(name):
    path = os.path.join(VIRALS, name)
    meta = probe_meta(path)
    segs = [x for x in load_segments(path) if not x.get("removed")]
    burned = files_by_index(os.path.join(path, "burned_sub"), ".mp4")
    job = CURRENT["job"]
    return {
        "name": name,
        "has_input": meta is not None,
        "meta": meta,
        "transcribed": os.path.exists(os.path.join(path, "input.tsv")),
        "segments": len(segs),
        "clips": len(burned),
        "detected": os.path.exists(os.path.join(path, "stream_layout_auto.json")),
        "hype": os.path.exists(os.path.join(path, "hype.json")),
        "source": read_json(os.path.join(path, "cc_source.json")),
        "run": read_json(os.path.join(path, "cc_run.json")),
        "recut_needed": os.path.exists(os.path.join(path, "cc_dirty.json")),
        "busy": bool(job and job.status == "running" and job.project == name),
        "mtime": os.path.getmtime(path),
    }


def layout_file(project):
    path = os.path.join(project, "layout.json")
    if not os.path.exists(path):
        base = read_json(os.path.join(VC, "layouts", "stream_default.json"), {}) or {}
        base.pop("_comment", None)
        write_json(path, base)
    return path


def detection(project):
    data = read_json(os.path.join(project, "stream_layout_auto.json"))
    return (data or {}).get("layout") if data else None


def effective_boxes(project, meta):
    """(cam, content, face_center, source) in source pixels, or None."""
    lay = read_json(layout_file(project), {}) or {}
    W, H = meta["width"], meta["height"]
    if "cam" in lay:
        boxes = sl._boxes_from_json(lay, W, H)
        cam, content = boxes["cam"], boxes["content"]
        det = detection(project)
        if det and det.get("face"):
            f = det["face"]
            sx, sy = W / det["width"], H / det["height"]
            face = (f[0] * sx + f[2] * sx / 2, f[1] * sy + f[3] * sy / 2)
        else:
            face = (cam[0] + cam[2] / 2, cam[1] + cam[3] * 0.4)
        if not (cam[0] <= face[0] <= cam[0] + cam[2] and cam[1] <= face[1] <= cam[1] + cam[3]):
            face = (cam[0] + cam[2] / 2, cam[1] + cam[3] * 0.4)  # box moved away from the detected face
        return cam, content, face, "manual"
    det = detection(project)
    if not det:
        return None
    sx, sy = W / det["width"], H / det["height"]
    cam = [det["cam"][0] * sx, det["cam"][1] * sy, det["cam"][2] * sx, det["cam"][3] * sy]
    content = [det["content"][0] * sx, det["content"][1] * sy, det["content"][2] * sx, det["content"][3] * sy]
    f = det.get("face") or [cam[0] + cam[2] / 4, cam[1], cam[2] / 2, cam[3] / 2]
    face = (f[0] * sx + f[2] * sx / 2, f[1] * sy + f[3] * sy / 2)
    return cam, content, face, "auto"


def layout_options(project):
    lay = read_json(layout_file(project), {}) or {}
    opts = json.loads(json.dumps(sl.DEFAULTS))
    for k, v in lay.items():
        if k in ("cam", "content", "subtitle", "reference_width", "reference_height") or k.startswith("_"):
            continue
        if isinstance(v, dict) and isinstance(opts.get(k), dict):
            opts[k].update(v)
        else:
            opts[k] = v
    return opts


# --------------------------------------------------------------------------- #
# API: system
# --------------------------------------------------------------------------- #

_GPU = {"t": 0, "data": None}


def gpu_info():
    if time.time() - _GPU["t"] < 2:
        return _GPU["data"]
    data = None
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3, creationflags=NO_WINDOW,
        ).stdout.strip().splitlines()[0]
        name, util, used, total, temp = [p.strip() for p in out.split(",")]
        data = {"name": name, "util": float(util), "mem_used": float(used),
                "mem_total": float(total), "temp": float(temp)}
    except Exception:
        pass
    _GPU.update(t=time.time(), data=data)
    return data


@app.get("/api/system")
def api_system():
    vm = psutil.virtual_memory()
    job = CURRENT["job"]
    try:
        free = shutil.disk_usage(VIRALS).free
    except Exception:
        free = None
    return {
        "cpu": psutil.cpu_percent(interval=None),
        "cpu_count": os.cpu_count(),
        "ram_used": vm.used, "ram_total": vm.total,
        "gpu": gpu_info(),
        "disk_free": free,
        "job": job.info() if job else None,
        "settings": settings(),
    }


@app.get("/api/settings")
def api_settings_get():
    cfg = read_json(os.path.join(VC, "api_config.json"), {}) or {}
    key = (cfg.get("gemini") or {}).get("api_key", "")
    return {
        **settings(),
        "ai_backend": cfg.get("selected_api", "gemini"),
        "gemini_model": (cfg.get("gemini") or {}).get("model", "gemini-flash-latest"),
        "gemini_key_set": bool(key and key != "SUA_KEY_AQUI"),
        "gemini_key_hint": ("…" + key[-4:]) if key and len(key) > 8 else "",
    }


@app.put("/api/settings")
def api_settings_put(body: dict = Body(...)):
    st = settings()
    for k in ("performance", "cores", "whisper_model"):
        if k in body:
            st[k] = body[k]
    if st["performance"] not in PRIORITY:
        st["performance"] = "eco"
    st["cores"] = max(1, min(int(st.get("cores", 2)), os.cpu_count() or 1))
    write_json(SETTINGS_FILE, {k: st[k] for k in DEFAULT_SETTINGS})

    cfg_path = os.path.join(VC, "api_config.json")
    cfg = read_json(cfg_path, {}) or {}
    changed = False
    if body.get("ai_backend") in ("gemini", "g4f", "local", "manual"):
        cfg["selected_api"] = body["ai_backend"]
        changed = True
    if body.get("gemini_model"):
        cfg.setdefault("gemini", {})["model"] = str(body["gemini_model"]).strip()
        changed = True
    if body.get("gemini_key"):
        cfg.setdefault("gemini", {})["api_key"] = str(body["gemini_key"]).strip()
        changed = True
    if changed:
        write_json(cfg_path, cfg)
    # Running job: apply the new core limit right away
    job = CURRENT["job"]
    if job and job.status == "running" and job.proc:
        try:
            procs = [psutil.Process(job.proc.pid)] + psutil.Process(job.proc.pid).children(recursive=True)
            for p in procs:
                if st["performance"] == "full":
                    p.cpu_affinity(list(range(os.cpu_count() or 1)))
                else:
                    p.cpu_affinity(list(range(st["cores"])))
                if IS_WIN:
                    p.nice(PRIORITY.get(st["performance"]) or psutil.NORMAL_PRIORITY_CLASS)
            _set_cpu_priority(job.proc.pid, st["performance"], recursive=True)
        except Exception:
            pass
    return api_settings_get()


@app.get("/api/browse")
def api_browse(path: str = ""):
    if not path:
        places = [{"name": "Projektordner", "path": ROOT}, {"name": "Home", "path": os.path.expanduser("~")}]
        home = os.path.expanduser("~")
        for sub in ("Videos", "Downloads", "Desktop"):
            p = os.path.join(home, sub)
            if os.path.isdir(p):
                places.append({"name": sub, "path": p})
        for part in psutil.disk_partitions(all=False):
            mp = part.mountpoint
            if not IS_WIN and not (mp == "/" or mp.startswith(("/media", "/mnt", "/run/media", "/Volumes"))):
                continue  # skip /boot, /snap/... on Linux
            places.append({"name": part.device if IS_WIN else mp, "path": mp})
        return {"path": "", "parent": None, "dirs": places, "files": []}
    if not os.path.isdir(path):
        raise HTTPException(404, "Ordner nicht gefunden")
    dirs, files = [], []
    try:
        entries = list(os.scandir(path))
    except PermissionError:
        raise HTTPException(403, "Kein Zugriff")
    for e in sorted(entries, key=lambda e: e.name.lower()):
        try:
            if e.name.startswith(".") or e.name.startswith("$"):
                continue
            if e.is_dir():
                dirs.append({"name": e.name, "path": e.path})
            elif os.path.splitext(e.name)[1].lower() in VIDEO_EXT:
                files.append({"name": e.name, "path": e.path, "size": e.stat().st_size})
        except OSError:
            continue
    parent = os.path.dirname(path.rstrip("\\/"))
    return {"path": path, "parent": parent if parent and parent != path else "", "dirs": dirs, "files": files}


# --------------------------------------------------------------------------- #
# API: jobs
# --------------------------------------------------------------------------- #


@app.get("/api/job")
def api_job(since: int = 0):
    job = CURRENT["job"]
    return job.info(since=since) if job else None


@app.post("/api/job/cancel")
def api_job_cancel():
    return {"cancelled": cancel_job()}


# --------------------------------------------------------------------------- #
# API: projects
# --------------------------------------------------------------------------- #


@app.get("/api/projects")
def api_projects():
    os.makedirs(VIRALS, exist_ok=True)
    names = [d for d in os.listdir(VIRALS) if os.path.isdir(os.path.join(VIRALS, d)) and not d.startswith(".")]
    items = [project_summary(n) for n in names]
    items.sort(key=lambda p: p["mtime"], reverse=True)
    return items


@app.post("/api/projects")
def api_project_create(body: dict = Body(...)):
    import clip_stream as cs

    source = str(body.get("source", "")).strip().strip('"')
    if not source:
        raise HTTPException(400, "Keine Quelle angegeben")
    if not cs.is_url(source) and not os.path.isfile(source):
        raise HTTPException(400, "Datei nicht gefunden")
    rng = str(body.get("range", "") or "").strip()
    if rng and not re.match(r"^[\d:.]+-[\d:.]*$", rng):
        raise HTTPException(400, "Zeitbereich bitte als 1:00:00-1:30:00")
    name = body.get("name") or (cs.safe_name(cs.url_title(source)) if cs.is_url(source)
                                else cs.safe_name(os.path.splitext(os.path.basename(source))[0]))
    name = cs.safe_name(name)
    if rng:
        s, _, e = rng.partition("-")
        name += f"_{int(cs.parse_time(s) // 60)}m-{int(cs.parse_time(e) // 60)}m" if e else f"_ab{int(cs.parse_time(s) // 60)}m"
    path = project_path(name, must_exist=False)
    os.makedirs(path, exist_ok=True)
    layout_file(path)
    cmd = py(os.path.join(HERE, "tasks.py"), "prepare", name, "--source", source)
    if rng:
        cmd += ["--range", rng]
    job = start_job("prepare", name, cmd, f"Quelle vorbereiten: {name}")
    return {"name": name, "job": job.info()}


@app.get("/api/projects/{name}")
def api_project(name: str):
    path = project_path(name)
    out = project_summary(name)
    out["detection"] = detection(path)
    out["layout"] = read_json(layout_file(path), {})
    out["run_defaults"] = run_defaults(path, out.get("meta"))
    return out


@app.delete("/api/projects/{name}")
def api_project_delete(name: str):
    path = project_path(name)
    job = CURRENT["job"]
    if job and job.status == "running" and job.project == name:
        raise HTTPException(409, "Projekt wird gerade verarbeitet")
    shutil.rmtree(path)  # input.mp4 is a hardlink/cut copy: the original stream stays untouched
    return {"deleted": name}


@app.post("/api/projects/{name}/open")
def api_project_open(name: str, sub: str = ""):
    path = project_path(name)
    target = inside(path, sub) if sub else path
    if not os.path.isdir(target):
        target = path
    _cs.open_folder(target)
    return {"opened": target}


@app.get("/api/projects/{name}/frame.jpg")
def api_frame(name: str, t: float = 0.0, w: int = 960):
    path = project_path(name)
    video = os.path.join(path, "input.mp4")
    if not os.path.exists(video):
        raise HTTPException(404, "Kein Video")
    w = max(160, min(int(w), 1920))
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.2f}", "-i", video, "-frames:v", "1",
         "-vf", f"scale={w}:-2", "-f", "image2", "-c:v", "mjpeg", "-q:v", "4", "-"],
        capture_output=True, creationflags=NO_WINDOW, timeout=30,
    )
    if not out.stdout:
        raise HTTPException(500, "Bild konnte nicht gelesen werden")
    return Response(out.stdout, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


def _preview(path, meta, t):
    boxes = effective_boxes(path, meta)
    if not boxes:
        return None, None
    cam, content, face, source = boxes
    opts = layout_options(path)
    graph, sub_y, geo = sl.stack_graph(meta["width"], meta["height"], cam, content, face, opts)
    geo.update({"subtitle_y": sub_y, "output_width": opts["output"]["width"],
                "output_height": opts["output"]["height"], "boxes_source": source,
                "cam": [round(v) for v in cam], "content": [round(v) for v in content]})
    return graph, geo


@app.get("/api/projects/{name}/preview_meta")
def api_preview_meta(name: str):
    path = project_path(name)
    meta = probe_meta(path)
    if not meta:
        raise HTTPException(404, "Kein Video")
    _, geo = _preview(path, meta, 0)
    return geo or {"missing": True}


@app.get("/api/projects/{name}/preview.jpg")
def api_preview(name: str, t: float = 0.0):
    path = project_path(name)
    meta = probe_meta(path)
    if not meta:
        raise HTTPException(404, "Kein Video")
    graph, _ = _preview(path, meta, t)
    if not graph:
        raise HTTPException(409, "Facecam noch nicht erkannt")
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.2f}", "-i", os.path.join(path, "input.mp4"),
         "-frames:v", "1", "-filter_complex", graph + ";[v]scale=540:-2[p]", "-map", "[p]",
         "-f", "image2", "-c:v", "mjpeg", "-q:v", "3", "-"],
        capture_output=True, creationflags=NO_WINDOW, timeout=60,
    )
    if not out.stdout:
        raise HTTPException(500, out.stderr.decode("utf-8", "replace")[-300:])
    return Response(out.stdout, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/projects/{name}/detect")
def api_detect(name: str, samples: int = 40):
    path = project_path(name)
    if not os.path.exists(os.path.join(path, "input.mp4")):
        raise HTTPException(409, "Quelle fehlt noch")
    samples = max(10, min(int(samples), 120))
    job = start_job("detect", name, py(os.path.join(HERE, "tasks.py"), "detect", name, "--samples", str(samples)),
                    f"Facecam erkennen: {name}")
    return job.info()


@app.post("/api/projects/{name}/hype")
def api_hype_run(name: str):
    path = project_path(name)
    if not os.path.exists(os.path.join(path, "input.mp4")):
        raise HTTPException(409, "Quelle fehlt noch")
    job = start_job("hype", name, py(os.path.join(HERE, "tasks.py"), "hype", name), f"Hype-Analyse: {name}")
    return job.info()


@app.get("/api/projects/{name}/hype")
def api_hype(name: str):
    path = project_path(name)
    return read_json(os.path.join(path, "hype.json")) or {"missing": True}


@app.get("/api/projects/{name}/layout")
def api_layout_get(name: str):
    return read_json(layout_file(project_path(name)), {})


@app.put("/api/projects/{name}/layout")
def api_layout_put(name: str, body: dict = Body(...)):
    path = project_path(name)
    meta = probe_meta(path) or {"width": 1920, "height": 1080}
    lay = read_json(layout_file(path), {}) or {}
    limits = {"min_top_ratio": (0.1, 0.8), "content_zoom": (1, 2.5), "cam_min_keep": (0.3, 1),
              "subtitle_offset": (0, 0.4), "face_y": (0, 1), "cam_zoom": (1, 3),
              "cam_pan_x": (-0.5, 0.5), "cam_pan_y": (-0.5, 0.5), "content_x": (0, 1)}
    for k, (lo, hi) in limits.items():
        if k in body:
            lay[k] = max(lo, min(hi, float(body[k])))
    if "top_ratio" in body:  # None / 0 = automatic height
        v = body["top_ratio"]
        if v in (None, 0, False, ""):
            lay.pop("top_ratio", None)
        else:
            lay["top_ratio"] = max(0.15, min(0.7, float(v)))
    if body.get("content_fill") in ("crop", "blur"):
        lay["content_fill"] = body["content_fill"]
    if body.get("cam_fit") in ("cover", "fit"):
        lay["cam_fit"] = body["cam_fit"]
    if "sharpen" in body:
        lay["sharpen"] = bool(body["sharpen"])
    if isinstance(body.get("subtitle"), dict):
        sub = lay.get("subtitle", {})
        sub.update(body["subtitle"])
        lay["subtitle"] = sub
    if body.get("manual") is False:
        for k in ("cam", "content", "reference_width", "reference_height"):
            lay.pop(k, None)
    elif isinstance(body.get("cam"), list):
        def box(b):
            x, y, w, h = [max(0, int(round(float(v)))) for v in b]
            return {"x": x, "y": y, "w": max(8, w), "h": max(8, h)}
        lay["reference_width"], lay["reference_height"] = meta["width"], meta["height"]
        lay["cam"] = box(body["cam"])
        if isinstance(body.get("content"), list):
            lay["content"] = box(body["content"])
        else:
            lay.pop("content", None)
    write_json(layout_file(path), lay)
    return lay


def run_defaults(path, meta):
    saved = read_json(os.path.join(path, "cc_run.json")) or {}
    dur = (meta or {}).get("duration", 0) or 0
    d = {"clips": int(max(5, min(30, round(dur / 60 / 12)))) if dur else 8,
         "min": 20, "max": 60, "language": "de"}
    d.update({k: v for k, v in saved.items() if k in d})
    return d


@app.post("/api/projects/{name}/run")
def api_run(name: str, body: dict = Body(...)):
    path = project_path(name)
    if not os.path.exists(os.path.join(path, "input.mp4")):
        raise HTTPException(409, "Quelle fehlt noch")
    st = settings()
    cfg = read_json(os.path.join(VC, "api_config.json"), {}) or {}
    backend = cfg.get("selected_api", "gemini")
    if backend == "gemini" and not (cfg.get("gemini") or {}).get("api_key"):
        raise HTTPException(409, "Kein Gemini-API-Key hinterlegt (Einstellungen)")

    clips = max(1, min(int(body.get("clips", 8)), 60))
    mn = max(5, int(body.get("min", 20)))
    mx = max(mn + 5, int(body.get("max", 60)))
    language = str(body.get("language", "de") or "")[:5]
    redo = body.get("redo", "")  # "" | "ai" | "cut" | "render"
    write_json(os.path.join(path, "cc_run.json"), {"clips": clips, "min": mn, "max": mx, "language": language})

    def rm(*rel):
        for r in rel:
            p = os.path.join(path, r)
            if os.path.isdir(p):
                shutil.rmtree(p, ignore_errors=True)
            elif os.path.exists(p):
                os.remove(p)

    if redo == "ai":
        rm("viral_segments.txt", "cuts", "final", "burned_sub", "subs", "subs_ass")
        for f in os.listdir(path):
            if re.match(r"(prompt_part_|response_raw_part_)\d+\.txt$", f):
                rm(f)
    elif redo == "cut":
        rm("cuts", "final", "burned_sub", "subs", "subs_ass")
    if redo in ("ai", "cut"):
        rm("cc_dirty.json")
    elif redo == "render":
        rm("final", "burned_sub", "subs_ass")

    cmd = py("main_improved.py",
             "--project-path", os.path.relpath(path, VC),
             "--segments", str(clips), "--viral",
             "--min-duration", str(mn), "--max-duration", str(mx),
             "--ai-backend", backend,
             "--model", st.get("whisper_model", "large-v3-turbo"),
             "--layout", os.path.relpath(layout_file(path), VC),
             "--skip-prompts")
    if backend == "gemini":
        cmd += ["--chunk-size", "60000"]
    env = {"VC_LANGUAGE": language} if language else {}
    job = start_job("pipeline", name, cmd, f"Clips erstellen: {name}", env=env)
    return job.info()


@app.get("/api/projects/{name}/clips")
def api_clips(name: str):
    path = project_path(name)
    segs = load_segments(path)
    hype = read_json(os.path.join(path, "hype.json")) or {}
    events = [e["t"] for e in hype.get("events", [])]
    burned = files_by_index(os.path.join(path, "burned_sub"), ".mp4")
    final = files_by_index(os.path.join(path, "final"), ".mp4")
    cuts = files_by_index(os.path.join(path, "cuts"), ".mp4")
    sides = files_by_index(os.path.join(path, "final"), "_stack.json")
    out = []
    for i, s in enumerate(segs):
        if s.get("removed"):
            continue
        st, en = float(s.get("start_time", 0)), float(s.get("end_time", 0))
        stack = read_json(os.path.join(path, "final", sides[i])) if i in sides else None
        video = ("burned_sub/" + burned[i]) if i in burned else (("final/" + final[i]) if i in final else None)
        out.append({
            "index": i, "title": s.get("title", ""), "reasoning": s.get("reasoning", ""),
            "score": s.get("score", 0), "start": st, "end": en, "duration": en - st,
            "hype": sum(1 for t in events if st <= t <= en),
            "video": video, "has_cut": i in cuts,
            "mode": (stack or {}).get("mode"),
            "size": os.path.getsize(os.path.join(path, video)) if video else 0,
        })
    return out


@app.put("/api/projects/{name}/segments")
def api_segments_put(name: str, body: list = Body(...)):
    """Edit clips in place (indices stay = file numbers). Changed times need a re-cut."""
    path = project_path(name)
    data = read_json(os.path.join(path, "viral_segments.txt"), {}) or {}
    segs = data.get("segments", [])
    retime = False
    for item in body:
        i = item.get("index")
        if not isinstance(i, int) or not 0 <= i < len(segs):
            continue
        seg = segs[i]
        if "title" in item:
            seg["title"] = str(item["title"])[:120]
        st = float(item.get("start", seg.get("start_time", 0)))
        en = float(item.get("end", seg.get("end_time", 0)))
        if en - st < 2:
            raise HTTPException(400, f"Clip {i + 1} ist zu kurz")
        if abs(st - float(seg.get("start_time", 0))) > 0.05 or abs(en - float(seg.get("end_time", 0))) > 0.05:
            retime = True
        seg.update({"start_time": st, "end_time": en, "duration": en - st})
    write_json(os.path.join(path, "viral_segments.txt"), data)
    if retime:
        write_json(os.path.join(path, "cc_dirty.json"), {"recut": True})
    return {"segments": len(segs), "recut_needed": retime}


@app.delete("/api/projects/{name}/clips/{index}")
def api_clip_delete(name: str, index: int):
    """Remove one clip: from the segment list and its files. Later clips keep their files."""
    path = project_path(name)
    segs = load_segments(path)
    if not 0 <= index < len(segs):
        raise HTTPException(404, "Clip nicht gefunden")
    for folder in ("burned_sub", "final", "cuts", "subs", "subs_ass"):
        d = os.path.join(path, folder)
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.startswith(f"{index:03d}_"):
                os.remove(os.path.join(d, f))
    # Keep indices stable: mark the segment as removed by moving it to a trash list
    data = read_json(os.path.join(path, "viral_segments.txt"), {}) or {}
    data.setdefault("removed", []).append(segs[index])
    data["segments"][index] = {**segs[index], "removed": True}
    write_json(os.path.join(path, "viral_segments.txt"), data)
    return {"removed": index}


def _cached_frame(video, cache, t, w):
    """One JPEG frame, cached on disk next to the project (rebuilt when the video changes)."""
    if os.path.exists(cache) and os.path.getmtime(cache) >= os.path.getmtime(video):
        return FileResponse(cache, media_type="image/jpeg", headers={"Cache-Control": "max-age=60"})
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.2f}", "-i", video, "-frames:v", "1",
         "-vf", f"scale={w}:-2", "-f", "image2", "-c:v", "mjpeg", "-q:v", "5", "-"],
        capture_output=True, creationflags=NO_WINDOW, timeout=30,
    )
    if not out.stdout:
        raise HTTPException(500, "Bild konnte nicht gelesen werden")
    with open(cache, "wb") as f:
        f.write(out.stdout)
    return Response(out.stdout, media_type="image/jpeg", headers={"Cache-Control": "max-age=60"})


@app.get("/api/projects/{name}/thumb.jpg")
def api_thumb(name: str):
    path = project_path(name)
    video = os.path.join(path, "input.mp4")
    meta = probe_meta(path)
    if not meta:
        raise HTTPException(404, "Kein Video")
    return _cached_frame(video, os.path.join(path, "cc_cache", "thumb.jpg"), meta["duration"] * 0.3, 480)


@app.get("/api/projects/{name}/clips/{index}/thumb.jpg")
def api_clip_thumb(name: str, index: int):
    path = project_path(name)
    for folder in ("burned_sub", "final"):
        files = files_by_index(os.path.join(path, folder), ".mp4")
        if index in files:
            video = os.path.join(path, folder, files[index])
            return _cached_frame(video, os.path.join(path, "cc_cache", f"clip_{index:03d}.jpg"), 1.0, 360)
    raise HTTPException(404, "Clip nicht gerendert")


@app.get("/api/projects/{name}/file")
def api_file(name: str, path: str = Query(...)):
    full = inside(project_path(name), path)
    if not os.path.isfile(full):
        raise HTTPException(404, "Datei nicht gefunden")
    return FileResponse(full)


app.mount("/", StaticFiles(directory=os.path.join(HERE, "static"), html=True), name="static")


if __name__ == "__main__":
    import uvicorn
    import webbrowser

    port = int(os.environ.get("CC_PORT", "7870"))
    host = os.environ.get("CC_HOST", "127.0.0.1")  # keep localhost unless you know what you do
    if "--no-browser" not in sys.argv:
        threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    print(f"Clip-Zentrale läuft auf http://127.0.0.1:{port}  (Fenster offen lassen, Strg+C beendet)")
    uvicorn.run(app, host=host, port=port, log_level="warning")

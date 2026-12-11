"""
Background tasks of the control center. Each runs as its own process (started by
server.py at low priority) and prints progress lines; a final line
"RESULT <json>" carries the result.

    python tasks.py prepare <project> --source <file|url> [--range a-b]
    python tasks.py detect  <project> [--samples 40]
    python tasks.py hype    <project>
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VC = os.path.join(ROOT, "ViralCutter")
VIRALS = os.path.join(VC, "VIRALS")
sys.path[:0] = [ROOT, VC]

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass


def result(obj):
    print("RESULT " + json.dumps(obj, ensure_ascii=False), flush=True)


def project_dir(name):
    path = os.path.join(VIRALS, name)
    os.makedirs(path, exist_ok=True)
    return path


def cmd_prepare(a):
    import clip_stream as cs

    project = project_dir(a.project)
    target = os.path.join(project, "input.mp4")
    start = end = None
    if a.range:
        s, _, e = a.range.partition("-")
        start = cs.parse_time(s)
        end = cs.parse_time(e) if e.strip() else None

    if cs.is_url(a.source):
        print("[prepare] Download startet...", flush=True)
        if start is not None:
            print("[prepare] Lade nur den Zeitbereich herunter...", flush=True)
            cs.download(a.source, project, section=(start, end))
        else:
            cs.download(a.source, project)
    else:
        if not os.path.exists(a.source):
            print(f"[prepare] Datei nicht gefunden: {a.source}", flush=True)
            sys.exit(2)
        if start is not None:
            print("[prepare] Schneide Zeitbereich heraus (ohne Neu-Encoding)...", flush=True)
            if os.path.exists(target):
                os.remove(target)
            cs.cut_range(a.source, target, start, end)
        else:
            how = cs.link_or_copy(a.source, target)
            print(f"[prepare] Quelle eingebunden ({how}).", flush=True)

    with open(os.path.join(project, "cc_source.json"), "w", encoding="utf-8") as f:
        json.dump({"source": a.source, "range": a.range or ""}, f, ensure_ascii=False, indent=2)
    result({"duration": cs.duration_of(target)})


def cmd_detect(a):
    from scripts import stream_facecam as fc

    project = project_dir(a.project)
    video = os.path.join(project, "input.mp4")
    print(f"[facecam] Analysiere {a.samples} Bilder über den ganzen Stream...", flush=True)
    layout = fc.load_or_detect(project, video, samples=a.samples, force=True)
    result({"layout": layout})


def _pool(values, n):
    """Max-pool a curve down to at most n points."""
    import numpy as np

    values = np.asarray(values, dtype=float)
    if len(values) <= n:
        return values.tolist(), 1
    step = int(np.ceil(len(values) / n))
    pad = (-len(values)) % step
    v = np.concatenate([values, np.full(pad, values.min())])
    return v.reshape(-1, step).max(axis=1).tolist(), step


def cmd_hype(a):
    from scripts import stream_signals as ss

    project = project_dir(a.project)
    video = os.path.join(project, "input.mp4")
    print("[hype] Lese Tonspur (Lautstärke pro halbe Sekunde)...", flush=True)
    db = ss.loudness_curve(video, os.path.join(project, "loudness.npy"))
    events = ss.hype_events(db)
    curve, step = _pool(db, 1500)
    data = {"hop": ss.HOP * step, "curve": [round(v, 1) for v in curve],
            "events": [{"t": t, "excess": ex} for t, ex in events]}
    with open(os.path.join(project, "hype.json"), "w", encoding="utf-8") as f:
        json.dump(data, f)
    print(f"[hype] {len(events)} laute Momente gefunden.", flush=True)
    result({"events": len(events)})


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("project")
    p.add_argument("--source", required=True)
    p.add_argument("--range")
    d = sub.add_parser("detect")
    d.add_argument("project")
    d.add_argument("--samples", type=int, default=40)
    h = sub.add_parser("hype")
    h.add_argument("project")
    a = ap.parse_args()
    os.chdir(VC)
    {"prepare": cmd_prepare, "detect": cmd_detect, "hype": cmd_hype}[a.cmd](a)


if __name__ == "__main__":
    main()

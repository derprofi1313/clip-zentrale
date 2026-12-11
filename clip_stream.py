"""
Stream -> virale Clips, in einem Schritt.

    Clips erstellen.bat <Datei oder Link>      (oder Datei auf die .bat ziehen)

1. Stream laden: lokale Datei (wird per Hardlink in VIRALS/ eingehängt, nicht kopiert)
   oder Twitch-/YouTube-Link (Download mit yt-dlp). Optional nur ein Zeitbereich.
2. ViralCutter: Transkription (WhisperX) -> Hype-Erkennung (Lautstärke-Peaks)
   -> KI wählt die viralen Momente -> Schnitt -> Stream-Layout
   (Facecam + Untertitel oben, ganzes Bild ohne Facecam unten) -> Untertitel einbrennen.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
VC = os.path.join(ROOT, "ViralCutter")


def venv_python():
    """Python of the engine venv (Windows: .venv\\Scripts, Linux/macOS: .venv/bin);
    falls back to the interpreter running this script."""
    for cand in (os.path.join(VC, ".venv", "Scripts", "python.exe"),
                 os.path.join(VC, ".venv", "bin", "python")):
        if os.path.exists(cand):
            return cand
    return sys.executable


def open_folder(path):
    """Open a folder in the system file manager."""
    if os.name == "nt":
        os.startfile(path)  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


VC_PY = venv_python()
VIRALS = os.path.join(VC, "VIRALS")


def ask(prompt, default=None, cast=str, interactive=True):
    if not interactive:
        return default
    hint = f" [{default}]" if default not in (None, "") else ""
    while True:
        val = input(f"{prompt}{hint}: ").strip().strip('"')
        if not val:
            return default
        try:
            return cast(val)
        except ValueError:
            print("  Ungültige Eingabe, bitte nochmal.")


def safe_name(text, limit=60):
    text = re.sub(r"[^\w\s-]", " ", text, flags=re.UNICODE)
    text = re.sub(r"[\s_]+", "_", text).strip("_-")
    return text[:limit] or "stream"


def parse_time(t):
    """'1:02:03', '62:03', '3723' -> seconds."""
    parts = [float(p) for p in str(t).strip().split(":")]
    sec = 0.0
    for p in parts:
        sec = sec * 60 + p
    return sec


def duration_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nk=1:nw=1", path], capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def is_url(s):
    return bool(re.match(r"^https?://", s or "", re.I))


def link_or_copy(src, dst):
    if os.path.exists(dst):
        if os.path.getsize(dst) == os.path.getsize(src):
            return "vorhanden"
        os.remove(dst)
    try:
        os.link(src, dst)
        return "Hardlink"
    except OSError:
        print("  Hinweis: Hardlink nicht möglich (anderes Laufwerk?) - Datei wird kopiert, das dauert.")
        shutil.copy2(src, dst)
        return "Kopie"


def cut_range(src, dst, start, end):
    """Stream-copy a time range (fast, no re-encode)."""
    cmd = ["ffmpeg", "-y", "-v", "error", "-stats", "-ss", f"{start:.2f}", "-i", src]
    if end:
        cmd += ["-t", f"{end - start:.2f}"]
    cmd += ["-map", "0:v:0", "-map", "0:a:0?", "-c", "copy", "-avoid_negative_ts", "make_zero", dst]
    subprocess.run(cmd, check=True)


def download(url, project_dir, section=None):
    """Download a VOD; section=(start_s, end_s|None) fetches only that time range
    (no multi-GB download of the whole stream)."""
    os.makedirs(project_dir, exist_ok=True)
    target = os.path.join(project_dir, "input.mp4")
    if os.path.exists(target):
        print("  Download bereits vorhanden.")
        return target
    cmd = [VC_PY, "-m", "yt_dlp", "--no-playlist",
           "-f", "bv*[height<=1080]+ba/b[height<=1080]/bv*+ba/b",
           "--merge-output-format", "mp4", "-N", "8", "--newline"]
    if section:
        start, end = section
        cmd += ["--download-sections", f"*{start:.0f}-{end:.0f}" if end else f"*{start:.0f}-inf"]
    cmd += ["-o", target, url]
    print("  Lade herunter (Twitch-VODs mit mehreren Stunden brauchen etwas)...")
    subprocess.run(cmd, check=True)
    return target


def url_title(url):
    out = subprocess.run([VC_PY, "-m", "yt_dlp", "--no-playlist", "--skip-download",
                          "--print", "%(uploader)s %(upload_date)s %(title)s", url],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    line = (out.stdout or "").strip().splitlines()
    return line[0] if line else "stream"


def main():
    ap = argparse.ArgumentParser(description="Stream -> virale Clips (ViralCutter + Stream-Layout)")
    ap.add_argument("source", nargs="?", help="Videodatei oder Twitch-/YouTube-Link")
    ap.add_argument("--clips", type=int, help="Anzahl Clips")
    ap.add_argument("--min", type=int, default=20, help="Minimale Cliplänge in s")
    ap.add_argument("--max", type=int, default=60, help="Maximale Cliplänge in s")
    ap.add_argument("--range", help="Nur Zeitbereich, z.B. 1:00:00-1:30:00")
    ap.add_argument("--language", default="de", help="Sprache des Streams (de, en, ...; leer = automatisch)")
    ap.add_argument("--layout", default="auto", help="auto oder Layout-JSON (ViralCutter/layouts/*.json)")
    ap.add_argument("--name", help="Projektname")
    ap.add_argument("--yes", "-y", action="store_true", help="Keine Rückfragen, Standardwerte nehmen")
    a = ap.parse_args()
    interactive = not a.yes
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except Exception:
        pass

    if not os.path.exists(VC_PY):
        sys.exit(f"ViralCutter-Umgebung fehlt: {VC_PY}")

    print("=" * 64)
    print("  STREAM -> VIRALE CLIPS")
    print("=" * 64)
    source = a.source or ask("Stream-Datei hierher ziehen oder Twitch-/YouTube-Link einfügen", None)
    if not source:
        sys.exit("Keine Quelle angegeben.")
    source = source.strip().strip('"')

    # ---- Projekt anlegen ----
    if is_url(source):
        base = a.name or safe_name(url_title(source))
    else:
        if not os.path.exists(source):
            sys.exit(f"Datei nicht gefunden: {source}")
        base = a.name or safe_name(os.path.splitext(os.path.basename(source))[0])

    rng = a.range
    if rng is None and interactive:
        rng = ask("Nur einen Zeitbereich verarbeiten? (z.B. 1:00:00-1:30:00, Enter = ganzer Stream)", "")
    start = end = None
    if rng:
        s, _, e = rng.partition("-")
        start, end = parse_time(s), (parse_time(e) if e.strip() else None)
        base += f"_{int(start // 60)}m-{int(end // 60)}m" if end else f"_ab{int(start // 60)}m"

    project = os.path.join(VIRALS, base)
    os.makedirs(project, exist_ok=True)
    input_mp4 = os.path.join(project, "input.mp4")

    if is_url(source):
        if rng:
            full_dir = os.path.join(VIRALS, base.rsplit("_", 1)[0] + "_voll")
            full = download(source, full_dir)
            if not os.path.exists(input_mp4):
                cut_range(full, input_mp4, start, end)
        else:
            download(source, project)
    else:
        if rng:
            if not os.path.exists(input_mp4):
                print(f"  Schneide Bereich {rng} heraus (ohne Neu-Encoding)...")
                cut_range(source, input_mp4, start, end)
        else:
            how = link_or_copy(source, input_mp4)
            print(f"  Quelle eingebunden ({how}).")

    dur = duration_of(input_mp4)
    print(f"  Projekt: {project}")
    print(f"  Länge:   {int(dur // 3600)}h {int(dur % 3600 // 60)}min")

    # ---- Einstellungen ----
    default_clips = int(max(5, min(30, round(dur / 60 / 12)))) if dur else 8
    clips = a.clips or ask("Wie viele Clips?", default_clips, int, interactive)
    mn = ask("Minimale Länge (Sekunden)", a.min, int, interactive)
    mx = ask("Maximale Länge (Sekunden)", a.max, int, interactive)

    cfg_path = os.path.join(VC, "api_config.json")
    backend = "gemini"
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        backend = cfg.get("selected_api", "gemini")
        if backend == "gemini" and not cfg.get("gemini", {}).get("api_key"):
            print("  WARNUNG: Kein Gemini-API-Key in ViralCutter/api_config.json.")
    except Exception:
        print("  WARNUNG: ViralCutter/api_config.json fehlt oder ist ungültig.")

    # Long streams: bigger chunks = fewer AI calls with more context per call
    chunk = 60000 if backend == "gemini" else None

    layout = a.layout
    if layout != "auto" and not os.path.isabs(layout):
        layout = os.path.join(VC, layout)

    cmd = [VC_PY, "main_improved.py",
           "--project-path", os.path.relpath(project, VC),
           "--segments", str(clips), "--viral",
           "--min-duration", str(mn), "--max-duration", str(mx),
           "--ai-backend", backend,
           "--layout", layout,
           "--skip-prompts"]
    if chunk:
        cmd += ["--chunk-size", str(chunk)]

    env = dict(os.environ)
    if a.language:
        env["VC_LANGUAGE"] = a.language
    env["PYTHONIOENCODING"] = "utf-8"

    print("-" * 64)
    print(f"  {clips} Clips, {mn}-{mx}s, KI: {backend}, Layout: {a.layout}")
    print("  Schritte: Transkription -> Hype-Erkennung -> KI-Auswahl -> Schnitt")
    print("            -> Facecam-Erkennung + Stack-Layout -> Untertitel")
    print("-" * 64)
    log_path = os.path.join(project, "run.log")
    with open(log_path, "a", encoding="utf-8") as log:
        proc = subprocess.Popen(cmd, cwd=VC, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace", bufsize=1)
        for line in proc.stdout:
            sys.stdout.write(line)
            log.write(line)
        code = proc.wait()

    out_dir = os.path.join(project, "burned_sub")
    if code == 0 and os.path.isdir(out_dir):
        print("=" * 64)
        print(f"  FERTIG! Clips: {out_dir}")
        print("=" * 64)
        if os.name == "nt":
            open_folder(out_dir)
    else:
        print(f"Fehler (Code {code}). Details: {log_path}")
        sys.exit(code or 1)


if __name__ == "__main__":
    main()

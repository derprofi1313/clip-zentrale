"""
Audio "hype" signal for stream recordings.

The best stream moments are often loud: screaming, laughing fits, rage, a crowd of
friends shouting. A transcript does not show volume, so the AI ranks a quiet story
and a screaming fit the same. This module finds moments where the audio is much
louder than what surrounds it (relative to a rolling baseline, so a loud streamer
or quiet game does not matter) and hands them to the clip picker as [LAUT] markers.
"""
import os
import subprocess

import numpy as np

SR = 8000
HOP = 0.5  # seconds per loudness value


def loudness_curve(video_path, cache_path=None):
    """RMS loudness in dB per HOP seconds of the whole file (cached as .npy)."""
    if cache_path and os.path.exists(cache_path):
        try:
            return np.load(cache_path)
        except Exception:
            pass
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", video_path, "-vn", "-ac", "1", "-ar", str(SR),
         "-f", "s16le", "-"],
        stdout=subprocess.PIPE,
    )
    hop_n = int(SR * HOP)
    block = hop_n * 240  # 2 minutes per read
    out, rest = [], np.zeros(0, np.float32)
    while True:
        buf = proc.stdout.read(block * 2)
        if not buf:
            break
        x = np.concatenate([rest, np.frombuffer(buf, np.int16).astype(np.float32) / 32768.0])
        n = len(x) // hop_n
        if n:
            frames = x[: n * hop_n].reshape(n, hop_n)
            out.append(10 * np.log10(np.mean(frames ** 2, axis=1) + 1e-10))
        rest = x[n * hop_n:]
    proc.wait()
    db = np.concatenate(out) if out else np.zeros(0, np.float32)
    if cache_path:
        try:
            np.save(cache_path, db)
        except Exception:
            pass
    return db


def _rolling_median(x, win):
    """Rolling median via block medians, ignoring NaN (fast enough for hours of audio)."""
    import warnings
    if len(x) == 0:
        return x
    blk = max(1, win // 12)
    nb = int(np.ceil(len(x) / blk))
    pad = np.full(nb * blk - len(x), np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med = np.nanmedian(np.concatenate([x, pad]).reshape(nb, blk), axis=1)
        k = 12
        smooth = np.array([np.nanmedian(med[max(0, i - k // 2): i + k // 2 + 1]) for i in range(nb)])
    return np.repeat(smooth, blk)[: len(x)]


def hype_events(db, min_excess=6.0, top_share=0.015, merge_gap=4.0):
    """[(time_seconds, excess_db)] of moments far louder than the talking around them."""
    if len(db) < 20:
        return []
    floor = np.percentile(db, 30)
    voiced = db > floor + 6          # speech / sound, not silence or a paused stream
    if voiced.sum() < 20:
        return []
    speech = np.where(voiced, db, np.nan)
    overall = float(np.nanmedian(speech))
    baseline = _rolling_median(speech, int(120 / HOP))
    baseline = np.where(np.isnan(baseline), overall, baseline)
    excess = db - baseline
    thr = max(min_excess, float(np.percentile(excess[voiced], 100 * (1 - top_share))))
    hit = voiced & (excess > thr) & (db > overall + 4)
    events = []
    for i in np.where(hit)[0]:
        t = i * HOP
        ex = float(excess[i])
        if events and t - events[-1]["last"] <= merge_gap:
            events[-1]["last"] = t
            if ex > events[-1]["ex"]:
                events[-1]["ex"], events[-1]["t"] = ex, t
        else:
            events.append({"t": t, "last": t, "ex": ex})
    return [(float(e["t"]), round(e["ex"], 1)) for e in events]


def project_events(project_folder, video_name="input.mp4"):
    """Hype events of a project's source video ([] when unavailable or disabled)."""
    if os.environ.get("VC_HYPE_SIGNAL", "1") == "0":
        return []
    video = os.path.join(project_folder, video_name)
    if not os.path.exists(video):
        return []
    try:
        print("[hype] Measuring audio loudness for highlight detection...")
        db = loudness_curve(video, os.path.join(project_folder, "loudness.npy"))
        events = hype_events(db)
        print(f"[hype] {len(events)} loud moments found (screams / laughs / hype).")
        return events
    except Exception as e:
        print(f"[hype] skipped: {e}")
        return []


def count_in(events, start, end):
    return sum(1 for t, _ in events if start <= t <= end)

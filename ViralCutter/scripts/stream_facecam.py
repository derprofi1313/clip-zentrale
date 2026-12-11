"""
Facecam detection for Twitch-style stream recordings.

A stream VOD is one picture made of two: the thing being watched / played (the
"content") and the streamer's webcam composited on top of it (the "facecam"),
usually in a corner, often with chat or alerts next to it.

How the facecam is found (no per-streamer setup needed):

1. Faces are detected on frames sampled across the WHOLE recording. The streamer's
   face sits in the same small area in most samples; faces in the watched content
   are big, move around or appear only now and then. The most frequent small,
   position-stable face cluster is the streamer.
2. The webcam shows the streamer's room, which barely changes over hours, while
   the content behind it changes all the time. A per-pixel "stability" map
   (how often a pixel matches its temporal median) is therefore high inside the
   facecam and low outside. The facecam's edges are found as the strongest step
   in that map on each side of the face (1-D change-point search), helped by
   overlay borders that stay put (persistent edges).
3. The content rectangle is the largest part of the frame that does not touch the
   facecam (e.g. everything left of a top-right cam, which also drops the chat
   overlay that usually hangs below it).

Per clip, the face is looked up again inside the cam box: if it is there, the clip
gets the stacked layout; a full-screen camera scene gets a face crop; a scene
without the streamer gets the content on a blurred background.

Only numpy, OpenCV and ffmpeg are required. InsightFace (SCRFD) is used when
installed, then MediaPipe, then OpenCV's Haar cascade.
"""
import json
import os
import subprocess

import cv2
import numpy as np

# --------------------------------------------------------------------------- #
# Frame sampling
# --------------------------------------------------------------------------- #


def probe(path):
    """(width, height, duration_seconds, fps) of the first video stream."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate:format=duration",
         "-of", "json", path],
        capture_output=True, text=True, check=True, encoding="utf-8",
    ).stdout
    data = json.loads(out)
    st = data["streams"][0]
    num, _, den = st.get("r_frame_rate", "30/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    return int(st["width"]), int(st["height"]), float(data["format"].get("duration", 0) or 0), fps


def grab_frame(path, t, w, h):
    """One BGR frame at time t (fast keyframe seek), or None."""
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", path,
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
        capture_output=True,
    )
    buf = proc.stdout
    if len(buf) < w * h * 3:
        return None
    return np.frombuffer(buf[: w * h * 3], np.uint8).reshape(h, w, 3)


def sample_times(duration, n, start=0.0, end=None, margin=0.03):
    end = duration if end is None else min(end, duration)
    span = max(0.0, end - start)
    if span <= 0:
        return [start]
    lo = start + span * margin
    hi = end - span * margin
    if n <= 1 or hi <= lo:
        return [(lo + hi) / 2]
    return list(np.linspace(lo, hi, n))


# --------------------------------------------------------------------------- #
# Face detection backends
# --------------------------------------------------------------------------- #


class FaceDetector:
    """Returns faces as [(x, y, w, h, score)] in pixel coordinates of the input."""

    def __init__(self, prefer=None):
        self.backend = None
        self._impl = None
        order = [prefer] if prefer else []
        order += [b for b in ("insightface", "mediapipe", "haar") if b != prefer]
        for name in order:
            try:
                getattr(self, f"_init_{name}")()
                self.backend = name
                break
            except Exception:
                continue

    # InsightFace SCRFD: best at the small faces of a 1080p webcam overlay
    def _init_insightface(self):
        import contextlib
        import io
        from insightface.app import FaceAnalysis

        with contextlib.redirect_stdout(io.StringIO()):
            app = FaceAnalysis(name="buffalo_l", allowed_modules=["detection"],
                               providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
            app.prepare(ctx_id=0, det_size=(640, 640), det_thresh=0.45)
        self._impl = app

    def _init_mediapipe(self):
        import mediapipe as mp

        self._impl = mp.solutions.face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.5)

    def _init_haar(self):
        path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        casc = cv2.CascadeClassifier(path)
        if casc.empty():
            raise RuntimeError("no haar cascade")
        self._impl = casc

    def detect(self, img):
        if self.backend == "insightface":
            faces = self._impl.get(img)
            return [(float(f.bbox[0]), float(f.bbox[1]), float(f.bbox[2] - f.bbox[0]),
                     float(f.bbox[3] - f.bbox[1]), float(f.det_score)) for f in faces]
        if self.backend == "mediapipe":
            h, w = img.shape[:2]
            res = self._impl.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            out = []
            for d in res.detections or []:
                b = d.location_data.relative_bounding_box
                out.append((b.xmin * w, b.ymin * h, b.width * w, b.height * h, float(d.score[0])))
            return out
        if self.backend == "haar":
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            found = self._impl.detectMultiScale(gray, 1.1, 6, minSize=(24, 24))
            return [(float(x), float(y), float(w), float(h), 0.6) for (x, y, w, h) in found]
        return []

    def detect_full(self, frame):
        """Whole frame plus a 2x pass over each quadrant, so small webcam faces are not missed."""
        faces = list(self.detect(frame))
        h, w = frame.shape[:2]
        if self.backend == "insightface" and w >= 1280:
            hw, hh = w // 2, h // 2
            for qx, qy in ((0, 0), (hw, 0), (0, hh), (hw, hh)):
                tile = frame[qy:qy + hh, qx:qx + hw]
                for (x, y, fw, fh, s) in self.detect(tile):
                    faces.append((x + qx, y + qy, fw, fh, s))
            faces = _nms(faces)
        return faces

    def detect_in_box(self, frame, box, upscale=2.0):
        """Faces inside box (x, y, w, h), detected on an upscaled crop; frame coordinates."""
        x, y, w, h = [int(round(v)) for v in box]
        H, W = frame.shape[:2]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        if x1 - x0 < 16 or y1 - y0 < 16:
            return []
        crop = frame[y0:y1, x0:x1]
        if upscale != 1.0:
            crop = cv2.resize(crop, None, fx=upscale, fy=upscale, interpolation=cv2.INTER_CUBIC)
        return [(fx / upscale + x0, fy / upscale + y0, fw / upscale, fh / upscale, s)
                for (fx, fy, fw, fh, s) in self.detect(crop)]


def _iou(a, b):
    ax1, ay1, ax2, ay2 = a[0], a[1], a[0] + a[2], a[1] + a[3]
    bx1, by1, bx2, by2 = b[0], b[1], b[0] + b[2], b[1] + b[3]
    iw = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    ih = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = iw * ih
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0 else 0.0


def _nms(faces, thr=0.4):
    faces = sorted(faces, key=lambda f: -f[4])
    keep = []
    for f in faces:
        if all(_iou(f, k) < thr for k in keep):
            keep.append(f)
    return keep


_DETECTOR = None


def get_detector():
    global _DETECTOR
    if _DETECTOR is None:
        _DETECTOR = FaceDetector()
        print(f"[facecam] face detector: {_DETECTOR.backend}")
    return _DETECTOR


# --------------------------------------------------------------------------- #
# Streamer face cluster
# --------------------------------------------------------------------------- #

MAX_CAM_FACE_H = 0.30     # a webcam overlay face is smaller than this (fraction of frame height)
MIN_CLUSTER_SHARE = 0.30  # the streamer's face must be in at least this share of the samples
CLUSTER_TOL = 0.07        # centre distance (fraction of frame width) within one cluster


def find_streamer_face(per_frame_faces, W, H):
    """Median face box (x, y, w, h) of the streamer, or None.

    The streamer is the biggest face that is present in (almost) as many samples as the most
    frequent face: posters / people in the background of the cam are smaller, faces in the
    watched content come and go. Returns (box, share, spread).
    """
    clusters = []
    for fi, faces in enumerate(per_frame_faces):
        for f in faces:
            if f[3] > H * MAX_CAM_FACE_H or f[3] < H * 0.025:
                continue
            cx, cy = f[0] + f[2] / 2, f[1] + f[3] / 2
            best, best_d = None, None
            for c in clusters:
                mx = np.median([g[0] + g[2] / 2 for _, g in c])
                my = np.median([g[1] + g[3] / 2 for _, g in c])
                d = np.hypot(cx - mx, cy - my)
                if d <= W * CLUSTER_TOL and (best_d is None or d < best_d):
                    best, best_d = c, d
            if best is None:
                clusters.append([(fi, f)])
            else:
                best.append((fi, f))
    n = max(1, len(per_frame_faces))
    cands = []
    for c in clusters:
        boxes = np.array([g[:4] for _, g in c])
        med = np.median(boxes, axis=0)
        # support: frames with a similar-sized face near this spot (a moving streamer can
        # split into several clusters; this counts them together)
        mcx, mcy, size = med[0] + med[2] / 2, med[1] + med[3] / 2, max(med[2], med[3])
        share = sum(
            any(np.hypot(f[0] + f[2] / 2 - mcx, f[1] + f[3] / 2 - mcy) <= max(W * CLUSTER_TOL, 1.2 * size)
                and 0.5 <= f[3] / max(1.0, med[3]) <= 2.0 for f in faces)
            for faces in per_frame_faces) / n
        spread = float(np.std(boxes[:, 0] + boxes[:, 2] / 2)) / W
        cut = 0.6 if med[1] < 2 else 1.0           # face cut by the frame top: poster/background
        cands.append((share, med, spread, cut))
    if not cands:
        return None
    top_share = max(c[0] for c in cands)
    if top_share < MIN_CLUSTER_SHARE:
        return None
    # The streamer: present in (almost) as many samples as the most frequent face, and the
    # biggest such face (background people / posters in the cam are smaller).
    pool = [c for c in cands if c[0] >= max(MIN_CLUSTER_SHARE, top_share * 0.7)]
    share, med, spread, _ = max(pool, key=lambda c: c[0] * np.sqrt(c[1][3]) * c[3])
    return tuple(float(v) for v in med), share, spread


# --------------------------------------------------------------------------- #
# Cam rectangle from the stability map
# --------------------------------------------------------------------------- #

MAP_W = 480  # analysis resolution


def stability_maps(frames):
    """(stability, persistent_edges) maps at MAP_W resolution.

    stability: fraction of samples where a pixel is close to its temporal median
    (high inside the webcam's static room, low over changing content).
    persistent_edges: fraction of samples where a pixel is an edge (overlay borders).
    """
    small = []
    for f in frames:
        h, w = f.shape[:2]
        g = cv2.cvtColor(cv2.resize(f, (MAP_W, int(round(MAP_W * h / w))), interpolation=cv2.INTER_AREA),
                         cv2.COLOR_BGR2GRAY)
        small.append(cv2.GaussianBlur(g, (5, 5), 0))
    stack = np.stack(small).astype(np.int16)
    med = np.median(stack, axis=0)
    stab = (np.abs(stack - med) < 14).mean(axis=0)
    edges = np.mean([cv2.Canny(s, 40, 110) > 0 for s in small], axis=0)
    return stab.astype(np.float32), edges.astype(np.float32)


def _best_step(profile, lo, hi, inside_is_right, min_contrast=0.12, edge_profile=None):
    """Index in [lo, hi] where `profile` changes from outside (low) to inside (high).

    inside_is_right: the cam lies at larger indices than the boundary.
    Returns (index, contrast) or (None, 0) when there is no clear step.
    """
    lo, hi = max(1, int(lo)), min(len(profile) - 1, int(hi))
    best, best_score = None, 0.0
    for b in range(lo, hi + 1):
        if inside_is_right:
            inside = profile[b:min(len(profile), b + 25)]
            outside = profile[max(0, b - 25):b]
        else:
            inside = profile[max(0, b - 25):b]
            outside = profile[b:min(len(profile), b + 25)]
        if len(inside) < 3 or len(outside) < 3:
            continue
        contrast = float(np.mean(inside) - np.mean(outside))
        score = contrast
        if edge_profile is not None:
            score += 0.5 * float(edge_profile[b])
        if score > best_score:
            best, best_score = b, score
    if best is None:
        return None, 0.0
    if inside_is_right:
        contrast = float(np.mean(profile[best:best + 25]) - np.mean(profile[max(0, best - 25):best]))
    else:
        contrast = float(np.mean(profile[max(0, best - 25):best]) - np.mean(profile[best:best + 25]))
    if contrast < min_contrast:
        return None, contrast
    return best, contrast


def _vline(edges, r0, r1, c):
    c0, c1 = max(0, c - 1), min(edges.shape[1], c + 2)
    return float(np.mean(np.max(edges[r0:r1, c0:c1], axis=1) > 0.5))


def _hline(edges, c0, c1, r):
    r0, r1 = max(0, r - 1), min(edges.shape[0], r + 2)
    return float(np.mean(np.max(edges[r0:r1, c0:c1], axis=0) > 0.5))


def cam_box_from_face(face, stab, edges, W, H, aspect=0.75):
    """Facecam rectangle (x, y, w, h) around the streamer's face.

    Sides: the strongest persistent straight border line (overlay frame) in reach of the
    face; the frame edge when the cam sits in a corner. Bottom: border line that also gives
    a plausible webcam aspect (about 4:3), else 4:3. Moving bodies do not count as borders.
    """
    mh, mw = stab.shape
    s = mw / float(W)
    fx, fy, fw, fh = face[0] * s, face[1] * s, face[2] * s, face[3] * s
    reach_x, reach_y = fw * 7.0, fh * 6.0
    r0, r1 = int(max(0, fy - fh * 0.3)), int(min(mh, fy + fh * 2.0))
    if r1 - r0 < 4:
        r0, r1 = int(max(0, fy)), int(min(mh, fy + fh + 4))

    def pick_x(lo, hi, frame_edge):
        lo, hi = int(max(0, lo)), int(min(mw - 1, hi))
        best, best_s = None, 0.0
        for c in range(lo, hi + 1):
            sc = _vline(edges, r0, r1, c)
            if sc > best_s:
                best, best_s = c, sc
        edge_close = abs(frame_edge - (fx if frame_edge == 0 else fx + fw)) <= reach_x
        if best is not None and best_s >= 0.4:
            # near the frame edge only a very clear border line beats it (people, mic
            # arms, counters inside the cam also make lines)
            if edge_close and (abs(best - frame_edge) <= 3 or best_s < 0.7):
                return frame_edge
            return best
        return frame_edge if edge_close else None

    left = pick_x(fx - reach_x, fx - fw * 0.6, 0)
    right = pick_x(fx + fw * 1.6, fx + fw + reach_x, mw)
    if left is None:
        left = max(0, fx - fw * 2.2)
    if right is None:
        right = min(mw, fx + fw * 3.2)
    left = 0 if left <= 3 else left
    right = mw if right >= mw - 3 else right
    cw = right - left
    c0, c1 = int(left + 2), int(right - 2)
    if c1 - c0 < 4:
        c0, c1 = int(fx), int(fx + fw)

    def pick_y(lo, hi, frame_edge, other, downward):
        lo, hi = int(max(0, lo)), int(min(mh - 1, hi))
        best, best_s, best_line = None, -9.0, 0.0
        for r in range(lo, hi + 1):
            line = _hline(edges, c0, c1, r)
            if line < 0.3:
                continue
            h = (r - other) if downward else (other - r)
            sc = line - 0.8 * abs(h / max(1.0, cw) - aspect) if downward else line
            if sc > best_s:
                best, best_s, best_line = r, sc, line
        edge_close = abs(frame_edge - (fy if frame_edge == 0 else fy + fh)) <= reach_y
        # the frame edge wins unless a clear border line runs across the whole cam width
        # (a banner / overlay above or below the cam)
        if edge_close and (best is None or abs(best - frame_edge) <= 3 or best_line < 0.6):
            return frame_edge
        return best

    top = pick_y(fy - reach_y, fy - fh * 0.25, 0, fy + fh, False)
    if top is None:
        top = max(0, fy - fh * 0.9)
    top = 0 if top <= 3 else top
    bottom = pick_y(fy + fh * 1.3, top + cw * 1.05, mh, top, True)
    if bottom is None:
        bottom = min(mh, top + cw * aspect)
    bottom = mh if bottom >= mh - 3 else bottom

    x, y = left / s, top / s
    w, h = (right - left) / s, (bottom - top) / s
    w = float(np.clip(w, face[2] * 2.0, W * 0.6))
    h = float(np.clip(h, face[3] * 2.0, H * 0.7))
    x = float(np.clip(x, 0, W - w))
    y = float(np.clip(y, 0, H - h))
    return (int(round(x)), int(round(y)), int(round(w)), int(round(h)))


# --------------------------------------------------------------------------- #
# Content rectangle
# --------------------------------------------------------------------------- #


def content_box(cam, W, H, out_w=1080, out_h=1920, min_top_ratio=0.30, gap=6):
    """Largest frame region that does not touch the cam, scored by what stays visible.

    Candidates: the strip left/right of the cam (full height) and above/below it (full
    width). Each is scored by the share of the frame it shows times how big it gets in
    the vertical output.
    """
    cx, cy, cw, ch = cam
    cands = []
    if cx > W * 0.25:
        cands.append((0, 0, cx - gap, H))
    if cx + cw < W * 0.75:
        cands.append((cx + cw + gap, 0, W - cx - cw - gap, H))
    if cy > H * 0.25:
        cands.append((0, 0, W, cy - gap))
    if cy + ch < H * 0.75:
        cands.append((0, cy + ch + gap, W, H - cy - ch - gap))
    if not cands:
        return (0, 0, W, H)
    max_con_h = out_h * (1 - min_top_ratio)

    def score(b):
        _, _, w, h = b
        disp_h = out_w * h / w
        visible = 1.0 if disp_h <= max_con_h else max_con_h / disp_h
        share = (w * h * visible) / float(W * H)
        size = min(1.0, disp_h / (0.4 * out_h))
        return share * size ** 0.5

    best = max(cands, key=score)
    x, y, w, h = best
    return (int(x) & ~1, int(y) & ~1, int(w) & ~1, int(h) & ~1)


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #


def detect_stream_layout(video_path, samples=60, start=0.0, end=None, detector=None, verbose=True):
    """Analyse a stream recording once. Returns a dict or None when no facecam was found.

    {"width", "height", "cam": [x,y,w,h], "face": [x,y,w,h], "content": [x,y,w,h],
     "share": float, "backend": str}
    """
    W, H, duration, _ = probe(video_path)
    det = detector or get_detector()
    times = sample_times(duration, samples, start, end)
    frames, faces = [], []
    for i, t in enumerate(times):
        fr = grab_frame(video_path, t, W, H)
        if fr is None:
            continue
        frames.append(fr)
        faces.append(det.detect_full(fr))
        if verbose and (i + 1) % 10 == 0:
            print(f"[facecam] analysed {i + 1}/{len(times)} frames")
    if len(frames) < 4:
        return None
    found = find_streamer_face(faces, W, H)
    if not found:
        if verbose:
            print("[facecam] no stable streamer face found")
        return None
    face, share, spread = found
    stab, edges = stability_maps(frames)
    cam = cam_box_from_face(face, stab, edges, W, H)
    content = content_box(cam, W, H)
    result = {
        "width": W, "height": H,
        "cam": list(cam), "face": [int(round(v)) for v in face],
        "content": list(content), "share": round(share, 3),
        "backend": det.backend,
    }
    if verbose:
        print(f"[facecam] streamer face in {share:.0%} of samples, cam={cam}, content={content}")
    return result


def classify_clip(video_path, layout, samples=8, detector=None):
    """Which layout fits this clip: ("stack", face_cx) | ("fullcam", face_box) | ("content", None).

    layout is the result of detect_stream_layout (may be None).
    """
    W, H, duration, _ = probe(video_path)
    det = detector or get_detector()
    times = sample_times(duration, samples)
    in_cam, cam_centres, big_faces = 0, [], []
    sx = W / float(layout["width"]) if layout else 1.0
    sy = H / float(layout["height"]) if layout else 1.0
    cam = None
    if layout:
        c = layout["cam"]
        cam = (c[0] * sx, c[1] * sy, c[2] * sx, c[3] * sy)
    for t in times:
        fr = grab_frame(video_path, t, W, H)
        if fr is None:
            continue
        if cam is not None:
            faces = [f for f in det.detect_in_box(fr, cam) if f[3] >= cam[3] * 0.08]
            if faces:
                f = max(faces, key=lambda f: f[2] * f[3])
                in_cam += 1
                cam_centres.append((f[0] + f[2] / 2, f[1] + f[3] / 2, f[2], f[3]))
                continue
        faces = [f for f in det.detect(fr) if f[3] >= H * 0.12]
        if faces:
            big_faces.append(max(faces, key=lambda f: f[2] * f[3]))
    n = max(1, len(times))
    if cam is not None and in_cam / n >= 0.4:
        arr = np.median(np.array(cam_centres), axis=0)
        return "stack", tuple(float(v) for v in arr)
    if len(big_faces) / n >= 0.5:
        arr = np.median(np.array([f[:4] for f in big_faces]), axis=0)
        return "fullcam", tuple(float(v) for v in arr)
    return "content", None


def load_or_detect(project_folder, video_path, samples=60, force=False):
    """Cached detect_stream_layout for a project folder."""
    cache = os.path.join(project_folder, "stream_layout_auto.json")
    if not force and os.path.exists(cache):
        try:
            with open(cache, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("source_size") == os.path.getsize(video_path):
                return data.get("layout")
        except Exception:
            pass
    layout = detect_stream_layout(video_path, samples=samples)
    try:
        with open(cache, "w", encoding="utf-8") as f:
            json.dump({"source_size": os.path.getsize(video_path), "layout": layout}, f, indent=2)
    except Exception:
        pass
    return layout


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Detect the facecam in a stream recording")
    ap.add_argument("video")
    ap.add_argument("--samples", type=int, default=60)
    ap.add_argument("--debug-image", help="write a JPG with the detected boxes")
    a = ap.parse_args()
    res = detect_stream_layout(a.video, samples=a.samples)
    print(json.dumps(res, indent=2))
    if res and a.debug_image:
        W, H, dur, _ = probe(a.video)
        fr = grab_frame(a.video, dur * 0.5, W, H).copy()
        for key, col in (("cam", (0, 0, 255)), ("content", (0, 255, 0)), ("face", (255, 0, 0))):
            x, y, w, h = res[key]
            cv2.rectangle(fr, (x, y), (x + w, y + h), col, 4)
        cv2.imwrite(a.debug_image, fr)

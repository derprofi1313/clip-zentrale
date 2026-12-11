"""
Stacked stream layout for Twitch-style recordings (9:16):

    +--------------------+
    |   FACECAM          |  top: the streamer's webcam, framed on the face,
    |   + SUBTITLES      |       with the subtitles in its lower part
    +--------------------+
    |   CONTENT          |  bottom: the whole stream picture EXCEPT the facecam
    |   (as big as it    |          (and the chat that usually hangs below it),
    |    fits)           |          scaled to the full output width
    +--------------------+

The facecam and content boxes are found automatically (scripts/stream_facecam.py)
or taken from a layout JSON (layouts/*.json). Every clip is checked on its own:
  stack   - streamer visible in the facecam box -> layout above
  fullcam - full-screen camera scene             -> 9:16 crop on the face
  content - no streamer visible                  -> content on a blurred background

For every rendered clip a sidecar final/<name>_stack.json records where the
subtitles go; adjust_subtitles.py reads it.
"""
import glob
import json
import os
import subprocess

from scripts import stream_facecam as fc

OUT_W, OUT_H = 1080, 1920

DEFAULTS = {
    "output": {"width": OUT_W, "height": OUT_H},
    "min_top_ratio": 0.30,     # auto mode: facecam area gets at least this share of the height
    "top_ratio": None,         # fixed facecam height (share of the output); None = auto (whole picture below)
    "content_fill": "crop",    # fixed height, picture lower than the area: crop its sides | blur: bars
    "content_x": 0.5,          # horizontal anchor when the sides of the picture are cropped (0 left, 1 right)
    "content_zoom": 1.0,       # >1 zooms into the content (crops its edges)
    "cam_fit": "cover",        # cover: fill the top area, cropped around the face | fit: whole cam
    "cam_min_keep": 0.55,      # cover never keeps less than this share of the cam width
    "cam_zoom": 1.0,           # >1 zooms into the facecam (tighter around the face)
    "cam_pan_x": 0.0,          # manual shift of the cam crop, share of the cam width (-0.5 .. 0.5)
    "cam_pan_y": 0.0,          # manual shift of the cam crop, share of the cam height
    "face_y": 0.40,            # where the face sits vertically in the top area (cover, tall crops)
    "subtitle_offset": 0.11,   # subtitle centre above the seam, as share of the output height
    "sharpen": True,
}


def _even(v):
    """Even size, at least 2."""
    v = int(round(v))
    return max(2, v - (v % 2))


def _even_pos(v):
    """Even position, may be 0."""
    v = int(round(v))
    return max(0, v - (v % 2))


def _clamp(v, lo, hi):
    return max(lo, min(v, hi))


def load_layout(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _boxes_from_json(layout, W, H):
    """Fixed boxes from a layout JSON (1920x1080 reference, scaled to the source)."""
    ref_w = layout.get("reference_width", 1920)
    ref_h = layout.get("reference_height", 1080)
    sx, sy = W / float(ref_w), H / float(ref_h)

    def box(b):
        return [b["x"] * sx, b["y"] * sy, b["w"] * sx, b["h"] * sy]

    cam = box(layout["cam"])
    content = box(layout["content"]) if "content" in layout else list(fc.content_box(cam, W, H))
    return {"width": W, "height": H, "cam": cam, "content": content}


# --------------------------------------------------------------------------- #
# Filter graphs
# --------------------------------------------------------------------------- #


def _sharp(opts):
    return ",unsharp=5:5:0.7:5:5:0.0" if opts.get("sharpen", True) else ""


def stack_graph(W, H, cam, content, face, opts):
    """(filter_complex, subtitle_y) for facecam on top, content below."""
    out_w, out_h = opts["output"]["width"], opts["output"]["height"]

    # ---- content (bottom) ----
    kx, ky, kw, kh = content
    z = max(1.0, float(opts.get("content_zoom", 1.0)))
    if z > 1.0:
        nw, nh = kw / z, kh / z
        kx, ky, kw, kh = kx + (kw - nw) / 2, ky + (kh - nh) / 2, nw, nh
    natural_h = out_w * kh / kw          # picture height at full output width
    blur_h = None                        # True: whole picture on a blurred copy of itself
    top_ratio = opts.get("top_ratio")
    if top_ratio:                        # fixed facecam height chosen by the user
        top_h = _even(out_h * _clamp(float(top_ratio), 0.12, 0.8))
        con_h = out_h - top_h
        if opts.get("content_fill") == "blur" and abs(natural_h - con_h) > 2:
            blur_h = True                # whole picture, blurred copy fills the rest
        elif natural_h > con_h:          # picture taller than the area: trim top/bottom
            keep_h = kw * con_h / out_w
            ky += (kh - keep_h) / 2
            kh = keep_h
        elif natural_h < con_h - 2:      # zoom in: crop the sides around content_x
            keep_w = kh * out_w / con_h
            kx += (kw - keep_w) * _clamp(float(opts.get("content_x", 0.5)), 0.0, 1.0)
            kw = keep_w
    else:                                # auto: the whole picture at full width
        max_con_h = out_h * (1 - opts["min_top_ratio"])
        con_h = natural_h
        if con_h > max_con_h:            # taller than allowed: trim top/bottom evenly
            keep_h = kw * max_con_h / out_w
            ky += (kh - keep_h) / 2
            kh = keep_h
            con_h = max_con_h
        con_h = _even(con_h)
        top_h = out_h - con_h

    # ---- facecam (top) ----
    cx, cy, cw, ch = cam
    fcx = face[0] if face else cx + cw / 2
    fcy = face[1] if face else cy + ch * 0.4
    target = out_w / float(top_h)
    cz = max(1.0, float(opts.get("cam_zoom", 1.0) or 1.0))
    pan_x = float(opts.get("cam_pan_x", 0.0) or 0.0) * cw
    pan_y = float(opts.get("cam_pan_y", 0.0) or 0.0) * ch
    letterbox_h = None
    if opts.get("cam_fit") == "fit":
        crop_w, crop_h = cw / cz, ch / cz
        letterbox_h = min(top_h, _even(out_w * crop_h / crop_w))
    elif cw / ch > target:
        crop_w, crop_h = ch * target, ch
        if crop_w < cw * opts["cam_min_keep"] and cz <= 1.0:
            crop_w = cw * opts["cam_min_keep"]
            letterbox_h = min(top_h, _even(out_w * ch / crop_w))
        crop_w, crop_h = crop_w / cz, crop_h / cz
    else:
        crop_w, crop_h = cw / cz, cw / target / cz
    x = _clamp(fcx - crop_w / 2 + pan_x, cx, cx + cw - crop_w)
    y = _clamp(fcy - crop_h * opts["face_y"] + pan_y, cy, cy + ch - crop_h)
    crop = (x, y, crop_w, crop_h)

    ax, ay, aw, ah = (_even_pos(crop[0]), _even_pos(crop[1]), _even(crop[2]), _even(crop[3]))
    aw, ah = min(aw, W - ax), min(ah, H - ay)
    bx, by, bw, bh = (_even_pos(kx), _even_pos(ky), _even(kw), _even(kh))
    bw, bh = min(bw, W - bx), min(bh, H - by)
    sharp = _sharp(opts)

    if blur_h:
        con = (f"[b]crop={bw}:{bh}:{bx}:{by},split[k1][k2];"
               f"[k2]scale={out_w}:{con_h}:force_original_aspect_ratio=increase,crop={out_w}:{con_h},"
               f"boxblur=24:2,eq=brightness=-0.15[kbg];"
               f"[k1]scale={out_w}:{con_h}:force_original_aspect_ratio=decrease:flags=lanczos[kfg];"
               f"[kbg][kfg]overlay=(W-w)/2:(H-h)/2,setsar=1[con]")
    else:
        con = f"[b]crop={bw}:{bh}:{bx}:{by},scale={out_w}:{con_h}:flags=lanczos,setsar=1[con]"
    if letterbox_h is None or letterbox_h >= top_h - 4:
        cam_chain = (f"[a]crop={aw}:{ah}:{ax}:{ay},scale={out_w}:{top_h}:flags=lanczos{sharp},"
                     f"setsar=1[cam]")
        sub_y = top_h - out_h * opts["subtitle_offset"]
    else:
        # Whole cam at full width, blurred copy behind it, subtitles in the band below
        cam_chain = (
            f"[a]crop={aw}:{ah}:{ax}:{ay},split[c1][c2];"
            f"[c2]scale={out_w}:{top_h}:force_original_aspect_ratio=increase,"
            f"crop={out_w}:{top_h},boxblur=24:2,eq=brightness=-0.12[cbg];"
            f"[c1]scale={out_w}:{letterbox_h}:flags=lanczos{sharp}[cfg];"
            f"[cbg][cfg]overlay=0:0,setsar=1[cam]"
        )
        band = top_h - letterbox_h
        sub_y = letterbox_h + band / 2 if band > out_h * 0.06 else top_h - out_h * opts["subtitle_offset"]

    graph = (f"[0:v]split=2[a][b];{cam_chain};{con};"
             f"[cam][con]vstack=inputs=2,format=yuv420p[v]")
    return graph, int(sub_y), {"top_h": top_h, "content_h": con_h,
                               "cam_crop": [ax, ay, aw, ah], "content_crop": [bx, by, bw, bh]}


def fullcam_graph(W, H, face, opts):
    out_w, out_h = opts["output"]["width"], opts["output"]["height"]
    crop_h = H
    crop_w = _even(min(W, H * out_w / out_h))
    fcx = face[0] + face[2] / 2
    x = _even_pos(_clamp(fcx - crop_w / 2, 0, W - crop_w))
    graph = (f"[0:v]crop={crop_w}:{crop_h}:{x}:0,scale={out_w}:{out_h}:flags=lanczos,"
             f"setsar=1,format=yuv420p[v]")
    return graph, int(out_h * 0.70), {"crop": [x, 0, crop_w, crop_h]}


def content_graph(W, H, content, opts):
    out_w, out_h = opts["output"]["width"], opts["output"]["height"]
    if content:
        bx, by = _even_pos(content[0]), _even_pos(content[1])
        bw, bh = _even(content[2]), _even(content[3])
    else:
        bx, by, bw, bh = 0, 0, _even(W), _even(H)
    fg_h = min(_even(out_w * bh / bw * 1.15), int(out_h * 0.6))  # slight zoom, crop sides
    graph = (
        f"[0:v]crop={bw}:{bh}:{bx}:{by},split[f][g];"
        f"[g]scale={out_w}:{out_h}:force_original_aspect_ratio=increase,crop={out_w}:{out_h},"
        f"boxblur=30:3,eq=brightness=-0.15[bg];"
        f"[f]scale=-2:{fg_h}:flags=lanczos,crop={out_w}:{fg_h}[fg];"
        f"[bg][fg]overlay=0:(H-h)/2,setsar=1,format=yuv420p[v]"
    )
    return graph, int(out_h / 2 + fg_h / 2 + out_h * 0.07), {"content_h": fg_h}


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #


def _ass_filter_path(path):
    return os.path.abspath(path).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def _encode(input_file, output_file, graph, subtitles=None):
    out = "[v]"
    if subtitles:  # burn the subtitles in the same pass (one encode instead of two)
        graph = f"{graph};[v]subtitles='{_ass_filter_path(subtitles)}'[vs]"
        out = "[vs]"
    base = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", input_file,
            "-filter_complex", graph, "-map", out, "-map", "0:a:0?"]
    tail = ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", output_file]
    try:
        subprocess.run(base + ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19",
                               "-b:v", "0", "-maxrate", "25M", "-bufsize", "50M"] + tail,
                       check=True, capture_output=True)
    except subprocess.CalledProcessError:
        subprocess.run(base + ["-c:v", "libx264", "-preset", "medium", "-crf", "18"] + tail,
                       check=True, capture_output=True)


def resolve_source_layout(project_folder, layout_arg):
    """(source_layout or None, options) for a project.

    layout_arg: "auto" (detect from the project's input.mp4) or a layout JSON path. A JSON
    with "cam" uses fixed boxes; without "cam" it only carries options/subtitle style and
    the boxes are detected.
    """
    opts = json.loads(json.dumps(DEFAULTS))
    user = {}
    if layout_arg and layout_arg != "auto":
        user = load_layout(layout_arg)
        for k, v in user.items():
            if k in opts and isinstance(v, dict) and isinstance(opts[k], dict):
                opts[k].update(v)
            elif not k.startswith("_"):
                opts[k] = v

    source = os.path.join(project_folder, "input.mp4")
    if "cam" in user:
        W, H, _, _ = fc.probe(source) if os.path.exists(source) else (1920, 1080, 0, 0)
        return _boxes_from_json(user, W, H), opts
    if not os.path.exists(source):
        print("[stream_layout] input.mp4 missing, facecam detection is done per clip.")
        return None, opts
    print("[stream_layout] Detecting facecam on the full recording...")
    return fc.load_or_detect(project_folder, source), opts


def _scale_layout(src_layout, W, H):
    sx = W / float(src_layout["width"])
    sy = H / float(src_layout["height"])

    def sc(b):
        return [b[0] * sx, b[1] * sy, b[2] * sx, b[3] * sy]

    return sc(src_layout["cam"]), sc(src_layout["content"])


def plan_clip(input_file, src_layout, opts, detector=None):
    """Decide layout + filter graph for one cut without encoding. Returns the sidecar dict."""
    W, H, _, _ = fc.probe(input_file)
    det = detector or fc.get_detector()
    layout = src_layout
    if layout is None:
        layout = fc.detect_stream_layout(input_file, samples=12, detector=det, verbose=False)
    mode, info = fc.classify_clip(input_file, layout, detector=det)
    if mode == "stack":
        cam, content = _scale_layout(layout, W, H)
        graph, sub_y, geo = stack_graph(W, H, cam, content, info, opts)
    elif mode == "fullcam":
        graph, sub_y, geo = fullcam_graph(W, H, info, opts)
    else:
        content = _scale_layout(layout, W, H)[1] if layout else None
        graph, sub_y, geo = content_graph(W, H, content, opts)
    return {"mode": mode, "subtitle_y": sub_y, "output_height": opts["output"]["height"],
            "output_width": opts["output"]["width"], "graph": graph,
            "input": os.path.abspath(input_file), **geo}


def render_clip(input_file, output_file, src_layout, opts, detector=None):
    """Render one cut. Returns the sidecar dict (mode, subtitle position, geometry)."""
    W, H, _, _ = fc.probe(input_file)
    det = detector or fc.get_detector()

    layout = src_layout
    if layout is None:  # no global detection: try on the clip itself
        layout = fc.detect_stream_layout(input_file, samples=12, detector=det, verbose=False)

    mode, info = fc.classify_clip(input_file, layout, detector=det)
    if mode == "stack":
        cam, content = _scale_layout(layout, W, H)
        graph, sub_y, geo = stack_graph(W, H, cam, content, info, opts)
    elif mode == "fullcam":
        graph, sub_y, geo = fullcam_graph(W, H, info, opts)
    else:
        content = _scale_layout(layout, W, H)[1] if layout else None
        graph, sub_y, geo = content_graph(W, H, content, opts)

    _encode(input_file, output_file, graph)
    out_h = opts["output"]["height"]
    return {"mode": mode, "subtitle_y": sub_y, "output_height": out_h,
            "output_width": opts["output"]["width"], **geo}


def plan(project_folder, layout_arg="auto"):
    """Step 1 of the fast path: choose the layout of every cut and store it in
    final/<base>_stack.json (subtitle position + filter graph). No encoding yet:
    render_planned() encodes layout and subtitles together afterwards."""
    src_layout, opts = resolve_source_layout(project_folder, layout_arg)
    if src_layout:
        print(f"[stream_layout] cam={[int(v) for v in src_layout['cam']]} "
              f"content={[int(v) for v in src_layout['content']]}")
    else:
        print("[stream_layout] No facecam found on the recording; clips are checked one by one.")
    cuts_folder = os.path.join(project_folder, "cuts")
    final_folder = os.path.join(project_folder, "final")
    os.makedirs(final_folder, exist_ok=True)
    files = sorted(glob.glob(os.path.join(cuts_folder, "*_original_scale.mp4")))
    if not files:
        print(f"No files found in {cuts_folder}.")
        return
    det = fc.get_detector()
    face_modes = {}
    for n, input_file in enumerate(files):
        name = os.path.basename(input_file)
        base = name.replace("_original_scale.mp4", "")
        try:
            index = int(name.split("_")[0])
        except ValueError:
            index = n
        side = plan_clip(input_file, src_layout, opts, detector=det)
        print(f"Stream layout [{side['mode']}]: {name} -> geplant")
        for stale in (f"{base}_timeline.json", f"{base}_coords.json", f"{base}.mp4"):
            p = os.path.join(final_folder, stale)
            if os.path.exists(p):
                os.remove(p)
        with open(os.path.join(final_folder, f"{base}_stack.json"), "w", encoding="utf-8") as f:
            json.dump(side, f, indent=2)
        face_modes[f"output{index:03d}"] = "1"
    with open(os.path.join(project_folder, "face_modes.json"), "w") as f:
        json.dump(face_modes, f)


def render_planned(project_folder):
    """Step 2 of the fast path: one encode per clip (layout + burned-in subtitles)
    straight into burned_sub/<base>_subtitled.mp4."""
    final_folder = os.path.join(project_folder, "final")
    subs_folder = os.path.join(project_folder, "subs_ass")
    out_folder = os.path.join(project_folder, "burned_sub")
    os.makedirs(out_folder, exist_ok=True)
    for side_path in sorted(glob.glob(os.path.join(final_folder, "*_stack.json"))):
        with open(side_path, "r", encoding="utf-8") as f:
            side = json.load(f)
        if not side.get("graph") or not os.path.exists(side.get("input", "")):
            continue
        base = os.path.basename(side_path)[:-len("_stack.json")]
        ass = os.path.join(subs_folder, f"{base}_processed.ass")
        if not os.path.exists(ass):
            print(f"[stream_layout] keine Untertitel für {base} – rendere ohne")
            ass = None
        out = os.path.join(out_folder, f"{base}_subtitled.mp4")
        print(f"Burning: {base}...")
        try:
            _encode(side["input"], out, side["graph"], subtitles=ass)
            print(f"Done: {out}")
        except subprocess.CalledProcessError as e:
            err = (e.stderr or b"").decode("utf-8", "replace")[-600:]
            print(f"Fail: {base}: {err}")


def edit(project_folder, layout_arg="auto"):
    src_layout, opts = resolve_source_layout(project_folder, layout_arg)
    if src_layout:
        print(f"[stream_layout] cam={[int(v) for v in src_layout['cam']]} "
              f"content={[int(v) for v in src_layout['content']]}")
    else:
        print("[stream_layout] No facecam found on the recording; clips are checked one by one.")

    cuts_folder = os.path.join(project_folder, "cuts")
    final_folder = os.path.join(project_folder, "final")
    os.makedirs(final_folder, exist_ok=True)

    files = sorted(glob.glob(os.path.join(cuts_folder, "*_original_scale.mp4")))
    if not files:
        print(f"No files found in {cuts_folder}.")
        return

    det = fc.get_detector()
    face_modes = {}
    for n, input_file in enumerate(files):
        name = os.path.basename(input_file)
        base = name.replace("_original_scale.mp4", "")
        try:
            index = int(name.split("_")[0])
        except ValueError:
            index = n
        output_file = os.path.join(final_folder, f"{base}.mp4")

        side = render_clip(input_file, output_file, src_layout, opts, detector=det)
        print(f"Stream layout [{side['mode']}]: {name} -> {os.path.basename(output_file)}")

        # Stale face-tracking timelines would override subtitle placement
        for stale in (f"{base}_timeline.json", f"{base}_coords.json"):
            p = os.path.join(final_folder, stale)
            if os.path.exists(p):
                os.remove(p)
        with open(os.path.join(final_folder, f"{base}_stack.json"), "w", encoding="utf-8") as f:
            json.dump(side, f, indent=2)
        face_modes[f"output{index:03d}"] = "1"

    with open(os.path.join(project_folder, "face_modes.json"), "w") as f:
        json.dump(face_modes, f)

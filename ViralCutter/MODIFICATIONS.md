# Modifications to ViralCutter

This folder is a modified copy of ViralCutter (GPL-3.0, Rafael Godoy Ebert,
<https://github.com/RafaelGodoyEbert/ViralCutter>, based on commit `dbe3215`).
Changes made in 2026 for Clip-Zentrale:

**New files**
- `scripts/clip_brain.py` – scene-aware two-pass clip selection with Gemini (sentence IDs,
  scene map, per-candidate context check) and word-accurate cut points.
- `scripts/stream_facecam.py` – facecam / content box detection for stream recordings.
- `scripts/stream_layout.py` – 9:16 stacked layout (facecam top, content bottom), layout
  planning and single-pass rendering together with the subtitles.
- `scripts/stream_signals.py` – loudness-based hype moments.
- `layouts/*.json` – layout and subtitle presets; `api_config.example.json`.

**Changed files**
- `main_improved.py` – `--layout` stream mode, plan + single-pass render.
- `scripts/create_viral_segments.py` – uses `clip_brain` (falls back to the original selection),
  hype markers in the transcript.
- `scripts/transcribe_video.py` – adaptive / configurable batch size (`VC_BATCH`), OOM fallback.
- `scripts/cut_segments.py` – higher intermediate quality.
- `scripts/adjust_subtitles.py`, `scripts/burn_subtitles.py` – subtitle position from the layout.
- `prompt.txt` – German Twitch-streamer prompt.

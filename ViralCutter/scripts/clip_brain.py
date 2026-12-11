"""
Scene-aware clip selection for long streams (Gemini).

Why: the old selection let the model quote 5-10 words of the start/end and searched them
again in the transcript. Misquotes and missing context produced clips that start in the
middle of a conversation or stop before the punchline.

How:
  1. Every transcript sentence gets an ID and a timestamp: `[412|12:34] text [LAUT]`.
  2. Pass 1 (per long chunk, with a summary of the previous chunk): the model first maps the
     scenes of the stream (topic changes, who is involved) and then proposes clip candidates
     as ID ranges with setup + payoff.
  3. Pass 2 (scene check): every candidate is shown again with ~35 sentences before and
     ~20 after it. The model fixes start/end so the clip begins where the situation begins
     and ends after the punchline + reaction, rates how understandable it is without the
     stream, and may drop it.
  4. Deterministic polish: start/end snap to sentence boundaries with real pauses (not into
     a running sentence), word-exact times, short tails so laughs/reactions are not cut,
     loud moments ([LAUT]) right after the end are included, min/max length enforced at
     sentence boundaries, overlaps removed.
"""
import json
import os
import re
import time

try:
    import google.generativeai as genai
except ImportError:  # pragma: no cover
    genai = None

CONJ = {"und", "aber", "oder", "weil", "dass", "denn", "also", "sondern", "deswegen", "deshalb",
        "trotzdem", "dann", "sonst", "obwohl", "wobei", "bzw", "sowie", "sodass", "damit", "nämlich"}
REPLY_START = {"ja", "nein", "nee", "genau", "stimmt", "richtig", "okay", "ok", "achso", "jo", "jaja"}


# --------------------------------------------------------------------------- #
# Transcript
# --------------------------------------------------------------------------- #


def load_lines(project_folder):
    """Sentence lines from WhisperX input.json: [{start, end, text, w0, w1}]."""
    path = os.path.join(project_folder, "input.json")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    lines = []
    for s in data.get("segments", []):
        text = (s.get("text") or "").strip()
        if not text:
            continue
        words = [w for w in s.get("words", []) if "start" in w and "end" in w]
        start = float(s.get("start", words[0]["start"] if words else 0))
        end = float(s.get("end", words[-1]["end"] if words else start))
        lines.append({
            "start": start, "end": end, "text": text,
            "w0": float(words[0]["start"]) if words else start,
            "w1": float(words[-1]["end"]) if words else end,
        })
    return lines


def fmt_t(s):
    s = int(max(0, s))
    h, m, x = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{x:02d}" if h else f"{m}:{x:02d}"


def mark_hype(lines, hype_events):
    """Index of the line each loud moment belongs to (the line playing when it happens,
    otherwise the last line before it)."""
    marked = {}
    j = 0
    for t, excess in sorted(hype_events or []):
        while j + 1 < len(lines) and lines[j + 1]["start"] <= t:
            j += 1
        marked[j] = max(marked.get(j, 0), excess)
    return marked


def render_lines(lines, a, b, hype_marks):
    out = []
    for i in range(max(0, a), min(len(lines), b + 1)):
        ln = lines[i]
        tag = " [LAUT]" if i in hype_marks else ""
        out.append(f"[{i}|{fmt_t(ln['start'])}] {ln['text']}{tag}")
    return "\n".join(out)


def stream_title(project_folder):
    src = os.path.join(project_folder, "cc_source.json")
    name = ""
    try:
        with open(src, "r", encoding="utf-8") as f:
            name = os.path.basename(json.load(f).get("source", ""))
    except Exception:
        pass
    name = name or os.path.basename(os.path.abspath(project_folder))
    name = re.sub(r"\.(mp4|mkv|mov|flv|ts|webm)$", "", name, flags=re.I)
    name = re.sub(r"[_]+", " ", name)
    return name.strip()


# --------------------------------------------------------------------------- #
# Gemini
# --------------------------------------------------------------------------- #


def _parse_json(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    i = text.find("{")
    if i >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(text[i:])
            return obj
        except Exception:
            pass
    return {}


def ask(prompt, api_key, model_name, temperature=0.35, log_path=None):
    if genai is None:
        raise ImportError("google-generativeai fehlt")
    genai.configure(api_key=api_key)
    cfg = genai.GenerationConfig(response_mime_type="application/json", temperature=temperature,
                                 max_output_tokens=16384)
    model = genai.GenerativeModel(model_name, generation_config=cfg)
    text = ""
    for attempt in range(6):
        try:
            resp = model.generate_content(prompt, request_options={"timeout": 600})
            text = resp.text
            break
        except Exception as e:
            err = str(e)
            if any(code in err for code in ("429", "500", "503", "504", "Quota", "overloaded", "Deadline")):
                m = re.search(r"retry in (\d+(?:\.\d+)?)s", err)
                wait = float(m.group(1)) + 3 if m else 15 * (attempt + 1)
                print(f"[ki] Gemini ausgelastet ({err[:80]}), warte {wait:.0f}s ...", flush=True)
                time.sleep(wait)
                continue
            print(f"[ki] Gemini-Fehler: {err[:300]}", flush=True)
            break
    if log_path:
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(prompt + "\n\n===== ANTWORT =====\n\n" + (text or ""))
        except Exception:
            pass
    return _parse_json(text)


# --------------------------------------------------------------------------- #
# Prompts
# --------------------------------------------------------------------------- #

BASICS = """You are the head editor of one of the biggest German Twitch clip channels (TikTok, YouTube Shorts, Reels). You know German streamer humor, Twitch slang, chat culture and what makes German Gen-Z audiences watch until the end and share.

STREAM: "{title}"
The transcript is speech-to-text of the stream (may contain recognition errors). It mixes the streamer, guests / callers / voice chat and the audio of whatever the streamer is watching (videos, TV, other streams). There are no speaker names: work out from context who is talking.

FORMAT: one line per sentence: `[ID|time] text`. IDs are consecutive integers. `[LAUT]` = the audio suddenly got much louder than around it (screaming, laughing fit, rage, several people shouting) – usually the reaction to what came just before."""

PASS1 = BASICS + """
{previous}
YOUR JOB, IN THIS ORDER:
1. UNDERSTAND THE STREAM. Read everything. Write a short summary of what happens in this part (who is there, what is being done/watched, running jokes).
2. MAP THE SCENES. Split this part into scenes: a scene is one situation / topic / conversation / video. Give each scene its first and last ID and a few words.
3. PICK THE {n} BEST CLIP CANDIDATES. Each candidate must be one complete mini-story from INSIDE one scene (or across two that belong together):
   - SETUP: the line where a stranger needs to start to get it (the question, the topic, the start of the story, what the streamer is reacting to). Never start with an answer whose question is missing, with "ja/genau/nee/okay", in the middle of a list, or with greetings/filler/reading chat names.
   - PAYOFF: the punchline, the absurd comment, the rage moment or the twist – and the REACTION after it (laughing, a comeback, a final comment). The clip ends after the reaction has landed, never on a question that is answered later, never on "pass auf / warte mal / guck mal" that announces something that comes later.
   - For reactions to videos: include just enough of the video for context AND the streamer's reaction. Only the video without the reaction is worthless.
   - Length {min_s:.0f}-{max_s:.0f} seconds (end time minus start time; aim for the middle of that range). If the story needs more time, pick the strongest complete part.
   - Prefer variety (different scenes). Skip ads, alerts, silence, music, pure gameplay without talking.
   - score 0-100: how likely it goes viral as a standalone short (be honest, spread the scores). standalone 0-10: how well a stranger understands it without the stream.

Return JSON only:
{{"summary": "...", "scenes": [{{"first_id": 0, "last_id": 0, "what": "..."}}],
 "clips": [{{"start_id": 0, "end_id": 0, "title": "...", "setup": "...", "payoff": "...", "why": "...", "standalone": 8, "score": 90}}]}}
title: German, max ~8 words, TikTok caption style, catchy but true to the moment, no hashtags/emojis. setup/payoff/why: German, one sentence each.

TRANSCRIPT:
{transcript}"""

PASS2 = BASICS + """

STREAM SUMMARY: {summary}

You get clip candidates, each with the surrounding transcript. Check every candidate like a strict editor who has to post it tomorrow:
- START: does the clip start exactly where a stranger needs to start? If the setup (question, topic, what is being reacted to) happens earlier, move start_id earlier. If the first lines are filler, greetings, unrelated talk or a pause, move start_id later. The first 2 seconds must already be interesting or set up the moment.
- END: does the clip end right after the payoff AND the reaction? If the punchline or the laugh/comeback comes later, move end_id later. If it drags on into another topic, cut earlier. Never end mid-thought, on a question, or on an announcement of something that happens later.
- LENGTH: {min_s:.0f}-{max_s:.0f} seconds (use the times).
- Drop (keep=false) candidates that only work with stream context, are boring once you read the surroundings, or duplicate a better candidate.
- Improve the title if a better, true one fits (German, max ~8 words, no hashtags/emojis).

Only use IDs that appear in that candidate's context.

Return JSON only:
{{"clips": [{{"cand": 1, "keep": true, "start_id": 0, "end_id": 0, "title": "...", "standalone": 8, "score": 90, "change": "what you changed and why (German, short)"}}]}}

CANDIDATES:
{candidates}"""


# --------------------------------------------------------------------------- #
# Boundary polish
# --------------------------------------------------------------------------- #


def _first_word(text):
    m = re.match(r"\W*(\w+)", text.lower())
    return m.group(1) if m else ""


class Snapper:
    def __init__(self, lines, hype_events):
        self.L = lines
        self.N = len(lines)
        self.hype = sorted(t for t, _ in (hype_events or []))

    def dur(self, a, b):
        return self.L[b]["w1"] - self.L[a]["w0"]

    def gap_before(self, i):
        return self.L[i]["start"] - self.L[i - 1]["end"] if i > 0 else 99.0

    def gap_after(self, i):
        return self.L[i + 1]["start"] - self.L[i]["end"] if i < self.N - 1 else 99.0

    def ends_sentence(self, i):
        t = self.L[i]["text"].rstrip()
        if t.endswith(("...", "…")):  # trailing off: the thought is not finished
            return False
        return t.endswith((".", "!", "?", '"', "“"))

    def good_start(self, i):
        if i == 0:
            return True
        fw = _first_word(self.L[i]["text"])
        if fw in CONJ:
            return False
        if fw in REPLY_START and self.gap_before(i) < 1.2:  # an answer: its question belongs in the clip
            return False
        return self.gap_before(i) >= 0.6 or (self.ends_sentence(i - 1) and self.gap_before(i) >= 0.15)

    def good_end(self, i):
        if i >= self.N - 1:
            return True
        return (self.ends_sentence(i) and self.gap_after(i) >= 0.25) or self.gap_after(i) >= 0.9

    def end_quality(self, i):
        return (2.0 if self.ends_sentence(i) else 0.0) + min(self.gap_after(i), 2.0)

    def fix(self, a, b, mn, mx):
        L, N = self.L, self.N
        a, b = max(0, min(a, N - 1)), max(0, min(b, N - 1))
        if b < a:
            a, b = b, a
        # start must not cut into a running sentence / start with "und", "weil" ...
        for _ in range(2):
            if not self.good_start(a) and a > 0 and self.dur(a - 1, b) <= mx:
                a -= 1
        # end on a finished sentence followed by a pause
        for _ in range(3):
            if not self.good_end(b) and b < N - 1 and self.dur(a, b + 1) <= mx:
                b += 1
        # too short: grow at the end first (the reaction), then at the start
        while self.dur(a, b) < mn:
            if b < N - 1 and self.dur(a, b + 1) <= mx:
                b += 1
            elif a > 0 and self.dur(a - 1, b) <= mx:
                a -= 1
            else:
                break
        # too long: cut at the best sentence boundary that keeps the length valid
        if self.dur(a, b) > mx:
            options = [j for j in range(a, b + 1) if mn <= self.dur(a, j) <= mx]
            if options:
                b = max(options, key=lambda j: (self.end_quality(j) + j / (b + 1.0)))
            else:  # one endless sentence: hard cut later
                b = a
                while b < N - 1 and self.dur(a, b + 1) <= mx:
                    b += 1
        return a, b

    def times(self, a, b, mx):
        L = self.L
        start = L[a]["w0"] - 0.12
        if a > 0:
            start = max(start, L[a - 1]["w1"] + 0.03)
        start = max(0.0, min(start, L[a]["w0"]))
        line_end = L[b]["w1"]
        nxt = L[b + 1]["w0"] if b < self.N - 1 else line_end + 2.0
        room = nxt - line_end
        end = line_end + max(0.15, min(0.7, room - 0.08))
        # a loud reaction right after the last sentence belongs to the clip
        for t in self.hype:
            if line_end < t <= line_end + 3.0:
                cand = min(t + 1.2, nxt - 0.05) if nxt > t else t + 0.6
                if cand - start <= mx + 1.5:
                    end = max(end, cand)
        return round(start, 3), round(end, 3)


# --------------------------------------------------------------------------- #
# Main entry
# --------------------------------------------------------------------------- #


def _chunks(lines, max_chars, overlap_lines=60):
    out, a = [], 0
    while a < len(lines):
        size, b = 0, a
        while b < len(lines) and size < max_chars:
            size += len(lines[b]["text"]) + 14
            b += 1
        out.append((a, b - 1))
        if b >= len(lines):
            break
        a = max(a + 1, b - overlap_lines)
    return out


def _int(v, default=0):
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return default


def select(project_folder, num, min_s, max_s, api_key, model_name, hype_events=None,
           chunk_chars=180000, themes=None):
    num, min_s, max_s = int(num), float(min_s), float(max_s)
    if max_s < min_s + 5:
        max_s = min_s + 5
    lines = load_lines(project_folder)
    if not lines:
        raise ValueError("Transkript leer")
    hype_marks = mark_hype(lines, hype_events)
    title = stream_title(project_folder)
    focus = (f"\nFOCUS: only pick clips about these topics: {themes}\n" if themes else "")
    total = lines[-1]["end"] - lines[0]["start"]
    debug = os.path.join(project_folder, "ki")
    os.makedirs(debug, exist_ok=True)

    # ---- Pass 1: understand + candidates per chunk ----
    chunks = _chunks(lines, max(20000, int(chunk_chars)))
    cands, summaries, prev = [], [], ""
    for ci, (a, b) in enumerate(chunks):
        share = (lines[b]["end"] - lines[a]["start"]) / max(1.0, total)
        n = max(3, int(round(num * share * 1.6)) + 2)
        print(f"Enviando chunk {ci + 1}/{len(chunks)} para o Gemini (Model: {model_name}) – "
              f"Szenen verstehen, {n} Kandidaten, Zeilen {a}-{b}", flush=True)
        previous = f"\nWHAT HAPPENED BEFORE THIS PART: {prev}\n" if prev else ""
        prompt = PASS1.format(title=title, previous=previous + focus, n=n, min_s=min_s, max_s=max_s,
                              transcript=render_lines(lines, a, b, hype_marks))
        res = ask(prompt, api_key, model_name, log_path=os.path.join(debug, f"pass1_teil{ci + 1}.txt"))
        prev = str(res.get("summary", ""))[:1500]
        if prev:
            summaries.append(prev)
        scenes = res.get("scenes") or []
        got = 0
        for c in res.get("clips") or []:
            s, e = _int(c.get("start_id"), -1), _int(c.get("end_id"), -1)
            if not (a <= s <= b and a <= e <= b) or e < s:
                continue
            c["start_id"], c["end_id"] = s, e
            cands.append(c)
            got += 1
        print(f"[ki] Teil {ci + 1}: {len(scenes)} Szenen erkannt, {got} Kandidaten", flush=True)
    if not cands:
        return {"segments": []}

    # ---- Pass 2: scene check of every candidate ----
    cands.sort(key=lambda c: _int(c.get("score")), reverse=True)
    cands = cands[:max(num + 4, int(num * 1.7))]
    summary = " ".join(summaries)[:4000] or "-"
    checked = {}
    batch = 6
    jobs = []
    for bi in range(0, len(cands), batch):
        part = cands[bi:bi + batch]
        blocks = []
        for k, c in enumerate(part, start=bi + 1):
            s, e = c["start_id"], c["end_id"]
            wa, wb = max(0, s - 35), min(len(lines) - 1, e + 20)
            blocks.append(
                f"### CANDIDATE {k}\nproposed: start_id={s} ({fmt_t(lines[s]['start'])}), "
                f"end_id={e} ({fmt_t(lines[e]['end'])}), length {lines[e]['end'] - lines[s]['start']:.0f}s\n"
                f"title: {c.get('title', '')}\nsetup: {c.get('setup', '')}\npayoff: {c.get('payoff', '')}\n"
                f"context (IDs {wa}-{wb}):\n{render_lines(lines, wa, wb, hype_marks)}\n")
        prompt = PASS2.format(title=title, summary=summary, min_s=min_s, max_s=max_s,
                              candidates="\n".join(blocks))
        jobs.append((bi, len(part), prompt))

    # the checks are independent: ask them in parallel (network only, no local load)
    print(f"[ki] Szenen-Check: {len(cands)} Kandidaten in {len(jobs)} parallelen Anfragen ...", flush=True)

    def run(job):
        bi, n, prompt = job
        return bi, n, ask(prompt, api_key, model_name, temperature=0.2,
                          log_path=os.path.join(debug, f"pass2_teil{bi // batch + 1}.txt"))

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as pool:
        for bi, n, res in pool.map(run, jobs):
            for r in res.get("clips") or []:
                k = _int(r.get("cand"), -1)
                if bi + 1 <= k <= bi + n:
                    checked[k] = r
    print(f"[ki] Szenen-Check fertig ({len(checked)}/{len(cands)} geprüft)", flush=True)

    # ---- merge, polish boundaries, rank ----
    snap = Snapper(lines, hype_events)
    results, dropped = [], []
    for k, c in enumerate(cands, start=1):
        r = checked.get(k, {})
        s, e = c["start_id"], c["end_id"]
        rs, re_ = _int(r.get("start_id"), s), _int(r.get("end_id"), e)
        if 0 <= rs <= re_ < len(lines) and abs(rs - s) <= 60 and abs(re_ - e) <= 60:
            s, e = rs, re_
        a, b = snap.fix(s, e, min_s, max_s)
        st, en = snap.times(a, b, max_s)
        score = _int(r.get("score"), _int(c.get("score")))
        standalone = _int(r.get("standalone"), _int(c.get("standalone"), 7))
        n_hype = sum(1 for t, _ in (hype_events or []) if st <= t <= en)
        final = min(100, round(score * (0.75 + 0.025 * min(10, standalone)) + min(6, 3 * n_hype)))
        reason = " ".join(x for x in (c.get("setup", ""), c.get("payoff", "")) if x).strip()
        why = c.get("why", "")
        if why and why not in reason:
            reason = (reason + " " + why).strip()
        seg = {
            "title": (r.get("title") or c.get("title") or "Clip").strip(),
            "start_time": st, "end_time": en, "duration": round(en - st, 3),
            "hook": (r.get("title") or c.get("title") or "").strip(),
            "reasoning": reason, "score": final, "ai_score": score, "standalone": standalone,
            "start_id": a, "end_id": b, "check": r.get("change", ""),
        }
        if r.get("keep") is False or standalone < 5:
            dropped.append(seg)
        else:
            results.append(seg)

    def pick(pool, chosen):
        for seg in sorted(pool, key=lambda x: x["score"], reverse=True):
            if len(chosen) >= num:
                break
            if all(min(seg["end_time"], o["end_time"]) - max(seg["start_time"], o["start_time"]) <= 3
                   for o in chosen):
                chosen.append(seg)
        return chosen

    chosen = pick(results, [])
    if len(chosen) < num:  # not enough strong clips: fill up with the best dropped ones
        chosen = pick(dropped, chosen)
    chosen.sort(key=lambda x: x["score"], reverse=True)
    with open(os.path.join(debug, "ergebnis.json"), "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "chosen": chosen, "dropped": dropped}, f, ensure_ascii=False, indent=2)
    print(f"[ki] {len(chosen)} Clips ausgewählt ({len(dropped)} beim Szenen-Check verworfen)", flush=True)
    return {"segments": chosen}

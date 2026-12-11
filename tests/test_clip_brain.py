"""Cut-point logic of the scene-aware clip selection (no network, no GPU)."""
from scripts import clip_brain as cb


def line(start, end, text):
    return {"start": start, "end": end, "text": text, "w0": start, "w1": end}


def make_lines():
    # 2.5 s sentences, 0.3 s pauses, a long pause before line 10
    out, t = [], 0.0
    texts = ["Hallo zusammen.", "und dann bin ich los", "Was ist da passiert?", "Ja, genau so war das.",
             "Wir gucken jetzt ein Video.", "Das ist ja krank!", "weil der einfach umfällt", "Unglaublich.",
             "Okay, weiter geht's.", "Nächstes Thema.", "Die Frage ist doch,", "warum macht man das?",
             "Keine Ahnung, Bro.", "Das war's."] * 4
    for i, txt in enumerate(texts):
        gap = 1.5 if i % 10 == 9 else 0.3
        out.append(line(t, t + 2.5, txt))
        t += 2.5 + gap
    return out


def test_start_not_on_conjunction_or_answer():
    lines = make_lines()
    sn = cb.Snapper(lines, [])
    a, _ = sn.fix(1, 9, 10, 60)      # line 1 starts with "und"
    assert not lines[a]["text"].lower().startswith("und")
    a, _ = sn.fix(3, 12, 10, 60)     # line 3 is an answer ("Ja, ...")
    assert a <= 2                    # its question is included


def test_length_limits_respected():
    lines = make_lines()
    sn = cb.Snapper(lines, [])
    for s, e in [(0, 1), (5, 40), (20, 22)]:
        a, b = sn.fix(s, e, 15, 45)
        st, en = sn.times(a, b, 45)
        assert 15 - 0.5 <= en - st <= 45 + 1.5, (s, e, st, en)


def test_end_on_finished_sentence():
    lines = make_lines()
    sn = cb.Snapper(lines, [])
    _, b = sn.fix(4, 6, 10, 60)      # line 6 "weil der einfach umfällt" has no full stop
    assert sn.ends_sentence(b) or sn.gap_after(b) >= 0.9


def test_hype_after_end_extends_clip():
    lines = make_lines()
    end_line = 7
    t = lines[end_line]["end"] + 0.2
    st, en = cb.Snapper(lines, [(t, 9.0)]).times(4, end_line, 60)
    assert en > t


def test_mark_hype_and_chunks():
    lines = make_lines()
    marks = cb.mark_hype(lines, [(lines[5]["start"] + 0.5, 6.0)])
    assert 5 in marks
    chunks = cb._chunks(lines, 300, overlap_lines=3)
    assert chunks[0][0] == 0 and chunks[-1][1] == len(lines) - 1
    assert all(b >= a for a, b in chunks)


def test_render_lines_has_ids_and_times():
    lines = make_lines()
    txt = cb.render_lines(lines, 0, 2, {1: 5.0})
    assert txt.splitlines()[0].startswith("[0|0:00]")
    assert "[LAUT]" in txt.splitlines()[1]

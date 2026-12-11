"""Filter-graph geometry of the 9:16 stream layout (no ffmpeg needed)."""
import copy
import re

from scripts import stream_layout as sl

W, H = 1920, 1080
CAM = [1520, 0, 400, 312]
CONTENT = [0, 0, 1514, 1080]
FACE = (1775, 120)


def opts(**kw):
    o = copy.deepcopy(sl.DEFAULTS)
    o.update(kw)
    return o


def crops(graph):
    return [tuple(map(int, m)) for m in re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", graph)]


def test_auto_shows_whole_picture():
    g, sub_y, geo = sl.stack_graph(W, H, CAM, CONTENT, FACE, opts())
    assert geo["top_h"] + geo["content_h"] == 1920
    assert geo["content_crop"] == [0, 0, 1514, 1080]
    assert 0 < sub_y < geo["top_h"]


def test_fixed_top_ratio_changes_split():
    _, _, geo = sl.stack_graph(W, H, CAM, CONTENT, FACE, opts(top_ratio=0.42))
    assert abs(geo["top_h"] - 0.42 * 1920) <= 2
    assert geo["content_crop"][2] < 1514          # picture is zoomed in (sides cropped)


def test_blur_fill_keeps_whole_picture():
    g, _, geo = sl.stack_graph(W, H, CAM, CONTENT, FACE, opts(top_ratio=0.3, content_fill="blur"))
    assert "boxblur" in g and geo["content_crop"][2] == 1514


def test_cam_zoom_and_pan():
    _, _, a = sl.stack_graph(W, H, CAM, CONTENT, FACE, opts())
    _, _, b = sl.stack_graph(W, H, CAM, CONTENT, FACE, opts(cam_zoom=1.6))
    _, _, c = sl.stack_graph(W, H, CAM, CONTENT, FACE, opts(cam_zoom=1.6, cam_pan_x=-0.2))
    assert b["cam_crop"][2] < a["cam_crop"][2]
    assert c["cam_crop"][0] < b["cam_crop"][0]


def test_crops_even_and_inside_source():
    for o in (opts(), opts(top_ratio=0.55), opts(cam_zoom=2.5, cam_pan_y=0.5), opts(cam_fit="fit")):
        g, _, _ = sl.stack_graph(W, H, CAM, CONTENT, FACE, o)
        for w, h, x, y in crops(g):
            if w <= W and h <= H:  # source crops (output crops are 1080 wide)
                assert w % 2 == 0 and h % 2 == 0
                assert x + w <= W and y + h <= H


def test_subtitle_path_escaping():
    p = sl._ass_filter_path("C:\\a b\\it's.ass")
    assert "\\:" in p and "\\'" in p and "\\\\" not in p.replace("\\:", "").replace("\\'", "")

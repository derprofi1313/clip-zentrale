"""Facecam detection logic on synthetic data (no video, no face model)."""
import numpy as np

from scripts import stream_facecam as fc

W, H = 1920, 1080


def test_streamer_beats_poster_and_video_guest():
    frames = []
    for i in range(40):
        faces = [(1810, 8, 20, 26, 0.9)]                          # poster in the cam: always there, tiny
        if i % 10:                                                # streamer: 90 %, moves a bit
            faces.append((1680 + (i % 5) * 12, 70 + (i % 3) * 6, 66, 80, 0.95))
        if i % 3 == 0:                                            # guest in the watched video: 1/3
            faces.append((530, 190, 186, 250, 0.95))
        frames.append(faces)
    box, share, _ = fc.find_streamer_face(frames, W, H)
    assert 1650 < box[0] < 1760 and box[3] > 60
    assert share >= 0.8


def test_cam_box_follows_overlay_border_not_body():
    mw, mh = fc.MAP_W, int(round(fc.MAP_W * H / W))
    s = mw / W
    stab = np.full((mh, mw), 0.3, np.float32)
    edges = np.zeros((mh, mw), np.float32)
    x0, h0 = int(1484 * s), int(332 * s)                         # true cam: (1484, 0, 436, 332)
    edges[:h0, x0] = 0.9                                          # left border line of the overlay
    edges[h0, x0:] = 0.9                                          # bottom border line
    edges[: h0 // 2, int(1700 * s)] = 0.6                         # a mic arm / body edge inside the cam
    cam = fc.cam_box_from_face((1632, 64, 87, 109), stab, edges, W, H)
    x, y, w, h = cam
    assert abs(x - 1484) <= 8 and y == 0 and abs(x + w - 1920) <= 8
    assert abs(h - 332) <= 12

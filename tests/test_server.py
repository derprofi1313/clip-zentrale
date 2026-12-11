"""The control center starts and answers on any OS (no GPU, no models)."""
import os

from fastapi.testclient import TestClient


def test_basic_endpoints(tmp_path, monkeypatch):
    import server

    monkeypatch.setattr(server, "SETTINGS_FILE", str(tmp_path / "settings.json"))
    c = TestClient(server.app)
    assert c.get("/").status_code == 200
    s = c.get("/api/settings").json()
    assert s["performance"] in ("eco", "balanced", "full")
    assert isinstance(c.get("/api/projects").json(), (list, dict))
    places = c.get("/api/browse").json()["dirs"]
    assert any(os.path.isdir(p["path"]) for p in places)
    assert c.get("/api/job").status_code == 200


def test_venv_python_falls_back():
    import clip_stream

    assert os.path.exists(clip_stream.venv_python())

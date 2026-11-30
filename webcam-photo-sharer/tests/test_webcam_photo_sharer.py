import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import filesharer  # noqa: E402
from filesharer import FileSharer, direct_tmpfiles_link  # noqa: E402
from webcam import Webcam  # noqa: E402


class FakeCamera:
    """Stands in for cv2.VideoCapture: returns a blue-ish frame."""
    opened = True

    def __init__(self, index):
        self.released = False

    def isOpened(self):
        return self.opened

    def read(self):
        frame = np.zeros((48, 64, 3), dtype=np.uint8)
        frame[:] = (200, 100, 0)  # BGR
        return True, frame

    def release(self):
        self.released = True


class BrokenCamera(FakeCamera):
    opened = False


def test_webcam_start_read_capture_stop(tmp_path):
    cam = Webcam(folder=tmp_path, video_capture=FakeCamera)
    assert cam.read() is None
    cam.start()
    assert cam.is_running
    frame = cam.read()
    assert frame.shape == (48, 64, 3) and tuple(frame[0, 0]) == (0, 100, 200)  # RGB
    path = cam.capture()
    assert path.exists() and path.suffix == ".png"
    cam.stop()
    assert not cam.is_running


def test_webcam_reports_missing_camera(tmp_path):
    with pytest.raises(RuntimeError, match="Couldn't open camera"):
        Webcam(folder=tmp_path, video_capture=BrokenCamera).start()


def test_capture_needs_a_running_camera(tmp_path):
    with pytest.raises(RuntimeError, match="Start the camera"):
        Webcam(folder=tmp_path, video_capture=FakeCamera).capture()


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / "photo.png"
    path.write_bytes(b"\x89PNG fake")
    return path


def test_share_with_tmpfiles(monkeypatch, photo):
    calls = {}

    def fake_post(url, **kwargs):
        calls["url"] = url
        return FakeResponse({"status": "success", "data": {"url": "http://tmpfiles.org/123/photo.png"}})

    monkeypatch.setattr(filesharer.requests, "post", fake_post)
    assert FileSharer(photo).share() == "https://tmpfiles.org/dl/123/photo.png"
    assert calls["url"] == filesharer.TMPFILES_URL


def test_share_with_filestack(monkeypatch, photo):
    calls = {}

    def fake_post(url, **kwargs):
        calls.update(url=url, **kwargs)
        return FakeResponse({"url": "https://cdn.filestackcontent.com/abc123"})

    monkeypatch.setattr(filesharer.requests, "post", fake_post)
    assert FileSharer(photo, api="KEY").share() == "https://cdn.filestackcontent.com/abc123"
    assert calls["url"] == filesharer.FILESTACK_URL
    assert calls["params"]["key"] == "KEY" and calls["headers"]["Content-Type"] == "image/png"


def test_filestack_bad_key(monkeypatch, photo):
    monkeypatch.setattr(filesharer.requests, "post", lambda url, **kw: FakeResponse({}, 403))
    with pytest.raises(RuntimeError, match="API key"):
        FileSharer(photo, api="WRONG").share()


def test_ssl_interception_is_explained(monkeypatch, photo):
    def fake_post(url, **kwargs):
        raise filesharer.requests.exceptions.SSLError("self-signed certificate")

    monkeypatch.setattr(filesharer.requests, "post", fake_post)
    with pytest.raises(filesharer.UploadError, match="intercepting"):
        FileSharer(photo).share()


def test_no_connection_is_explained(monkeypatch, photo):
    def fake_post(url, **kwargs):
        raise filesharer.requests.exceptions.ConnectionError("down")

    monkeypatch.setattr(filesharer.requests, "post", fake_post)
    with pytest.raises(filesharer.UploadError, match="Couldn't reach tmpfiles.org"):
        FileSharer(photo).share()


def test_share_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        FileSharer(tmp_path / "nope.png").share()


def test_direct_tmpfiles_link():
    assert direct_tmpfiles_link("https://tmpfiles.org/dl/1/a.png") == "https://tmpfiles.org/dl/1/a.png"
    assert direct_tmpfiles_link("https://example.com/a.png") == "https://example.com/a.png"


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="needs a display")
def test_window_flow(monkeypatch, tmp_path):
    from main import App
    app = App(webcam=Webcam(folder=tmp_path, video_capture=FakeCamera), api_key="")
    try:
        app.toggle_camera()
        assert app.start_button.cget("text") == "Stop"
        app.capture()
        assert app.photo_path.exists() and app.image_screen.winfo_manager() == "pack"
        monkeypatch.setattr(filesharer.requests, "post", lambda url, **kw: FakeResponse(
            {"data": {"url": "https://tmpfiles.org/9/p.png"}}))
        app.create_link()
        for _ in range(50):
            app.update()
            if app.link_text.get():
                break
            app.after(20)
        assert app.link_text.get() == "https://tmpfiles.org/dl/9/p.png"
        assert str(app.copy_button.cget("state")) == "normal"
    finally:
        app.close()

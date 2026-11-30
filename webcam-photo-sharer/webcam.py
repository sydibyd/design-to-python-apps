"""Webcam object, as described in design.txt."""

from datetime import datetime
from pathlib import Path

import cv2


class Webcam:
    """The computer's camera.

    start() turns it on, read() returns the latest frame for the preview,
    capture() saves the latest frame as a photo, stop() turns it off.
    """

    def __init__(self, camera_index=0, folder="captures", video_capture=cv2.VideoCapture):
        self.camera_index = camera_index
        self.folder = Path(folder)
        self._video_capture = video_capture
        self._camera = None
        self._last_frame = None

    @property
    def is_running(self):
        return self._camera is not None

    def start(self):
        """Turn the camera on. Raises RuntimeError if no camera can be opened."""
        if self.is_running:
            return
        camera = self._video_capture(self.camera_index)
        if not camera.isOpened():
            camera.release()
            raise RuntimeError(
                f"Couldn't open camera {self.camera_index}. Check that a webcam is connected "
                "and that no other app is using it.")
        self._camera = camera

    def stop(self):
        """Turn the camera off."""
        if self._camera is not None:
            self._camera.release()
        self._camera = None

    def read(self):
        """Return the current frame as an RGB image (NumPy array), or None."""
        if not self.is_running:
            return None
        ok, frame = self._camera.read()
        if not ok:
            return None
        self._last_frame = frame
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    def capture(self):
        """Save the latest frame as a PNG in self.folder and return its path."""
        if self._last_frame is None and self.read() is None:
            raise RuntimeError("There is no picture to capture. Start the camera first.")
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / f"photo-{datetime.now():%Y%m%d-%H%M%S}.png"
        if not cv2.imwrite(str(path), self._last_frame):
            raise RuntimeError(f"Couldn't save the photo to {path}.")
        return path

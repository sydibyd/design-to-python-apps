"""Webcam Photo Sharer: a desktop window with two screens.

Camera screen: Start / Stop the webcam, Capture a photo.
Image screen:  Create Link (uploads the photo), Copy the link, Open it in the browser.

Set FILESTACK_API_KEY to upload with Filestack; otherwise tmpfiles.org is used.
"""

import os
import queue
import threading
import tkinter as tk
import webbrowser
from tkinter import ttk

from PIL import Image, ImageTk

from filesharer import FileSharer, UploadError
from webcam import Webcam

PREVIEW_SIZE = (640, 480)
FRAME_DELAY_MS = 30


class App(tk.Tk):
    def __init__(self, webcam=None, api_key=None):
        super().__init__()
        self.title("Webcam Photo Sharer")
        self.resizable(False, False)
        self.webcam = webcam or Webcam()
        self.api_key = api_key if api_key is not None else os.environ.get("FILESTACK_API_KEY")
        self.photo_path = None
        self._results = queue.Queue()

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TButton", padding=(14, 8), font=("TkDefaultFont", 11))
        style.configure("Status.TLabel", foreground="#5b6b68")

        self.camera_screen = self._build_camera_screen()
        self.image_screen = self._build_image_screen()
        self.show_camera_screen()
        self.protocol("WM_DELETE_WINDOW", self.close)

    # ---------- Camera screen ----------
    def _build_camera_screen(self):
        screen = ttk.Frame(self, padding=16)
        self.camera_view = tk.Label(screen, bg="#15201e", fg="#d3dcda",
                                    text="Camera is off.\nPress Start to turn it on.",
                                    font=("TkDefaultFont", 13))
        self._fix_size(self.camera_view)
        self.camera_view.grid(row=0, column=0, sticky="nsew")
        self.start_button = ttk.Button(screen, text="Start", command=self.toggle_camera)
        self.start_button.grid(row=1, column=0, sticky="ew", pady=(12, 6))
        self.capture_button = ttk.Button(screen, text="Capture", command=self.capture,
                                         state="disabled")
        self.capture_button.grid(row=2, column=0, sticky="ew")
        self.camera_status = ttk.Label(screen, style="Status.TLabel", wraplength=PREVIEW_SIZE[0])
        self.camera_status.grid(row=3, column=0, sticky="w", pady=(8, 0))
        return screen

    def _fix_size(self, label):
        # A blank 1x1 image makes width/height count in pixels instead of characters.
        label._blank = tk.PhotoImage(width=1, height=1)
        label.configure(image=label._blank, compound="center",
                        width=PREVIEW_SIZE[0], height=PREVIEW_SIZE[1])

    def toggle_camera(self):
        if self.webcam.is_running:
            self.webcam.stop()
            self.start_button.configure(text="Start")
            self.capture_button.configure(state="disabled")
            self._show_on(self.camera_view, None, "Camera is off.\nPress Start to turn it on.")
            self.camera_status.configure(text="")
            return
        try:
            self.webcam.start()
        except RuntimeError as error:
            self.camera_status.configure(text=str(error))
            return
        self.start_button.configure(text="Stop")
        self.capture_button.configure(state="normal")
        self.camera_status.configure(text="")
        self._update_preview()

    def _update_preview(self):
        if not self.webcam.is_running:
            return
        frame = self.webcam.read()
        if frame is not None:
            self._show_on(self.camera_view, Image.fromarray(frame))
        self.after(FRAME_DELAY_MS, self._update_preview)

    def capture(self):
        try:
            self.photo_path = self.webcam.capture()
        except RuntimeError as error:
            self.camera_status.configure(text=str(error))
            return
        self.webcam.stop()
        self.start_button.configure(text="Start")
        self.capture_button.configure(state="disabled")
        self.show_image_screen()

    # ---------- Image screen ----------
    def _build_image_screen(self):
        screen = ttk.Frame(self, padding=16)
        screen.columnconfigure((0, 1), weight=1, uniform="half")
        self.image_view = tk.Label(screen, bg="#15201e")
        self._fix_size(self.image_view)
        self.image_view.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.link_button = ttk.Button(screen, text="Create Link", command=self.create_link)
        self.link_button.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 6))
        self.link_text = tk.StringVar()
        self.link_entry = ttk.Entry(screen, textvariable=self.link_text, state="readonly",
                                    font=("TkFixedFont", 11))
        self.link_entry.grid(row=2, column=0, columnspan=2, sticky="ew", ipady=4)
        self.copy_button = ttk.Button(screen, text="Copy", command=self.copy_link, state="disabled")
        self.copy_button.grid(row=3, column=0, sticky="ew", pady=(6, 0), padx=(0, 3))
        self.open_button = ttk.Button(screen, text="Open", command=self.open_link, state="disabled")
        self.open_button.grid(row=3, column=1, sticky="ew", pady=(6, 0), padx=(3, 0))
        self.image_status = ttk.Label(screen, style="Status.TLabel", wraplength=PREVIEW_SIZE[0])
        self.image_status.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(screen, text="Back to camera", command=self.show_camera_screen).grid(
            row=5, column=0, columnspan=2, sticky="e", pady=(8, 0))
        return screen

    def create_link(self):
        self.link_button.configure(state="disabled")
        self.image_status.configure(text="Uploading…")
        sharer = FileSharer(self.photo_path, api=self.api_key)

        def upload():
            try:
                self._results.put(("ok", sharer.share()))
            except Exception as error:  # shown to the user, not raised
                self._results.put(("error", error))

        threading.Thread(target=upload, daemon=True).start()
        self.after(100, self._check_upload)

    def _check_upload(self):
        try:
            outcome, value = self._results.get_nowait()
        except queue.Empty:
            self.after(100, self._check_upload)
            return
        self.link_button.configure(state="normal")
        if outcome == "ok":
            self.link_text.set(value)
            self.copy_button.configure(state="normal")
            self.open_button.configure(state="normal")
            note = "" if self.api_key else " (tmpfiles.org deletes it after 60 minutes)"
            self.image_status.configure(text="Link created" + note)
        else:
            if not isinstance(value, UploadError):
                value = f"Something went wrong ({value}). Try again."
            self.image_status.configure(text=f"Upload failed. {value}")

    def copy_link(self):
        self.clipboard_clear()
        self.clipboard_append(self.link_text.get())
        self.image_status.configure(text="Link copied")

    def open_link(self):
        webbrowser.open(self.link_text.get())

    # ---------- Switching screens ----------
    def show_camera_screen(self):
        self.image_screen.pack_forget()
        self.camera_screen.pack()

    def show_image_screen(self):
        self.camera_screen.pack_forget()
        self._show_on(self.image_view, Image.open(self.photo_path))
        self.link_text.set("")
        self.copy_button.configure(state="disabled")
        self.open_button.configure(state="disabled")
        self.link_button.configure(state="normal")
        self.image_status.configure(text=f"Saved {self.photo_path}")
        self.image_screen.pack()

    def _show_on(self, label, image, text=""):
        if image is None:
            label.configure(image=label._blank, text=text)
            return
        image = image.copy()
        image.thumbnail(PREVIEW_SIZE)
        photo = ImageTk.PhotoImage(image)
        label._photo = photo
        label.configure(image=photo, text="")

    def close(self):
        self.webcam.stop()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()

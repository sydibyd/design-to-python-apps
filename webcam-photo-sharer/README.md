# Webcam Photo Sharer

A desktop app that turns on your webcam, lets you capture a photo, uploads it to the web and gives you a link you can share.

![Camera screen and image screen](examples/screens.png)

*Screenshots taken with a test pattern in place of a real camera.*

## Design

From [`design.txt`](design.txt) and the two-screen sketch (Camera screen → Image screen):

| Object | Attributes | Methods |
|--------|------------|---------|
| `Webcam` | | `start()`, `stop()`, `capture()` |
| `FileSharer` | `filepath`, `api` | `share()` |

| Screen | What's on it |
|--------|--------------|
| Camera | Live camera view, **Start** (turns into **Stop**), **Capture** |
| Image | The photo, **Create Link**, the link, **Copy**, **Open**, plus **Back to camera** |

## How it works

- `Webcam` uses [OpenCV](https://opencv.org/) to read frames from camera 0. The window shows a new frame about 30 times a second.
- **Capture** saves the current frame as `captures/photo-<date>-<time>.png`, turns the camera off and opens the image screen.
- **Create Link** runs `FileSharer.share()` in the background, so the window doesn't freeze while uploading.
- **Copy** puts the link on the clipboard and **Open** opens it in your browser.

### Where photos are uploaded

`FileSharer` has two options, chosen by the `api` attribute:

| `api` | Service | Account needed | How long the link works |
|-------|---------|----------------|-------------------------|
| empty (default) | [tmpfiles.org](https://tmpfiles.org) | No | 60 minutes |
| a Filestack API key | [Filestack](https://www.filestack.com) | Yes (free plan) | Until you delete the file |

To use Filestack, sign up, copy your API key from the Filestack dashboard and start the app with it:

```bash
FILESTACK_API_KEY=your-key-here python main.py
```

Uploaded photos can be opened by anyone who has the link.

## Files

| File | Purpose |
|------|---------|
| `webcam.py` | `Webcam` class |
| `filesharer.py` | `FileSharer` class |
| `main.py` | The app window (Tkinter) with the two screens |
| `tests/` | Tests for the camera, uploading and the window, with a stand-in camera and no real uploads |

## Run it on Ubuntu

Tkinter, which draws the window, comes from Ubuntu's packages rather than pip:

```bash
sudo apt install -y python3-tk python3-venv
```

Then set up once, from this folder:

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

Run the app:

```bash
python main.py
```

Press **Start**, then **Capture**, then **Create Link**.

## Troubleshooting

**"Couldn't make a secure connection"** (or `CERTIFICATE_VERIFY_FAILED ... self-signed certificate`)

Something between your computer and the upload site is intercepting the secure connection, so the app refuses to send the photo. To see who is intercepting it, run:

```bash
curl -sv https://tmpfiles.org -o /dev/null 2>&1 | grep -iE "issuer|SSL certificate"
```

- An issuer named after an antivirus product (Kaspersky, ESET, Avast, ...): turn off its HTTPS/SSL scanning, or add its certificate to Ubuntu with the two commands below.
- An issuer named after your company or school: ask IT for their certificate, then add it to Ubuntu with the two commands below.
- Anything else, or `curl` fails too: your network is blocking or filtering the site. Try another network, or use Filestack instead.

Adding a certificate (`their-certificate.crt`) to Ubuntu:

```bash
sudo cp their-certificate.crt /usr/local/share/ca-certificates/
```

```bash
sudo update-ca-certificates
```

The app trusts the certificates Ubuntu trusts (through the `truststore` package), so it works after that.

**"Couldn't open camera 0"**: check that the webcam is plugged in and that no other app (a browser tab, a video call) is using it.

**Tests:**

```bash
pip install pytest
```

```bash
python -m pytest tests
```

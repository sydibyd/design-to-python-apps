"""FileSharer object, as described in design.txt."""

import mimetypes
from pathlib import Path

import requests

FILESTACK_URL = "https://www.filestackapi.com/api/store/S3"
TMPFILES_URL = "https://tmpfiles.org/api/v1/upload"


class FileSharer:
    """Uploads a file to the web and returns a link anyone can open.

    filepath: the file to upload
    api:      a Filestack API key (https://www.filestack.com). Links made with
              Filestack stay online. Leave it empty to use tmpfiles.org instead,
              which needs no account but deletes files after 60 minutes.
    """

    def __init__(self, filepath, api=None, timeout=60):
        self.filepath = Path(filepath)
        self.api = api or None
        self.timeout = timeout

    def share(self):
        """Upload the file and return its public link."""
        if not self.filepath.is_file():
            raise FileNotFoundError(f"{self.filepath} doesn't exist.")
        if self.api:
            return self._share_with_filestack()
        return self._share_with_tmpfiles()

    def _share_with_filestack(self):
        content_type = mimetypes.guess_type(self.filepath.name)[0] or "application/octet-stream"
        response = requests.post(
            FILESTACK_URL,
            params={"key": self.api, "filename": self.filepath.name},
            data=self.filepath.read_bytes(),
            headers={"Content-Type": content_type},
            timeout=self.timeout,
        )
        if response.status_code in (401, 403):
            raise RuntimeError("Filestack refused the upload. Check your API key.")
        response.raise_for_status()
        return response.json()["url"]

    def _share_with_tmpfiles(self):
        with self.filepath.open("rb") as file:
            response = requests.post(TMPFILES_URL, files={"file": (self.filepath.name, file)},
                                     timeout=self.timeout)
        response.raise_for_status()
        page_url = response.json()["data"]["url"]
        return direct_tmpfiles_link(page_url)


def direct_tmpfiles_link(page_url):
    """tmpfiles.org returns a page link (https://tmpfiles.org/123/photo.png).
    Adding /dl/ gives the link that opens the image itself."""
    url = page_url.replace("http://", "https://", 1)
    prefix = "https://tmpfiles.org/"
    if url.startswith(prefix) and not url.startswith(prefix + "dl/"):
        url = prefix + "dl/" + url[len(prefix):]
    return url

"""FileSharer object, as described in design.txt."""

import mimetypes
from pathlib import Path

import requests

try:
    # Also trust the certificates Ubuntu trusts (e.g. ones added by your company
    # or antivirus), not only the list that ships with requests.
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

FILESTACK_URL = "https://www.filestackapi.com/api/store/S3"
TMPFILES_URL = "https://tmpfiles.org/api/v1/upload"


class UploadError(RuntimeError):
    """An upload problem explained in plain words."""


def _post(url, service, **kwargs):
    try:
        return requests.post(url, **kwargs)
    except requests.exceptions.SSLError:
        raise UploadError(
            f"Couldn't make a secure connection to {service}. Something on your computer or "
            "network (antivirus HTTPS scanning, a firewall, VPN, proxy or network filter) is "
            "intercepting it. Try another network, or use Filestack (see the README).") from None
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        raise UploadError(f"Couldn't reach {service}. Check your internet connection and try again.") from None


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
        response = _post(
            FILESTACK_URL, "Filestack",
            params={"key": self.api, "filename": self.filepath.name},
            data=self.filepath.read_bytes(),
            headers={"Content-Type": content_type},
            timeout=self.timeout,
        )
        if response.status_code in (401, 403):
            raise UploadError("Filestack refused the upload. Check your API key.")
        response.raise_for_status()
        return response.json()["url"]

    def _share_with_tmpfiles(self):
        with self.filepath.open("rb") as file:
            response = _post(TMPFILES_URL, "tmpfiles.org",
                             files={"file": (self.filepath.name, file)}, timeout=self.timeout)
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

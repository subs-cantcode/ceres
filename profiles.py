import os
from pathlib import Path

from PySide6.QtWebEngineCore import QWebEngineProfile


def ensure_private_dir(path):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass
    return path


def data_dir():
    root = os.environ.get("XDG_DATA_HOME")
    base = Path(root) if root else Path.home() / ".local/share"
    return ensure_private_dir(base / "aihub")


class ProfileStore:
    """All providers share one persistent profile (PODAGC shared mode)."""

    def __init__(self):
        self.profiles = {}
        self.base = data_dir()
        self._shared = None

    def get(self, provider_id):
        if self._shared is None:
            folder = ensure_private_dir(self.base / "shared")
            cache = ensure_private_dir(folder / "cache")
            profile = QWebEngineProfile("podagc-shared", None)
            profile.setPersistentStoragePath(str(folder))
            profile.setCachePath(str(cache))
            profile.setPersistentCookiesPolicy(
                QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
            )
            profile.downloadRequested.connect(self._on_download_requested)
            self._shared = profile
            self.profiles["shared"] = profile
        return self._shared

    def _on_download_requested(self, download):
        try:
            url = download.url().toString()
        except Exception:
            url = ""
        print(f"Download blocked: {url}", flush=True)
        download.cancel()

    def shutdown(self):
        for profile in list(self.profiles.values()):
            profile.deleteLater()
        self.profiles.clear()
        self._shared = None
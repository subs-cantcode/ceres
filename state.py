import json
import os
import tempfile
from pathlib import Path

from providers import PROVIDERS, is_allowed_url
from themes import DEFAULT_PALETTE, PALETTES

VERSION = 1
DEFAULT_WINDOW = [1280, 800]
BY_ID = {p["id"]: p for p in PROVIDERS}


def ensure_private_dir(path):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass
    return path


def config_dir():
    root = os.environ.get("XDG_CONFIG_HOME")
    base = Path(root) if root else Path.home() / ".config"
    return ensure_private_dir(base / "aihub")


def state_path():
    return config_dir() / "state.json"


def empty_state():
    return {
        "version": VERSION,
        "open": [],
        "urls": {},
        "splitters": {},
        "window": list(DEFAULT_WINDOW),
        "palette": DEFAULT_PALETTE,
    }


def _valid_sizes(value):
    if not isinstance(value, list) or len(value) < 2:
        return None
    try:
        sizes = [int(x) for x in value]
    except (TypeError, ValueError):
        return None
    if any(x <= 0 for x in sizes):
        return None
    return sizes


def normalize_state(raw):
    if not isinstance(raw, dict):
        return empty_state()
    if raw.get("version") != VERSION:
        return empty_state()

    raw_open = raw.get("open")
    open_ids = []
    if isinstance(raw_open, list):
        valid = {p["id"] for p in PROVIDERS}
        seen = set()
        for pid in raw_open:
            if isinstance(pid, str) and pid in valid and pid not in seen:
                seen.add(pid)
                open_ids.append(pid)

    urls = {}
    raw_urls = raw.get("urls")
    if isinstance(raw_urls, dict):
        for pid, url in raw_urls.items():
            provider = BY_ID.get(pid)
            if provider and isinstance(url, str) and is_allowed_url(provider, url):
                urls[pid] = url

    splitters = {}
    raw_splitters = raw.get("splitters")
    if isinstance(raw_splitters, dict):
        for key in ("h", "top", "bottom", "v"):
            sizes = _valid_sizes(raw_splitters.get(key))
            if sizes:
                splitters[key] = sizes

    window = list(DEFAULT_WINDOW)
    raw_window = raw.get("window")
    if isinstance(raw_window, list) and len(raw_window) == 2:
        try:
            w, h = int(raw_window[0]), int(raw_window[1])
            if w >= 400 and h >= 300:
                window = [w, h]
        except (TypeError, ValueError):
            pass

    palette = raw.get("palette")
    if palette not in PALETTES:
        palette = DEFAULT_PALETTE

    return {
        "version": VERSION,
        "open": open_ids,
        "urls": urls,
        "splitters": splitters,
        "window": window,
        "palette": palette,
    }


def load_state(path=None):
    path = Path(path) if path is not None else state_path()
    if not path.exists():
        return empty_state()
    try:
        with path.open("r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError) as exc:
        print(f"State: could not load {path}: {exc}", flush=True)
        return empty_state()
    return normalize_state(raw)


def save_state(state, path=None):
    path = Path(path) if path is not None else state_path()
    ensure_private_dir(path.parent)
    clean = normalize_state(state)

    fd, tmp_name = tempfile.mkstemp(
        prefix=".state.", suffix=".tmp", dir=str(path.parent)
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(clean, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        try:
            tmp_path.chmod(0o600)
        except OSError:
            pass
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
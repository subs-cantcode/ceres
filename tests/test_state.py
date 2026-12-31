import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from state import empty_state, load_state, normalize_state, save_state
from themes import DEFAULT_PALETTE


class StateTests(unittest.TestCase):
    def test_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            self.assertEqual(load_state(path), empty_state())

    def test_broken_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            path.write_text("{not json", encoding="utf-8")
            self.assertEqual(load_state(path), empty_state())

    def test_wrong_version_returns_empty(self):
        self.assertEqual(normalize_state({"version": 99}), empty_state())

    def test_normalizes_open_order_and_urls(self):
        raw = {
            "version": 1,
            "open": ["deepseek", "claude", "unknown"],
            "urls": {
                "claude": "https://claude.ai/chat/abc",
                "deepseek": "https://evil.example/chat",
                "gemini": "http://gemini.google.com/app",
            },
            "splitters": {"h": [600, 600], "v": [400, -1]},
            "window": [1000, 700],
            "palette": "Midnight",
        }
        out = normalize_state(raw)
        self.assertEqual(out["open"], ["deepseek", "claude"])
        self.assertEqual(out["urls"], {"claude": "https://claude.ai/chat/abc"})
        self.assertEqual(out["splitters"], {"h": [600, 600]})
        self.assertEqual(out["window"], [1000, 700])
        self.assertEqual(out["palette"], "Midnight")

    def test_invalid_palette_falls_back(self):
        out = normalize_state({"version": 1, "palette": "Neon"})
        self.assertEqual(out["palette"], DEFAULT_PALETTE)

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            data = {
                "version": 1,
                "open": ["claude", "deepseek"],
                "urls": {"claude": "https://claude.ai"},
                "splitters": {"h": [500, 500]},
                "window": [1280, 800],
                "palette": "Plum",
            }
            save_state(data, path)
            self.assertTrue(path.exists())
            self.assertEqual(load_state(path), data)
            mode = path.stat().st_mode & 0o777
            self.assertEqual(mode, 0o600)


if __name__ == "__main__":
    unittest.main()
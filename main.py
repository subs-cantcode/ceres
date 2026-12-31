import os
import sys
from pathlib import Path

from PySide6.QtCore import QLockFile
from PySide6.QtGui import QFont, QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication

from profiles import ProfileStore
from state import config_dir, load_state
from themes import apply_theme
from window import MainWindow

HERE = Path(__file__).resolve().parent


def acquire_instance_lock():
    lock_path = config_dir() / "instance.lock"
    lock = QLockFile(str(lock_path))
    if not lock.tryLock(100):
        return None
    return lock


def main():
    os.umask(0o077)
    os.environ["QT_STYLE_OVERRIDE"] = "Fusion"

    app = QApplication(sys.argv)
    app.setApplicationName("Ceres")
    app.setDesktopFileName("Ceres")

    icon_path = HERE / "ceres.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    lock = acquire_instance_lock()
    if lock is None:
        print("AI Hub is already running.", flush=True)
        sys.exit(0)

    app.setStyle("Fusion")

    families = QFontDatabase.families()
    family = next(
        (f for f in ("Source Serif 4", "Source Serif Pro",
                     "Source Serif 4 SmText") if f in families),
        "",
    )
    if family:
        font = QFont(family)
    else:
        print("Note: Source Serif 4 not found; using system font.", flush=True)
        font = QFont()
    font.setPointSize(10)
    app.setFont(font)

    profiles = ProfileStore()
    initial_state = load_state()
    apply_theme(app, initial_state["palette"])

    window = MainWindow(profiles, initial_state)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
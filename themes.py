from pathlib import Path

from PySide6.QtGui import QColor, QPalette

PALETTES = {
    "Charcoal": {
        "background": "#181716",
        "background2": "#22201E",
        "surface": "#262523",
        "surface2": "#302E2B",
        "text": "#E8E2D6",
        "muted": "#9C968A",
        "accent": "#5FB3A8",
        "accent2": "#3F8F86",
    },
    "Midnight": {
        "background": "#10141D",
        "background2": "#1A2130",
        "surface": "#1F2633",
        "surface2": "#2A3345",
        "text": "#DCE3F0",
        "muted": "#8C97AB",
        "accent": "#7AA2F7",
        "accent2": "#4C74D9",
    },
    "Forest": {
        "background": "#101512",
        "background2": "#1A221C",
        "surface": "#202922",
        "surface2": "#2B372E",
        "text": "#DEE6DC",
        "muted": "#8F9C90",
        "accent": "#8FBF7F",
        "accent2": "#5F9350",
    },
    "Plum": {
        "background": "#16111B",
        "background2": "#211A28",
        "surface": "#29222F",
        "surface2": "#362D3E",
        "text": "#E9E0EE",
        "muted": "#A193AA",
        "accent": "#C792EA",
        "accent2": "#9B63C4",
    },
}

DEFAULT_PALETTE = "Charcoal"
CURRENT = dict(PALETTES[DEFAULT_PALETTE])


def _blend(hex_a, hex_b, ratio):
    a = hex_a.lstrip("#")
    b = hex_b.lstrip("#")
    ra, ga, ba = int(a[0:2], 16), int(a[2:4], 16), int(a[4:6], 16)
    rb, gb, bb = int(b[0:2], 16), int(b[2:4], 16), int(b[4:6], 16)
    r = round(ra + (rb - ra) * ratio)
    g = round(ga + (gb - ga) * ratio)
    bl = round(ba + (bb - ba) * ratio)
    return f"#{r:02X}{g:02X}{bl:02X}"


def tokens_for(name):
    p = PALETTES.get(name, PALETTES[DEFAULT_PALETTE])
    return {
        "background": p["background"],
        "background2": p["background2"],
        "surface": p["surface"],
        "surface2": p["surface2"],
        "text": p["text"],
        "muted": p["muted"],
        "accent": p["accent"],
        "accent2": p["accent2"],
        "hover": _blend(p["surface"], p["text"], 0.10),
        "pressed": _blend(p["surface"], p["text"], 0.20),
        "border": _blend(p["surface"], p["text"], 0.08),
    }


def apply_theme(app, name):
    if name not in PALETTES:
        name = DEFAULT_PALETTE
    tokens = tokens_for(name)
    CURRENT.clear()
    CURRENT.update(tokens)

    qpalette = app.palette()
    qpalette.setColor(QPalette.ColorRole.Window, QColor(tokens["background"]))
    qpalette.setColor(QPalette.ColorRole.WindowText, QColor(tokens["text"]))
    qpalette.setColor(QPalette.ColorRole.Base, QColor(tokens["background"]))
    qpalette.setColor(QPalette.ColorRole.Text, QColor(tokens["text"]))
    qpalette.setColor(QPalette.ColorRole.Button, QColor(tokens["surface"]))
    qpalette.setColor(QPalette.ColorRole.ButtonText, QColor(tokens["text"]))
    qpalette.setColor(QPalette.ColorRole.Highlight, QColor(tokens["accent"]))
    qpalette.setColor(QPalette.ColorRole.HighlightedText, QColor(tokens["background"]))
    app.setPalette(qpalette)

    qss = (Path(__file__).resolve().parent / "theme.qss").read_text(encoding="utf-8")
    # Longest names first so @background2 isn't clobbered by @background.
    for key in sorted(tokens, key=len, reverse=True):
        qss = qss.replace(f"@{key}", tokens[key])
    app.setStyleSheet(qss)

    return tokens
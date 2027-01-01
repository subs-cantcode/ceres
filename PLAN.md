# PLAN: AI Hub (working name)

## Instructions for the coding AI
- Build one phase at a time. Stop after each and wait for my test results.
- Keep the code small and readable. I am learning Python.
- Check APIs against the installed PySide6 version. Do not guess.
- Do not add features listed under "Out of scope".

## 1. Goal
A personal Linux app showing several AI chat websites side by side, replacing many browser tabs and reducing RAM use.

**Native:** Linux
**Target:** Windows, MacOS

## 2. Stack
- Python + PySide6 (Qt Widgets) + Qt WebEngine
- System packages: `pyside6`, `qt6-webengine`, `adobe-source-serif-fonts`
- App source under 10 MB (system packages not counted)
- No telemetry, no other third-party dependencies

## 3. Providers
| Name | URL |
|---|---|
| Claude | https://claude.ai |
| Gemini | https://gemini.google.com/app |
| DeepSeek | https://chat.deepseek.com |
| Perplexity | https://www.perplexity.ai |

Define them in one list so adding a provider takes one line.

## 4. Layout
```
┌──┬──────────────┬──────────────┐
│☰ │Claude        │ Gemini       │
│  ├──────────────┼──────────────┤
│⚙ │ DeepSeek     │ Perplexity   │
└──┴──────────────┴──────────────┘
```
- Slim left sidebar. `☰` opens the provider picker (checkboxes).
- 1 pane: full. 2: side by side. 3: three columns. 4: 2×2.
- One pane per provider. Draggable dividers. Panes cannot collapse to zero.
- Changing the selection resets panes to equal sizes.
- Each pane has a thin header: name, reload, maximize, close.
- Nothing selected: show "Pick an AI from the sidebar".
- Load failure: show the reason and a Retry button.

## 5. Look
| Token | Value |
|---|---|
| Background | `#1C1B1A` |
| Surface | `#262523` |
| Text | `#E8E2D6` |
| Muted text | `#9C968A` |
| Accent / focus | `#5FB3A8` |

The table above is the default, "Charcoal". `⚙` in the sidebar opens a palette picker. Anyone contributing can add more color palettes of their choice by downloading the source code. 

| Palette | Background | Surface | Text | Muted | Accent |
|---|---|---|---|---|---|
| Charcoal | `#1C1B1A` | `#262523` | `#E8E2D6` | `#9C968A` | `#5FB3A8` |
| Midnight | `#151A24` | `#1F2633` | `#DCE3F0` | `#8C97AB` | `#7AA2F7` |
| Forest | `#161C18` | `#202922` | `#DEE6DC` | `#8F9C90` | `#8FBF7F` |
| Plum | `#1D1822` | `#29222F` | `#E9E0EE` | `#A193AA` | `#C792EA` |

- Keep palettes in `themes.py`; `theme.qss` uses placeholders filled from the chosen one.
- Apply instantly, without reloading pages. Save as `"palette"` in `state.json`.
- Palettes style the app UI only, not the websites. Build this in phase 5.

Font: Source Serif 4, app UI only. Websites keep their own fonts. The focused pane gets a 1px accent border.

## 6. Shortcuts
| Key | Action |
|---|---|
| Ctrl+1–4 | Focus pane |
| Ctrl+B | Provider picker |
| Ctrl+M | Maximize / restore pane |
| Ctrl+R | Reload pane |
| Ctrl+Q | Quit |
| Esc | Close overlay or picker |

## 7. Behavior
**Sleep**
- A hidden provider starts a 5 minute timer, then its page is set to `Discarded`.
- Showing it again cancels the timer or reloads the saved URL.
- Maximize-hidden panes follow the same rule.

**Restore**
- Save selection, order, chat URLs, divider sizes and window size.
- Save on every change, not only on quit. Write atomically.
- Only restore URLs on that provider's own domain.
- Pages reload after relaunch. Unsent text is lost.

**Close**
- Closing the window quits completely. No tray, autostart, background service or push notifications.
- Destroy pages before their profiles. Confirm no `QtWebEngineProcess` remains.

**Single instance:** a second launch must not open a second copy.

**Links**
- A clicked external link opens an in-app overlay with "Open in browser" and close.
- The overlay uses an off-the-record profile, destroyed on close.
- Login pop-ups are not links: open them in a dialog sharing that provider's profile.

## 8. Privacy and security
- One persistent profile per provider, in `~/.local/share/aihub/`.
- App data folders readable by my user only (`0700`).
- Deny mic, camera, location, screen capture, notifications.
- Block file uploads, downloads and clipboard reading. Copy buttons must still work.
- Never disable the Chromium sandbox or ignore certificate errors.
- Inject no scripts into provider sites.

**Limits:** chats live on provider servers. Logins stored on disk are not protected from malware running as my user.

## 9. Structure
```
aihub/
  main.py        start, single instance
  window.py      sidebar, picker, splitters
  pane.py        web view, header, sleep timer
  overlay.py     link viewer
  profiles.py    storage, permissions
  state.py       save / restore
  providers.py   provider list
  theme.qss      colors, fonts
tests/
  test_state.py
```
State file: `~/.config/aihub/state.json`
```json
{"version": 1,
 "open": ["claude", "deepseek"],
 "urls": {"claude": "https://claude.ai"},
 "splitters": [[600, 600]],
 "window": [1280, 800]}
```
A missing or broken file falls back to an empty start. Log errors to the terminal, never chat content.

## 10. Phases
| Phase | Build | Done when |
|---|---|---|
| 0 | Throwaway test: load all four sites | I can log in, chat and copy. RAM compared with my browser |
| 1 | Window, sidebar, picker, panes | 1–4 layouts work |
| 2 | Profiles, restore, single instance | Logins and layout survive relaunch |
| 3 | Sleep, full quit | RAM drops after 5 min; no leftover processes |
| 4 | Overlay, permissions | Links and pop-ups behave; permissions denied |
| 5 | Theme, shortcuts, `.desktop` launcher | Opens from the GNOME app grid |

**Do not pass phase 0 without my results.**

## 11. Risks
| Risk | Fallback |
|---|---|
| Google blocks sign-in (Gemini) | Keep Gemini in the normal browser |
| A site's bot check fails | Report it; do not try to bypass it |
| RAM savings are small | Run 2 panes, or reconsider the project |
| Copy buttons fail | Allow clipboard write only, if Qt permits; otherwise ask me |

## 12. Suggestions (optional, after v1)
1. Zoom per pane (`Ctrl +/-`), useful in 2×2. I would add this first.
2. Saved layout presets.
3. "Never sleep" toggle for one pane.
4. Show each pane's memory use.
5. Send one prompt to all panes. Fragile, and needs script injection.

## Out of scope for v1
Tabs, voice, file uploads, broadcast prompt, sync, packaging for other systems.

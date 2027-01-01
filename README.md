<p align="center">
  <img src="ceres.png" width="128" alt="Ceres icon">
</p>

<h1 align="center">Ceres</h1>

<p align="center">
  <b>Hub for every known AI.</b><br>
  A minimal Linux desktop app that puts your AI chats side by side.
</p>

---

## Download

- **AppImage (Linux x86_64 — recommended):**
  [Download Ceres-x86_64.AppImage](https://github.com/subs-cantcode/ceres/releases/latest/download/Ceres-x86_64.AppImage)
  ```sh
  chmod +x Ceres-x86_64.AppImage
  ./Ceres-x86_64.AppImage

## What it is
The name Ceres sounds unfamiliar but it sounds cool since its name of an asteriod and I thought it up for myself. It is simple app, which replaces a pile of browser 30-40 tabs you've been working on, with a clean desktop window for the AI services you actually use. This was indeed needed to reduce distraction from other tabs and helps you keep focused on single app while working on another browser. The app consists of these following AI porviders:

- **Perplexity**
- **ChatGPT**
- **DeepSeek**
- **Antigravity**
- **Grok**
- **Claude**

Each service runs in its own pane, side by side. Hidden panes go to sleep after 5 minutes so they stop eating RAM. One shared profile keeps your logins across restarts.

Built for **CachyOS / GNOME / Wayland**, single user, with **Python + PySide6 + Qt WebEngine**.

## Features

- **1–4 pane layouts** — full width, side by side, 3 columns, or 2×2
- **Drag pane headers** to swap panes
- **Double-click a pane header** to maximize / restore
- **Right-click a pane header** for Reload / Maximize / Close
- **Provider picker** (`☰`) that closes when you click outside
- **4 gradient palettes** — Charcoal, Midnight, Forest, Plum — applied instantly without reloading pages
- **Rounded card UI** with focus border on the active pane
- **Sleep mode** — hidden or maximize-hidden panes are discarded after 5 minutes and wake on show
- **Restore** — selection, order, chat URLs, divider sizes, window size and palette survive relaunch
- **Single instance** — launching again does not open a second copy
- **External links** open in an in-app overlay with “Open in browser”
- **Login pop-ups** open in a dialog sharing the provider's profile
- **Permissions denied** — mic, camera, location, screen capture, notifications, clipboard read, mouse lock, local fonts
- **Uploads and downloads blocked**
- **Clean quit** — no leftover `QtWebEngineProcess`

## Screenshots

![Ceres — 2 panes](docs/demo-screenshot-1.png)
![Ceres — 3 panes](docs/demo-screenshot-2.png)
![Ceres — another layout](docs/demo-screenshot-3.png)
![Ceres — another layout](docs/demo-screenshot-4.png)

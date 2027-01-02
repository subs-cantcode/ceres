<p align="center">
  <img src="src-tauri/icons/ceres.png" width="128" alt="Ceres icon">
</p>

<h1 align="center">Ceres</h1>

<p align="center">
  <b>Hub for every known AI.</b><br>
  A minimal desktop app that puts your AI chats side by side.
</p>

<p align="center">
  <a href="https://github.com/subs-cantcode/ceres/releases/download/v0.2.0/Ceres_0.2.0_amd64.AppImage">🐧 Linux (.AppImage)</a>
  &nbsp;
  <a href="https://github.com/subs-cantcode/ceres/releases/download/v0.2.0/Ceres_0.2.0_x64.msi">🪟 Windows (.msi)</a>
  &nbsp;
  <a href="https://github.com/subs-cantcode/ceres/releases/download/v0.2.0/Ceres_0.2.0_aarch64.dmg">🍎 macOS (.dmg)</a>
</p>

---

## What it is

The name Ceres sounds unfamiliar but it sounds cool since its name of an asteroid and I thought it up for myself. It is a simple app that replaces a pile of browser tabs you've been working on, with a clean desktop window for the AI services you actually use. This reduces distraction from other tabs and helps you stay focused. The app consists of these AI providers:

- **Perplexity**
- **ChatGPT**
- **DeepSeek**
- **Antigravity**
- **Grok**
- **Claude**

Each service runs in its own pane, side by side. Sleep/suspend inactive panes to free memory, then wake them seamlessly.

Built for Linux (with Windows and macOS releases via GitHub Actions), using **Tauri v2 (Rust + vanilla HTML/CSS/JS)** — no heavy JavaScript frameworks, native web views, small binary.

## Features

- **Side-by-side web-view panes** — each AI provider runs in its own native web view window (not an iframe, so sites like Google, GitHub, and X aren't blocked by `X-Frame-Options` or CSP headers)
- **Draggable splitters** — resize panes by dragging the divider between them
- **Sleep mode** — close inactive pane webviews to free memory while keeping their URL and config; wake them on click
- **Image download** — right-click a generated image and choose "Save image as…" to save it to disk (works on any AI provider)
- **Copy image URL** — copy the direct image URL to the clipboard
- **Active pane tracking** — the currently focused pane is highlighted in the tab bar

## Download

Releases are built automatically on git tags (`v*`):

- **Windows** — `.msi` / `.exe` installer
- **macOS** — `.dmg` / `.app` bundle (Apple Silicon and Intel)
- **Linux** — `.deb` / `.rpm` / AppImage

Attachments are published directly to the GitHub Release for each tag.

## Development

```sh
# Install dependencies
npm install

# Run in dev mode
npm run tauri dev

# Build for the current platform
cargo build --release
```

## Stack

- **Frontend:** vanilla HTML/CSS/JS (no framework)
- **Backend:** Rust + Tauri v2
- **Web views:** system WebEngine (WebKitGTK on Linux, WebView2 on Windows, WebKit on macOS)
- **Binary size:** optimized with LTO, `opt-level = "s"`, `codegen-units = 1`, `panic = "abort"`, and stripped symbols — under 10 MB

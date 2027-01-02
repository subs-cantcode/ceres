import {
  invoke,
  listen,
} from "@tauri-apps/api/core";
import { WebviewWindow } from "@tauri-apps/api/webviewWindow";
import { saveDialog } from "@tauri-apps/api/dialog";

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------

let panes = []; // Array of { provider_id, provider_name, url, sleeping }
let activePaneId = null;
let panePositions = {}; // provider_id -> { width }

// ---------------------------------------------------------------------------
// DOM elements
// ---------------------------------------------------------------------------

const providerList = document.getElementById("provider-list");
const paneBar = document.getElementById("pane-bar");
const splitterContainer = document.getElementById("splitter-container");
const emptyState = document.getElementById("empty-state");
const contextMenuEl = document.getElementById("context-menu");
const toastEl = document.getElementById("toast");

// Provider definitions (mirrors providers.py from the original Python app)
const PROVIDERS = [
  { id: "perplexity", name: "Perplexity", url: "https://www.perplexity.ai" },
  { id: "chatgpt", name: "ChatGPT", url: "https://chatgpt.com" },
  { id: "deepseek", name: "DeepSeek", url: "https://chat.deepseek.com" },
  { id: "antigravity", name: "Antigravity", url: "https://antigravity.google.com" },
  { id: "grok", name: "Grok", url: "https://grok.com" },
  { id: "claude", name: "Claude", url: "https://claude.ai" },
];

// ---------------------------------------------------------------------------
// Initialization
// ---------------------------------------------------------------------------

async function init() {
  await loadPanes();
  renderSidebar();
  renderPaneBar();
  setupEventListeners();
  updateEmptyState();
}

async function loadPanes() {
  try {
    panes = await invoke("get_panes");
  } catch (err) {
    console.error("Failed to load panes:", err);
    panes = [];
  }
}

function renderSidebar() {
  providerList.innerHTML = "";

  for (const provider of PROVIDERS) {
    const alreadyOpen = panes.some((p) => p.provider_id === provider.id);
    const btn = document.createElement("button");
    btn.className = `provider-btn ${alreadyOpen ? "active" : ""}`;
    btn.textContent = provider.name;
    btn.title = provider.url;
    btn.addEventListener("click", () => {
      if (alreadyOpen) {
        wakePane(provider.id);
      } else {
        addPane(provider.id, provider.name, provider.url);
      }
    });
    providerList.appendChild(btn);

    if (alreadyOpen) {
      const paneState = panes.find((p) => p.provider_id === provider.id);

      // Sleep / wake button
      const toggleBtn = document.createElement("button");
      toggleBtn.className = paneState.sleeping ? "provider-wake" : "provider-sleep";
      toggleBtn.textContent = paneState.sleeping ? "💤 Wake" : "💤 Sleep";
      toggleBtn.title = paneState.sleeping ? `Wake ${provider.name}` : `Sleep ${provider.name}`;
      toggleBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        if (paneState.sleeping) {
          wakePane(provider.id);
        } else {
          sleepPane(provider.id);
        }
      });
      btn.appendChild(toggleBtn);

      // Close button
      const removeBtn = document.createElement("button");
      removeBtn.className = "provider-remove";
      removeBtn.textContent = "✕";
      removeBtn.title = `Close ${provider.name}`;
      removeBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        removePane(provider.id);
      });
      btn.appendChild(removeBtn);
    }
  }
}

function renderPaneBar() {
  paneBar.innerHTML = "";

  for (const pane of panes) {
    const tab = document.createElement("button");
    tab.className = `pane-tab ${pane.provider_id === activePaneId ? "active" : ""} ${
      pane.sleeping ? "sleeping" : ""
    }`;
    tab.textContent = pane.provider_name;
    tab.title = pane.url;
    tab.addEventListener("click", () => {
      if (pane.sleeping) {
        wakePane(pane.provider_id);
      } else {
        setActivePane(pane.provider_id);
      }
    });

    const closeBtn = document.createElement("span");
    closeBtn.className = "pane-tab-close";
    closeBtn.textContent = "✕";
    closeBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      removePane(pane.provider_id);
    });
    tab.appendChild(closeBtn);

    paneBar.appendChild(tab);
  }
}

function updateEmptyState() {
  if (panes.length === 0) {
    emptyState.style.display = "block";
  } else {
    emptyState.style.display = "none";
  }
}

// ---------------------------------------------------------------------------
// Pane actions
// ---------------------------------------------------------------------------

async function addPane(providerId, providerName, url) {
  try {
    await invoke("create_pane", {
      provider_id: providerId,
      provider_name: providerName,
      url,
    });
    await loadPanes();
    renderSidebar();
    renderPaneBar();
    updateEmptyState();
    setActivePane(providerId);
    showToast(`Added ${providerName}`);
  } catch (err) {
    console.error("Failed to add pane:", err);
    showToast(`Failed to add ${providerName}`);
  }
}

async function removePane(providerId) {
  try {
    await invoke("close_pane", { provider_id: providerId });
    await loadPanes();
    renderSidebar();
    renderPaneBar();
    updateEmptyState();
    if (activePaneId === providerId) {
      activePaneId = panes.length > 0 ? panes[0].provider_id : null;
    }
    showToast("Pane closed");
  } catch (err) {
    console.error("Failed to close pane:", err);
  }
}

async function sleepPane(providerId) {
  try {
    await invoke("sleep_pane", { provider_id: providerId });
    await loadPanes();
    renderSidebar();
    renderPaneBar();
    showToast("Pane sleeping (memory freed)");
  } catch (err) {
    console.error("Failed to sleep pane:", err);
  }
}

async function wakePane(providerId) {
  try {
    await invoke("wake_pane", { provider_id: providerId });
    await loadPanes();
    renderSidebar();
    renderPaneBar();
    setActivePane(providerId);
    showToast("Pane woken");
  } catch (err) {
    console.error("Failed to wake pane:", err);
  }
}

async function setActivePane(providerId) {
  activePaneId = providerId;
  renderPaneBar();

  try {
    const win = await WebviewWindow.getByLabel(`pane-${providerId}`);
    await win.show();
    await win.setFocus();
  } catch (err) {
    console.error("Failed to focus pane:", err);
  }
}

// ---------------------------------------------------------------------------
// Context menu for image saving
// ---------------------------------------------------------------------------

let contextMenu = { visible: false, x: 0, y: 0, imageUrl: null };

function showContextMenu(x, y, imageUrl) {
  contextMenu.visible = true;
  contextMenu.x = x;
  contextMenu.y = y;
  contextMenu.imageUrl = imageUrl;

  contextMenuEl.style.display = "block";
  contextMenuEl.style.left = `${x}px`;
  contextMenuEl.style.top = `${y}px`;

  const rect = contextMenuEl.getBoundingClientRect();
  if (rect.right > window.innerWidth) {
    contextMenuEl.style.left = `${window.innerWidth - rect.width}px`;
  }
  if (rect.bottom > window.innerHeight) {
    contextMenuEl.style.top = `${window.innerHeight - rect.height}px`;
  }
}

function hideContextMenu() {
  contextMenu.visible = false;
  contextMenu.imageUrl = null;
  contextMenuEl.style.display = "none";
}

async function saveImageAs() {
  if (!contextMenu.imageUrl) {
    hideContextMenu();
    return;
  }

  try {
    const selected = await saveDialog({
      defaultPath: "image.png",
      filters: [
        { name: "Images", extensions: ["png", "jpg", "jpeg", "webp", "gif"] },
        { name: "All files", extensions: ["*"] },
      ],
    });

    if (!selected) return; // User cancelled

    await invoke("download_image", { url: contextMenu.imageUrl, path: selected });
    showToast("Image saved");
  } catch (err) {
    console.error("Failed to save image:", err);
    showToast("Failed to save image");
  } finally {
    hideContextMenu();
  }
}

async function copyImageUrl() {
  if (!contextMenu.imageUrl) {
    hideContextMenu();
    return;
  }
  try {
    await navigator.clipboard.writeText(contextMenu.imageUrl);
    showToast("Image URL copied");
  } catch (err) {
    console.error("Failed to copy URL:", err);
  }
  hideContextMenu();
}

// ---------------------------------------------------------------------------
// Toast notifications
// ---------------------------------------------------------------------------

function showToast(message) {
  toastEl.textContent = message;
  toastEl.className = "toast show";
  setTimeout(() => {
    toastEl.className = "toast";
  }, 2500);
}

// ---------------------------------------------------------------------------
// Event listeners
// ---------------------------------------------------------------------------

function setupEventListeners() {
  // Add pane button
  const btnAdd = document.getElementById("btn-add-pane");
  if (btnAdd) {
    btnAdd.addEventListener("click", () => {
      const notOpen = PROVIDERS.filter((p) => !panes.some((x) => x.provider_id === p.id));
      if (notOpen.length === 0) {
        showToast("All providers already open");
        return;
      }
      const p = notOpen[0];
      addPane(p.id, p.name, p.url);
    });
  }

  // Refresh button
  const btnRefresh = document.getElementById("btn-refresh");
  if (btnRefresh) {
    btnRefresh.addEventListener("click", async () => {
      await loadPanes();
      renderSidebar();
      renderPaneBar();
      showToast("Refreshed");
    });
  }

  // Context menu items
  document.getElementById("cm-save-image").addEventListener("click", saveImageAs);
  document.getElementById("cm-copy-url").addEventListener("click", copyImageUrl);
  document.getElementById("cm-close").addEventListener("click", hideContextMenu);

  // Click outside closes context menu
  document.addEventListener("mousedown", (e) => {
    if (contextMenu.visible && !contextMenuEl.contains(e.target)) {
      hideContextMenu();
    }
  });

  // Escape closes context menu
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") hideContextMenu();
  });

  // Listen for webview window focus events
  listen("tauri://webviewwindow-focus", (event) => {
    const payload = event.payload;
    if (payload && payload.label) {
      const providerId = payload.label.replace("pane-", "");
      if (panes.some((p) => p.provider_id === providerId)) {
        setActivePane(providerId);
      }
    }
  });
}

// ---------------------------------------------------------------------------
// Bootstrap
// ---------------------------------------------------------------------------

init().catch((err) => {
  console.error("Failed to initialize:", err);
  showToast("Failed to initialize app");
});

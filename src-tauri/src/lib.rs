// Learn more about Tauri commands at https://tauri.app/develop/calling-rust/
use tauri::{Manager, State, WebviewWindowBuilder, WebviewUrl};
use serde::{Serialize, Deserialize};
use std::collections::HashMap;
use std::sync::Mutex;

// ---------------------------------------------------------------------------
// Application state
// ---------------------------------------------------------------------------

/// Configuration for a provider pane, stored so we can recreate it after sleep.
#[derive(Clone, Serialize, Deserialize)]
struct PaneConfig {
    provider_id: String,
    provider_name: String,
    url: String,
}

/// Runtime state tracking all known panes and whether they are sleeping.
struct AppState {
    /// provider_id -> pane configuration (name, url)
    configs: Mutex<HashMap<String, PaneConfig>>,
    /// provider_id -> whether the pane is currently sleeping
    sleeping: Mutex<HashMap<String, bool>>,
}

// ---------------------------------------------------------------------------
// Commands
// ---------------------------------------------------------------------------

/// Create a new provider pane webview window.
#[tauri::command]
fn create_pane(
    app: tauri::AppHandle,
    state: State<'_, AppState>,
    provider_id: String,
    provider_name: String,
    url: String,
) -> Result<(), String> {
    // Prevent duplicates
    {
        let configs = state.configs.lock().unwrap();
        if configs.contains_key(&provider_id) {
            return Err(format!("Pane '{provider_id}' already exists"));
        }
    }

    let label = format!("pane-{}", provider_id);

    // Clone for config storage
    let config_url = url.clone();
    let config_name = provider_name.clone();

    // Store configuration so we can recreate the pane after sleep.
    {
        let mut configs = state.configs.lock().unwrap();
        configs.insert(
            provider_id.clone(),
            PaneConfig {
                provider_id: provider_id.clone(),
                provider_name: config_name,
                url: config_url,
            },
        );
        let mut sleeping = state.sleeping.lock().unwrap();
        sleeping.insert(provider_id.clone(), false);
    }

    // Build the webview window.
    let external_url: url::Url = url.parse().map_err(|e: url::ParseError| e.to_string())?;
    let _webview = WebviewWindowBuilder::new(&app, &label, WebviewUrl::External(external_url))
        .title(provider_name)
        .inner_size(400.0, 300.0)
        .resizable(true)
        .decorations(false)
        .build()
        .map_err(|e| e.to_string())?;

    Ok(())
}

/// Close (destroy) a provider pane.
#[tauri::command]
fn close_pane(
    app: tauri::AppHandle,
    state: State<'_, AppState>,
    provider_id: String,
) -> Result<(), String> {
    let label = format!("pane-{}", provider_id);

    {
        let mut configs = state.configs.lock().unwrap();
        configs.remove(&provider_id);
        let mut sleeping = state.sleeping.lock().unwrap();
        sleeping.remove(&provider_id);
    }

    if let Some(webview) = app.get_webview_window(&label) {
        webview.close().map_err(|e| e.to_string())?;
    }

    Ok(())
}

/// Put a pane to sleep: close its webview window to free memory.
#[tauri::command]
fn sleep_pane(
    app: tauri::AppHandle,
    state: State<'_, AppState>,
    provider_id: String,
) -> Result<(), String> {
    let label = format!("pane-{}", provider_id);

    {
        let mut sleeping = state.sleeping.lock().unwrap();
        sleeping.insert(provider_id.clone(), true);
    }

    if let Some(webview) = app.get_webview_window(&label) {
        webview.close().map_err(|e| e.to_string())?;
    }

    Ok(())
}

/// Wake a sleeping pane: recreate its webview window from stored config.
#[tauri::command]
fn wake_pane(
    app: tauri::AppHandle,
    state: State<'_, AppState>,
    provider_id: String,
) -> Result<(), String> {
    let config = {
        let configs = state.configs.lock().unwrap();
        configs.get(&provider_id).cloned().ok_or_else(|| format!("No config for pane '{provider_id}'"))?
    };

    {
        let mut sleeping = state.sleeping.lock().unwrap();
        sleeping.insert(provider_id.clone(), false);
    }

    let label = format!("pane-{}", provider_id);
    let external_url: url::Url = config.url.parse().map_err(|e: url::ParseError| e.to_string())?;
    let _webview = WebviewWindowBuilder::new(&app, &label, WebviewUrl::External(external_url))
        .title(config.provider_name)
        .inner_size(400.0, 300.0)
        .resizable(true)
        .decorations(false)
        .build()
        .map_err(|e| e.to_string())?;

    Ok(())
}

/// Return the list of all known panes with their sleeping state.
#[tauri::command]
fn get_panes(state: State<'_, AppState>) -> Result<Vec<PaneInfo>, String> {
    let configs = state.configs.lock().unwrap();
    let sleeping = state.sleeping.lock().unwrap();

    let mut result: Vec<PaneInfo> = configs
        .iter()
        .map(|(id, config)| PaneInfo {
            provider_id: id.clone(),
            provider_name: config.provider_name.clone(),
            url: config.url.clone(),
            sleeping: *sleeping.get(id).unwrap_or(&false),
        })
        .collect();

    result.sort_by(|a, b| a.provider_id.cmp(&b.provider_id));
    Ok(result)
}

/// Download an image from a URL to a user-chosen path.
#[tauri::command]
fn download_image(url: String, path: String) -> Result<(), String> {
    let response = ureq::get(&url)
        .call()
        .map_err(|e| format!("Failed to fetch image: {e}"))?;

    let mut file = std::fs::File::create(&path).map_err(|e| format!("Failed to create file: {e}"))?;

    std::io::copy(&mut response.into_reader(), &mut file)
        .map_err(|e| format!("Failed to write image: {e}"))?;

    Ok(())
}

// ---------------------------------------------------------------------------
// Response types
// ---------------------------------------------------------------------------

#[derive(Clone, Serialize, Deserialize)]
struct PaneInfo {
    provider_id: String,
    provider_name: String,
    url: String,
    sleeping: bool,
}

// ---------------------------------------------------------------------------
// Application builder
// ---------------------------------------------------------------------------

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .manage(AppState {
            configs: Mutex::new(HashMap::new()),
            sleeping: Mutex::new(HashMap::new()),
        })
        .invoke_handler(tauri::generate_handler![
            create_pane,
            close_pane,
            sleep_pane,
            wake_pane,
            get_panes,
            download_image,
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

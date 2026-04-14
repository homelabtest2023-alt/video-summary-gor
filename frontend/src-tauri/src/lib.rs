use std::env;
use std::net::TcpStream;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;

use tauri::Manager;

#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;

const BACKEND_PORT: u16 = 8100;

#[derive(Default)]
struct BackendState(Mutex<Option<Child>>);

fn backend_is_reachable() -> bool {
    TcpStream::connect(("127.0.0.1", BACKEND_PORT)).is_ok()
}

fn candidate_app_roots() -> Vec<PathBuf> {
    let mut candidates = Vec::new();

    if let Ok(configured) = env::var("VIDEO_SUMMARY_GOR_APP_ROOT") {
        candidates.push(PathBuf::from(configured));
    }

    if let Ok(exe_path) = env::current_exe() {
        if let Some(dir) = exe_path.parent() {
            candidates.push(dir.to_path_buf());
            for ancestor in dir.ancestors().take(6) {
                candidates.push(ancestor.to_path_buf());
            }
        }
    }

    if let Ok(current_dir) = env::current_dir() {
        candidates.push(current_dir.clone());
        for ancestor in current_dir.ancestors().take(6) {
            candidates.push(ancestor.to_path_buf());
        }
    }

    candidates
}

fn locate_backend() -> Option<(PathBuf, PathBuf)> {
    for candidate in candidate_app_roots() {
        let backend_path = candidate.join("runtime").join("backend").join("backend_server.exe");
        if backend_path.exists() {
            return Some((candidate, backend_path));
        }
    }
    None
}

fn spawn_backend(app: &tauri::AppHandle) -> Result<(), String> {
    if backend_is_reachable() {
        return Ok(());
    }

    let (app_root, backend_path) =
        locate_backend().ok_or_else(|| "Could not find runtime/backend/backend_server.exe".to_string())?;

    let mut command = Command::new(&backend_path);
    command
        .env("VIDEO_SUMMARY_GOR_APP_ROOT", &app_root)
        .env("VIDEO_SUMMARY_GOR_PORT", BACKEND_PORT.to_string())
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());

    #[cfg(target_os = "windows")]
    {
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        command.creation_flags(CREATE_NO_WINDOW);
    }

    let child = command
        .spawn()
        .map_err(|err| format!("Failed to launch backend from {}: {err}", backend_path.display()))?;

    let state = app.state::<BackendState>();
    *state.0.lock().expect("backend state lock poisoned") = Some(child);
    Ok(())
}

fn stop_backend(app: &tauri::AppHandle) {
    let state = app.state::<BackendState>();
    let mut guard = state.0.lock().expect("backend state lock poisoned");
    if let Some(mut child) = guard.take() {
        let _ = child.kill();
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .manage(BackendState::default())
        .setup(|app| {
            spawn_backend(app.handle()).map_err(Into::into)
        })
        .build(tauri::generate_context!())
        .expect("error while building Video Summary Gor desktop shell");

    app.run(|app_handle, event| {
        if matches!(event, tauri::RunEvent::ExitRequested { .. }) {
            stop_backend(app_handle);
        }
    });
}

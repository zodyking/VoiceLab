use std::sync::Mutex;
use tauri::Manager;
use tauri_plugin_shell::process::CommandChild;
use tauri_plugin_shell::ShellExt;

static BACKEND_PROCESS: Mutex<Option<CommandChild>> = Mutex::new(None);

#[tauri::command]
fn greet(name: &str) -> String {
    format!("Hello, {}! Welcome to VoiceLab.", name)
}

#[tauri::command]
fn get_backend_status() -> bool {
    let guard = BACKEND_PROCESS.lock().unwrap();
    guard.is_some()
}

fn stop_backend() {
    let mut guard = BACKEND_PROCESS.lock().unwrap();
    if let Some(child) = guard.take() {
        println!("Stopping backend process...");
        let _ = child.kill();
        println!("Backend stopped.");
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .invoke_handler(tauri::generate_handler![greet, get_backend_status])
        .setup(|app| {
            // Get the data directory for the backend
            let app_data_dir = app.path().app_data_dir().unwrap_or_else(|_| {
                std::env::current_exe()
                    .unwrap()
                    .parent()
                    .unwrap()
                    .to_path_buf()
            });
            
            // Create data directory if it doesn't exist
            let _ = std::fs::create_dir_all(&app_data_dir);
            
            // Start the sidecar backend
            let sidecar_command = app
                .shell()
                .sidecar("voicelab-backend")
                .expect("Failed to create sidecar command")
                .env("TTS_DATA_DIR", app_data_dir.to_string_lossy().to_string());
            
            match sidecar_command.spawn() {
                Ok((_rx, child)) => {
                    println!("Backend sidecar started successfully");
                    let mut guard = BACKEND_PROCESS.lock().unwrap();
                    *guard = Some(child);
                }
                Err(e) => {
                    eprintln!("Failed to start backend sidecar: {}", e);
                }
            }
            
            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                if window.label() == "main" {
                    stop_backend();
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
    
    // Cleanup on exit
    stop_backend();
}

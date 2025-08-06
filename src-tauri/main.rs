// Prevents additional console window on Windows in release, DO NOT REMOVE!!
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::{Manager, SystemTray, SystemTrayEvent, SystemTrayMenu, CustomMenuItem};
use std::process::{Command, Stdio};
use std::thread;
use std::time::Duration;
use serde_json::Value;

// Estructura para manejar el estado de la aplicación
#[derive(Default)]
struct AppState {
    backend_process: std::sync::Mutex<Option<std::process::Child>>,
}

// Comando para iniciar el backend Python
#[tauri::command]
fn start_backend(app_handle: tauri::AppHandle) -> Result<String, String> {
    let resource_path = app_handle
        .path_resolver()
        .resolve_resource("backend/main.py")
        .ok_or("Failed to resolve backend path")?;
    
    let python_cmd = if cfg!(windows) { "python" } else { "python3" };
    
    let child = Command::new(python_cmd)
        .arg(resource_path)
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|e| format!("Failed to start backend: {}", e))?;
    
    let state: tauri::State<AppState> = app_handle.state();
    *state.backend_process.lock().unwrap() = Some(child);
    
    Ok("Backend iniciado correctamente".to_string())
}

// Comando para verificar si el backend está funcionando
#[tauri::command]
async fn check_backend() -> Result<String, String> {
    let client = reqwest::Client::new();
    match client.get("http://localhost:8000/health").send().await {
        Ok(response) => {
            if response.status().is_success() {
                Ok("Backend disponible".to_string())
            } else {
                Err("Backend no responde correctamente".to_string())
            }
        }
        Err(_) => Err("Backend no disponible".to_string()),
    }
}

// Comando para detener el backend
#[tauri::command]
fn stop_backend(app_handle: tauri::AppHandle) -> Result<String, String> {
    let state: tauri::State<AppState> = app_handle.state();
    let mut process = state.backend_process.lock().unwrap();
    
    if let Some(mut child) = process.take() {
        child.kill().map_err(|e| format!("Error deteniendo backend: {}", e))?;
        Ok("Backend detenido".to_string())
    } else {
        Ok("Backend no estaba ejecutándose".to_string())
    }
}

// Comando para hacer peticiones al backend
#[tauri::command]
async fn api_request(endpoint: String, method: String, body: Option<Value>) -> Result<Value, String> {
    let client = reqwest::Client::new();
    let url = format!("http://localhost:8000{}", endpoint);
    
    let request = match method.as_str() {
        "GET" => client.get(&url),
        "POST" => {
            let mut req = client.post(&url);
            if let Some(json_body) = body {
                req = req.json(&json_body);
            }
            req
        }
        "PUT" => {
            let mut req = client.put(&url);
            if let Some(json_body) = body {
                req = req.json(&json_body);
            }
            req
        }
        "DELETE" => client.delete(&url),
        _ => return Err("Método HTTP no soportado".to_string()),
    };
    
    let response = request
        .send()
        .await
        .map_err(|e| format!("Error en petición: {}", e))?;
    
    let json: Value = response
        .json()
        .await
        .map_err(|e| format!("Error parseando JSON: {}", e))?;
    
    Ok(json)
}

fn main() {
    // Configurar el menú del system tray
    let tray_menu = SystemTrayMenu::new()
        .add_item(CustomMenuItem::new("show".to_string(), "Mostrar"))
        .add_item(CustomMenuItem::new("hide".to_string(), "Ocultar"))
        .add_native_item(tauri::SystemTrayMenuItem::Separator)
        .add_item(CustomMenuItem::new("quit".to_string(), "Salir"));
    
    let system_tray = SystemTray::new().with_menu(tray_menu);

    tauri::Builder::default()
        .manage(AppState::default())
        .system_tray(system_tray)
        .on_system_tray_event(|app, event| match event {
            SystemTrayEvent::LeftClick { .. } => {
                let window = app.get_window("main").unwrap();
                window.show().unwrap();
                window.set_focus().unwrap();
            }
            SystemTrayEvent::MenuItemClick { id, .. } => match id.as_str() {
                "show" => {
                    let window = app.get_window("main").unwrap();
                    window.show().unwrap();
                    window.set_focus().unwrap();
                }
                "hide" => {
                    let window = app.get_window("main").unwrap();
                    window.hide().unwrap();
                }
                "quit" => {
                    app.exit(0);
                }
                _ => {}
            },
            _ => {}
        })
        .on_window_event(|event| match event.event() {
            tauri::WindowEvent::CloseRequested { api, .. } => {
                // Ocultar en lugar de cerrar
                event.window().hide().unwrap();
                api.prevent_close();
            }
            _ => {}
        })
        .setup(|app| {
            // Iniciar el backend automáticamente
            let app_handle = app.handle();
            thread::spawn(move || {
                thread::sleep(Duration::from_millis(500));
                if let Err(e) = start_backend(app_handle) {
                    eprintln!("Error iniciando backend: {}", e);
                }
            });
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            start_backend,
            check_backend,
            stop_backend,
            api_request
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
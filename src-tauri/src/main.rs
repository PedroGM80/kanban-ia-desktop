// Prevents additional console window on Windows in release, DO NOT REMOVE!!
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::process::{Command, Stdio};
use std::thread;
use std::time::Duration;

#[tauri::command]
fn start_backend() -> Result<String, String> {
    thread::spawn(|| {
        let mut cmd = if cfg!(target_os = "windows") {
            Command::new("python")
        } else {
            Command::new("python3")
        };
        
        cmd.arg("backend/main.py")
           .stdout(Stdio::null())
           .stderr(Stdio::null())
           .spawn()
           .expect("Failed to start backend");
    });
    
    Ok("Backend started".to_string())
}

fn main() {
    tauri::Builder::default()
        .setup(|_app| {
            start_backend().ok();
            thread::sleep(Duration::from_secs(2));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![start_backend])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
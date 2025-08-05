@echo off
echo ========================================
echo   CONSTRUYENDO INSTALADORES
echo ========================================

echo [1/3] Instalando Tauri CLI...
cargo install tauri-cli

echo [2/3] Construyendo aplicacion...
cd src-tauri
cargo tauri build

echo [3/3] Instaladores creados en:
echo   - Windows: src-tauri\target\release\bundle\msi\
echo   - Linux: src-tauri\target\release\bundle\deb\

echo ========================================
echo   LISTO PARA DISTRIBUIR
echo ========================================
pause
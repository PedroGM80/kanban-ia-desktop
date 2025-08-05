@echo off
echo ========================================
echo   INSTALANDO ELECTRON
echo ========================================

echo [1/2] Verificando Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js no encontrado
    echo Descarga desde: https://nodejs.org/
    pause
    exit /b 1
)
echo OK: Node.js encontrado

echo [2/2] Instalando dependencias...
npm install

echo ========================================
echo   INSTALACION COMPLETADA
echo ========================================
echo.
echo Para probar: npm start
echo Para construir: build-electron.bat
echo.
pause
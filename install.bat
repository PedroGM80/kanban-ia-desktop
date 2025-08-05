@echo off
echo ========================================
echo   KANBAN IA DESKTOP - INSTALADOR
echo ========================================
echo.

echo [1/4] Verificando Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no encontrado. Instala Python 3.8+ desde python.org
    pause
    exit /b 1
)
echo OK: Python encontrado

echo.
echo [2/4] Instalando dependencias...
cd backend
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Fallo instalando dependencias
    pause
    exit /b 1
)
echo OK: Dependencias instaladas

echo.
echo [3/4] Configurando base de datos...
python -c "from main import init_database; init_database(); print('Base de datos inicializada')"
if errorlevel 1 (
    echo ERROR: Fallo configurando base de datos
    pause
    exit /b 1
)
echo OK: Base de datos configurada

echo.
echo [4/4] Probando sistema...
python test_retro.py >nul 2>&1
if errorlevel 1 (
    echo ADVERTENCIA: Pruebas fallaron, pero el sistema deberia funcionar
) else (
    echo OK: Sistema probado exitosamente
)

echo.
echo ========================================
echo   INSTALACION COMPLETADA
echo ========================================
echo.
echo Para iniciar la aplicacion:
echo   1. Ejecuta: start.bat
echo   2. Abre tu navegador en: http://localhost:8000
echo.
pause
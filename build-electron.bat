@echo off
echo ========================================
echo   CONSTRUYENDO INSTALADORES ELECTRON
echo ========================================

echo [1/3] Instalando dependencias...
npm install

echo [2/3] Construyendo instaladores...
npm run build:all

echo [3/3] Instaladores creados en:
echo   - Windows: dist\*.exe
echo   - Linux: dist\*.deb

echo ========================================
echo   LISTO PARA DISTRIBUIR
echo ========================================
pause
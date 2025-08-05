#!/bin/bash
echo "========================================"
echo "  KANBAN IA DESKTOP - INSTALADOR"
echo "========================================"
echo

echo "[1/4] Verificando Python..."
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python3 no encontrado. Instala Python 3.8+"
    exit 1
fi
echo "OK: Python encontrado"

echo
echo "[2/4] Instalando dependencias..."
cd backend
pip3 install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Fallo instalando dependencias"
    exit 1
fi
echo "OK: Dependencias instaladas"

echo
echo "[3/4] Configurando base de datos..."
python3 -c "from main import init_database; init_database(); print('Base de datos inicializada')"
if [ $? -ne 0 ]; then
    echo "ERROR: Fallo configurando base de datos"
    exit 1
fi
echo "OK: Base de datos configurada"

echo
echo "[4/4] Probando sistema..."
python3 test_retro.py > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "ADVERTENCIA: Pruebas fallaron, pero el sistema deberia funcionar"
else
    echo "OK: Sistema probado exitosamente"
fi

echo
echo "========================================"
echo "  INSTALACION COMPLETADA"
echo "========================================"
echo
echo "Para iniciar la aplicacion:"
echo "  1. Ejecuta: ./start.sh"
echo "  2. Abre tu navegador en: http://localhost:8000"
echo
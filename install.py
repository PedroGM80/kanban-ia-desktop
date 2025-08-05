#!/usr/bin/env python3
"""
Instalador único para Kanban IA Desktop
Maneja toda la configuración automáticamente
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(cmd, show_output=False):
    """Ejecutar comando"""
    try:
        if show_output:
            result = subprocess.run(cmd, shell=True, check=True)
        else:
            result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        return True
    except subprocess.CalledProcessError:
        return False

def print_step(step, message):
    """Imprimir paso con formato"""
    print(f"[{step}/6] {message}")

def main():
    print("🚀 Kanban IA Desktop - Instalador")
    print("=" * 40)
    
    # Paso 1: Limpiar instalaciones previas
    print_step(1, "Limpiando instalaciones previas...")
    if os.path.exists("venv"):
        shutil.rmtree("venv")
    
    # Paso 2: Crear entorno virtual
    print_step(2, "Creando entorno virtual...")
    if not run_command(f"{sys.executable} -m venv venv"):
        print("❌ Error creando entorno virtual")
        return False
    
    # Paso 3: Instalar dependencias básicas
    print_step(3, "Instalando dependencias básicas...")
    pip_exe = "venv\\Scripts\\pip.exe" if os.name == 'nt' else "venv/bin/pip"
    
    deps = [
        "fastapi==0.104.1",
        "uvicorn[standard]==0.24.0", 
        "requests==2.31.0",
        "python-dotenv==1.0.0",
        "pydantic==2.5.0"
    ]
    
    for dep in deps:
        print(f"  Instalando {dep.split('==')[0]}...")
        run_command(f"{pip_exe} install {dep}")
    
    # Paso 4: Instalar ChromaDB (opcional)
    print_step(4, "Instalando ChromaDB...")
    success = run_command(f"{pip_exe} install 'numpy<2.0' chromadb==0.4.15")
    if not success:
        print("  ⚠️ ChromaDB falló, continuando sin IA avanzada")
    
    # Paso 5: Crear directorios
    print_step(5, "Creando estructura de directorios...")
    os.makedirs("models", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    os.makedirs("backend/data", exist_ok=True)
    
    # Paso 6: Crear configuración
    print_step(6, "Creando archivos de configuración...")
    
    # Archivo .env
    env_content = """HOST=127.0.0.1
PORT=8000
LLAMA_MODEL_PATH=../models/TinyMistral.gguf
CHROMA_DB_PATH=../data/chroma_db"""
    
    with open("backend/.env", "w") as f:
        f.write(env_content)
    
    # Script de inicio
    if os.name == 'nt':  # Windows
        start_content = """@echo off
echo 🚀 Iniciando Kanban IA Desktop...
call venv\\Scripts\\activate.bat
cd backend
python main.py"""
        with open("start.bat", "w") as f:
            f.write(start_content)
    else:  # Linux/Mac
        start_content = """#!/bin/bash
echo "🚀 Iniciando Kanban IA Desktop..."
source venv/bin/activate
cd backend
python main.py"""
        with open("start.sh", "w") as f:
            f.write(start_content)
        os.chmod("start.sh", 0o755)
    
    print("\n✅ Instalación completada!")
    print("\n🎯 Para iniciar la aplicación:")
    if os.name == 'nt':
        print("   start.bat")
    else:
        print("   ./start.sh")
    print("\n📱 Luego abre: frontend/index.html")
    
    return True

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n❌ Instalación cancelada")
    except Exception as e:
        print(f"\n❌ Error: {e}")
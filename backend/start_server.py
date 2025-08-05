#!/usr/bin/env python3
"""
Script para iniciar el servidor backend con configuración mejorada
"""

import os
import sys
import subprocess
from pathlib import Path

def check_dependencies():
    """Verificar que las dependencias estén instaladas"""
    print("[SETUP] Verificando dependencias...")
    
    required_packages = [
        'fastapi',
        'uvicorn',
        'chromadb',
        'requests',
        'pydantic'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"[OK] {package} instalado")
        except ImportError:
            missing_packages.append(package)
            print(f"[MISSING] {package} no encontrado")
    
    if missing_packages:
        print(f"[ERROR] Faltan dependencias: {', '.join(missing_packages)}")
        print("[INFO] Ejecuta: pip install -r requirements.txt")
        return False
    
    return True

def setup_directories():
    """Crear directorios necesarios"""
    print("[SETUP] Creando directorios...")
    
    base_dir = Path(__file__).parent
    directories = [
        base_dir / "data",
        base_dir / "data" / "chroma_db",
        base_dir.parent / "models"
    ]
    
    for directory in directories:
        directory.mkdir(exist_ok=True)
        print(f"[OK] Directorio: {directory}")

def start_server():
    """Iniciar el servidor FastAPI"""
    print("[SERVER] Iniciando servidor backend...")
    
    try:
        # Cambiar al directorio del backend
        os.chdir(Path(__file__).parent)
        
        # Iniciar servidor con uvicorn
        cmd = [
            sys.executable, "-m", "uvicorn",
            "main:app",
            "--host", "127.0.0.1",
            "--port", "8000",
            "--reload",
            "--log-level", "info"
        ]
        
        print(f"[SERVER] Ejecutando: {' '.join(cmd)}")
        subprocess.run(cmd)
        
    except KeyboardInterrupt:
        print("\n[SERVER] Servidor detenido por el usuario")
    except Exception as e:
        print(f"[ERROR] Error iniciando servidor: {e}")

def main():
    """Función principal"""
    print("=" * 50)
    print("  KANBAN IA DESKTOP - BACKEND SERVER")
    print("=" * 50)
    
    # Verificar dependencias
    if not check_dependencies():
        return 1
    
    # Configurar directorios
    setup_directories()
    
    # Iniciar servidor
    start_server()
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
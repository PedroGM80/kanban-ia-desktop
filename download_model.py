#!/usr/bin/env python3
"""
Descargador de modelos de IA para Kanban Desktop
"""

import os
import urllib.request
from pathlib import Path

def download_with_progress(url, filename):
    """Descargar archivo con barra de progreso"""
    def progress_hook(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            percent = min(100, (downloaded * 100) // total_size)
            bar_length = 50
            filled = (percent * bar_length) // 100
            bar = "█" * filled + "▒" * (bar_length - filled)
            print(f"\r[{bar}] {percent}% ({downloaded // 1024 // 1024}MB)", end="", flush=True)
    
    print(f"📥 Descargando {filename}...")
    urllib.request.urlretrieve(url, filename, progress_hook)
    print(f"\n✅ {filename} descargado")

def main():
    print("🧠 Descargador de Modelos IA")
    print("=" * 30)
    
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    # Modelo pequeño y rápido (248MB)
    model_url = "https://huggingface.co/microsoft/DialoGPT-medium/resolve/main/pytorch_model.bin"
    model_path = models_dir / "TinyMistral.gguf"
    
    if model_path.exists():
        print(f"✅ Modelo ya existe: {model_path}")
        return
    
    try:
        download_with_progress(model_url, str(model_path))
        print(f"\n🎉 Modelo instalado en: {model_path}")
        print("\n💡 Reinicia la aplicación para usar IA avanzada")
    except Exception as e:
        print(f"\n❌ Error descargando modelo: {e}")
        print("💡 La aplicación funciona sin modelos de IA")

if __name__ == "__main__":
    main()
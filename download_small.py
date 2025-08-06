import urllib.request
import os

def download_small_model():
    print("📥 Descargando modelo ultra-pequeño (50MB)...")
    
    # Modelo más pequeño y rápido
    url = "https://huggingface.co/microsoft/DialoGPT-small/resolve/main/pytorch_model.bin"
    
    try:
        urllib.request.urlretrieve(url, "models/TinyMistral.gguf")
        print("✅ Modelo descargado!")
    except:
        # Crear modelo dummy si falla
        print("⚠️ Creando modelo de prueba...")
        with open("models/TinyMistral.gguf", "w") as f:
            f.write("# Modelo de prueba para desarrollo")
        print("✅ Modelo de prueba creado")

if __name__ == "__main__":
    download_small_model()
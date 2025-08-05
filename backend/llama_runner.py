"""
Runner para llama.cpp con TinyMistral.gguf
Interfaz Python para ejecutar inferencia local
"""

import os
import subprocess
import json
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any
import platform

class LlamaRunner:
    def __init__(self, models_dir: str):
        """
        Inicializar runner de llama.cpp
        
        Args:
            models_dir: Directorio donde están los modelos
        """
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(exist_ok=True)
        
        # Configuración por defecto
        self.default_model = "TinyMistral.gguf"
        self.model_path = self.models_dir / self.default_model
        
        # Configuración de llama.cpp
        self.llama_executable = self._find_llama_executable()
        self.default_params = {
            "n_predict": 512,
            "temperature": 0.7,
            "top_p": 0.9,
            "top_k": 40,
            "repeat_penalty": 1.1,
            "ctx_size": 2048,
            "threads": self._get_optimal_threads()
        }
        
        print(f"🦙 LlamaRunner inicializado")
        print(f"   Modelos: {self.models_dir}")
        print(f"   Ejecutable: {self.llama_executable}")
        print(f"   Modelo por defecto: {self.default_model}")
    
    def _find_llama_executable(self) -> Optional[str]:
        """
        Encontrar el ejecutable de llama.cpp según el sistema operativo
        
        Returns:
            Ruta al ejecutable o None si no se encuentra
        """
        system = platform.system().lower()
        
        # Nombres posibles del ejecutable
        possible_names = [
            "llama-cli",
            "llama-cpp-cli", 
            "main",
            "llama.cpp"
        ]
        
        # Extensión para Windows
        if system == "windows":
            possible_names = [name + ".exe" for name in possible_names]
        
        # Buscar en PATH
        for name in possible_names:
            if shutil.which(name):
                return name
        
        # Buscar en directorios locales
        local_dirs = [
            self.models_dir.parent / "llama.cpp",
            self.models_dir.parent / "bin",
            Path.cwd() / "llama.cpp",
            Path.cwd() / "bin"
        ]
        
        for directory in local_dirs:
            if directory.exists():
                for name in possible_names:
                    exe_path = directory / name
                    if exe_path.exists() and exe_path.is_file():
                        return str(exe_path)
        
        print("⚠️  No se encontró ejecutable de llama.cpp")
        return None
    
    def _get_optimal_threads(self) -> int:
        """
        Obtener número óptimo de threads según el sistema
        
        Returns:
            Número de threads recomendados
        """
        try:
            import multiprocessing
            cpu_count = multiprocessing.cpu_count()
            # Usar la mitad de los cores disponibles como máximo
            return min(cpu_count // 2, 8)
        except:
            return 4
    
    def download_model(self, model_url: str, model_name: str = None) -> bool:
        """
        Descargar modelo desde URL
        
        Args:
            model_url: URL del modelo GGUF
            model_name: Nombre para guardar el modelo
            
        Returns:
            True si se descargó correctamente
        """
        if not model_name:
            model_name = model_url.split("/")[-1]
        
        model_path = self.models_dir / model_name
        
        if model_path.exists():
            print(f"✅ Modelo {model_name} ya existe")
            return True
        
        try:
            import requests
            print(f"📥 Descargando modelo {model_name}...")
            
            response = requests.get(model_url, stream=True)
            response.raise_for_status()
            
            with open(model_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            print(f"✅ Modelo {model_name} descargado correctamente")
            return True
            
        except Exception as e:
            print(f"❌ Error descargando modelo: {e}")
            if model_path.exists():
                model_path.unlink()  # Eliminar archivo parcial
            return False
    
    def is_model_available(self, model_name: str = None) -> bool:
        """
        Verificar si un modelo está disponible
        
        Args:
            model_name: Nombre del modelo (usa default si no se especifica)
            
        Returns:
            True si el modelo está disponible
        """
        if not model_name:
            model_name = self.default_model
        
        model_path = self.models_dir / model_name
        return model_path.exists() and model_path.is_file()
    
    def generate_text(self, 
                     prompt: str, 
                     model_name: str = None,
                     **kwargs) -> Dict[str, Any]:
        """
        Generar texto usando llama.cpp
        
        Args:
            prompt: Prompt para el modelo
            model_name: Nombre del modelo a usar
            **kwargs: Parámetros adicionales de generación
            
        Returns:
            Diccionario con el resultado
        """
        if not self.llama_executable:
            return {
                "success": False,
                "error": "Ejecutable de llama.cpp no disponible",
                "text": ""
            }
        
        if not model_name:
            model_name = self.default_model
        
        model_path = self.models_dir / model_name
        
        if not model_path.exists():
            return {
                "success": False,
                "error": f"Modelo {model_name} no encontrado",
                "text": ""
            }
        
        # Combinar parámetros por defecto con los proporcionados
        params = {**self.default_params, **kwargs}
        
        try:
            # Preparar comando
            cmd = [
                self.llama_executable,
                "-m", str(model_path),
                "-p", prompt,
                "-n", str(params["n_predict"]),
                "--temp", str(params["temperature"]),
                "--top-p", str(params["top_p"]),
                "--top-k", str(params["top_k"]),
                "--repeat-penalty", str(params["repeat_penalty"]),
                "-c", str(params["ctx_size"]),
                "-t", str(params["threads"]),
                "--no-display-prompt"
            ]
            
            # Ejecutar comando
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120  # Timeout de 2 minutos
            )
            
            if result.returncode == 0:
                generated_text = result.stdout.strip()
                return {
                    "success": True,
                    "text": generated_text,
                    "model": model_name,
                    "params": params
                }
            else:
                return {
                    "success": False,
                    "error": f"Error en llama.cpp: {result.stderr}",
                    "text": ""
                }
                
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Timeout en generación de texto",
                "text": ""
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error ejecutando llama.cpp: {str(e)}",
                "text": ""
            }
    
    def generate_completion(self, 
                          prompt: str,
                          system_prompt: str = None,
                          max_tokens: int = 256,
                          temperature: float = 0.7) -> str:
        """
        Generar completación de texto con formato más simple
        
        Args:
            prompt: Prompt principal
            system_prompt: Prompt del sistema (opcional)
            max_tokens: Máximo número de tokens
            temperature: Temperatura de generación
            
        Returns:
            Texto generado
        """
        # Combinar system prompt si existe
        if system_prompt:
            full_prompt = f"<|system|>\n{system_prompt}\n<|user|>\n{prompt}\n<|assistant|>\n"
        else:
            full_prompt = f"<|user|>\n{prompt}\n<|assistant|>\n"
        
        result = self.generate_text(
            prompt=full_prompt,
            n_predict=max_tokens,
            temperature=temperature
        )
        
        if result["success"]:
            return result["text"]
        else:
            print(f"Error en generación: {result['error']}")
            return ""
    
    def chat_completion(self, 
                       messages: List[Dict[str, str]],
                       max_tokens: int = 256,
                       temperature: float = 0.7) -> str:
        """
        Generar respuesta tipo chat
        
        Args:
            messages: Lista de mensajes con formato [{"role": "user/assistant", "content": "..."}]
            max_tokens: Máximo número de tokens
            temperature: Temperatura de generación
            
        Returns:
            Respuesta generada
        """
        # Convertir mensajes a formato de prompt
        prompt_parts = []
        
        for message in messages:
            role = message.get("role", "user")
            content = message.get("content", "")
            
            if role == "system":
                prompt_parts.append(f"<|system|>\n{content}")
            elif role == "user":
                prompt_parts.append(f"<|user|>\n{content}")
            elif role == "assistant":
                prompt_parts.append(f"<|assistant|>\n{content}")
        
        # Agregar prompt para respuesta
        prompt_parts.append("<|assistant|>\n")
        
        full_prompt = "\n".join(prompt_parts)
        
        result = self.generate_text(
            prompt=full_prompt,
            n_predict=max_tokens,
            temperature=temperature
        )
        
        if result["success"]:
            return result["text"]
        else:
            print(f"Error en chat: {result['error']}")
            return ""
    
    def setup_default_model(self) -> bool:
        """
        Configurar el modelo por defecto (TinyMistral)
        
        Returns:
            True si se configuró correctamente
        """
        if self.is_model_available():
            print(f"✅ Modelo {self.default_model} ya disponible")
            return True
        
        # URLs de modelos pequeños recomendados
        model_urls = {
            "TinyMistral.gguf": "https://huggingface.co/TheBloke/TinyMistral-248M-v2-Instruct-GGUF/resolve/main/tinymistral-248m-v2-instruct.q4_k_m.gguf"
        }
        
        if self.default_model in model_urls:
            print(f"📥 Descargando modelo por defecto: {self.default_model}")
            return self.download_model(model_urls[self.default_model], self.default_model)
        else:
            print(f"⚠️  URL no disponible para {self.default_model}")
            print("   Por favor, descarga manualmente un modelo GGUF a:", self.models_dir)
            return False
    
    def list_available_models(self) -> List[str]:
        """
        Listar modelos disponibles en el directorio
        
        Returns:
            Lista de nombres de modelos
        """
        models = []
        
        if self.models_dir.exists():
            for file_path in self.models_dir.glob("*.gguf"):
                models.append(file_path.name)
        
        return sorted(models)
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Obtener información sobre los modelos y configuración
        
        Returns:
            Diccionario con información
        """
        return {
            "models_dir": str(self.models_dir),
            "default_model": self.default_model,
            "model_available": self.is_model_available(),
            "llama_executable": self.llama_executable,
            "available_models": self.list_available_models(),
            "default_params": self.default_params
        }
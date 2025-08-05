"""
Servicio RAG simplificado sin sentence-transformers
Usa embeddings básicos para funcionalidad mínima
"""

import os
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
import json
import hashlib

class RAGService:
    def __init__(self, db_path: str):
        """Inicializar servicio RAG simplificado"""
        self.db_path = db_path
        
        # Configurar ChromaDB
        self.client = chromadb.PersistentClient(
            path=db_path,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Obtener o crear colección
        try:
            self.collection = self.client.get_collection("kanban_tasks")
        except:
            self.collection = self.client.create_collection(
                name="kanban_tasks",
                metadata={"description": "Tareas del Kanban - versión simple"}
            )
    
    def _create_simple_embedding(self, text: str) -> List[float]:
        """Crear embedding simple basado en hash"""
        # Normalizar texto
        text = text.lower().strip()
        
        # Crear hash
        hash_obj = hashlib.md5(text.encode())
        hash_bytes = hash_obj.digest()
        
        # Convertir a embedding de 384 dimensiones
        embedding = []
        for i in range(384):
            byte_val = hash_bytes[i % len(hash_bytes)]
            embedding.append(float(byte_val) / 255.0)
        
        return embedding
    
    def add_task(self, task_id: int, title: str, description: str, tags: List[str]) -> bool:
        """Agregar tarea a la base de datos vectorial"""
        try:
            document_text = f"{title} | {description} | Tags: {', '.join(tags)}"
            embedding = self._create_simple_embedding(document_text)
            
            metadata = {
                "task_id": task_id,
                "title": title,
                "description": description,
                "tags": json.dumps(tags)
            }
            
            self.collection.add(
                embeddings=[embedding],
                documents=[document_text],
                metadatas=[metadata],
                ids=[f"task_{task_id}"]
            )
            return True
        except Exception as e:
            print(f"Error agregando tarea: {e}")
            return False
    
    def update_task(self, task_id: int, title: str, description: str, tags: List[str]) -> bool:
        """Actualizar tarea"""
        try:
            self.delete_task(task_id)
            return self.add_task(task_id, title, description, tags)
        except Exception as e:
            print(f"Error actualizando tarea: {e}")
            return False
    
    def delete_task(self, task_id: int) -> bool:
        """Eliminar tarea"""
        try:
            self.collection.delete(ids=[f"task_{task_id}"])
            return True
        except Exception as e:
            print(f"Error eliminando tarea: {e}")
            return False
    
    def search_tasks(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Búsqueda simple de tareas"""
        try:
            query_embedding = self._create_simple_embedding(query)
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=min(limit, 100),
                include=["documents", "metadatas", "distances"]
            )
            
            search_results = []
            if results["ids"] and len(results["ids"]) > 0:
                for i in range(len(results["ids"][0])):
                    metadata = results["metadatas"][0][i]
                    distance = results["distances"][0][i]
                    
                    similarity_score = max(0, 1 - distance)
                    
                    result = {
                        "task_id": metadata["task_id"],
                        "title": metadata["title"],
                        "description": metadata["description"],
                        "tags": json.loads(metadata["tags"]),
                        "similarity_score": round(similarity_score, 4)
                    }
                    search_results.append(result)
            
            return sorted(search_results, key=lambda x: x["similarity_score"], reverse=True)
        except Exception as e:
            print(f"Error en búsqueda: {e}")
            return []
    
    def get_similar_tasks(self, task_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        """Obtener tareas similares"""
        try:
            task_results = self.collection.get(
                ids=[f"task_{task_id}"],
                include=["documents"]
            )
            
            if not task_results["documents"]:
                return []
            
            reference_document = task_results["documents"][0]
            results = self.search_tasks(reference_document, limit + 1)
            
            return [r for r in results if r["task_id"] != task_id][:limit]
        except Exception as e:
            print(f"Error obteniendo tareas similares: {e}")
            return []
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas"""
        try:
            count = self.collection.count()
            return {
                "total_tasks": count,
                "collection_name": self.collection.name,
                "embedding_model": "simple_hash",
                "db_path": self.db_path
            }
        except Exception as e:
            return {"total_tasks": 0, "error": str(e)}
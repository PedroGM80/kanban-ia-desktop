#!/usr/bin/env python3
"""
Servidor backend para Kanban IA Desktop
FastAPI + SQLite + ChromaDB + llama.cpp
"""

import os
import sys
import json
import sqlite3
import uvicorn
import traceback
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from pathlib import Path

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Importar nuestros módulos
from rag_service import RAGService
from llama_runner import LlamaRunner
from retro import RetroGenerator

# Configuración de paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR.parent / "models"

# Crear directorios si no existen
DATA_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

# Configuración de la base de datos
DB_PATH = DATA_DIR / "kanban.db"

# Modelos Pydantic
class Task(BaseModel):
    id: Optional[int] = None
    title: str
    description: str = ""
    status: str = "todo"  # todo, doing, done
    priority: str = "medium"  # low, medium, high
    tags: List[str] = []
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    completed_at: Optional[str] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    tags: Optional[List[str]] = None

class SearchQuery(BaseModel):
    query: str
    limit: int = 10

class RetroRequest(BaseModel):
    sprint_name: str = "Sprint Actual"
    task_ids: Optional[List[int]] = None

# Inicializar FastAPI
app = FastAPI(title="Kanban IA Backend", version="0.1.0")

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Servicios globales
rag_service = None
llama_runner = None
retro_generator = None

def get_db_connection():
    """Obtener conexión a la base de datos SQLite"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Inicializar la base de datos SQLite"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Crear tabla de tareas
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'todo',
            priority TEXT DEFAULT 'medium',
            tags TEXT,  -- JSON array as string
            created_at TEXT,
            updated_at TEXT,
            completed_at TEXT
        )
    ''')
    
    # Crear tabla de retrospectivas
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS retrospectives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sprint_name TEXT NOT NULL,
            content TEXT,  -- JSON content
            created_at TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

@app.on_event("startup")
async def startup_event():
    """Inicializar servicios al arrancar"""
    global rag_service, llama_runner, retro_generator
    
    print("🚀 Iniciando Kanban IA Backend...")
    
    # Inicializar base de datos
    init_database()
    
    # Inicializar servicios de IA
    try:
        rag_service = RAGService(str(DATA_DIR / "chroma_db"))
        llama_runner = LlamaRunner(str(MODELS_DIR))
        retro_generator = RetroGenerator(llama_runner, rag_service)
        print("✅ Servicios de IA inicializados correctamente")
    except Exception as e:
        print(f"⚠️  Error inicializando servicios IA: {e}")
        # Continuar sin IA si hay problemas
        pass

@app.get("/health")
async def health_check():
    """Endpoint de salud"""
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "services": {
            "database": os.path.exists(str(DB_PATH)),
            "rag": rag_service is not None,
            "llama": llama_runner is not None
        }
    }

# === ENDPOINTS DE TAREAS ===

@app.get("/api/tasks", response_model=List[Task])
async def get_tasks():
    """Obtener todas las tareas"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM tasks ORDER BY created_at DESC
    ''')
    
    rows = cursor.fetchall()
    conn.close()
    
    tasks = []
    for row in rows:
        task_dict = dict(row)
        # Parsear tags JSON
        if task_dict['tags']:
            task_dict['tags'] = json.loads(task_dict['tags'])
        else:
            task_dict['tags'] = []
        tasks.append(Task(**task_dict))
    
    return tasks

@app.post("/api/tasks", response_model=Task)
async def create_task(task: Task):
    """Crear nueva tarea"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    now = datetime.now(timezone.utc).isoformat()
    tags_json = json.dumps(task.tags)
    
    cursor.execute('''
        INSERT INTO tasks (title, description, status, priority, tags, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (task.title, task.description, task.status, task.priority, tags_json, now, now))
    
    task_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # Agregar a RAG para búsquedas contextuales
    if rag_service:
        try:
            rag_service.add_task(task_id, task.title, task.description, task.tags)
        except Exception as e:
            print(f"Error agregando tarea a RAG: {e}")
    
    # Devolver tarea creada
    task.id = task_id
    task.created_at = now
    task.updated_at = now
    
    return task

@app.get("/api/tasks/{task_id}", response_model=Task)
async def get_task(task_id: int):
    """Obtener tarea específica"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    
    task_dict = dict(row)
    if task_dict['tags']:
        task_dict['tags'] = json.loads(task_dict['tags'])
    else:
        task_dict['tags'] = []
    
    return Task(**task_dict)

@app.put("/api/tasks/{task_id}", response_model=Task)
async def update_task(task_id: int, task_update: TaskUpdate):
    """Actualizar tarea"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Verificar que existe
    cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
    existing = cursor.fetchone()
    if not existing:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    
    # Preparar datos de actualización
    update_fields = []
    values = []
    
    now = datetime.now(timezone.utc).isoformat()
    
    if task_update.title is not None:
        update_fields.append("title = ?")
        values.append(task_update.title)
    
    if task_update.description is not None:
        update_fields.append("description = ?")
        values.append(task_update.description)
    
    if task_update.status is not None:
        update_fields.append("status = ?")
        values.append(task_update.status)
        
        # Si se marca como completada
        if task_update.status == "done" and existing['status'] != "done":
            update_fields.append("completed_at = ?")
            values.append(now)
    
    if task_update.priority is not None:
        update_fields.append("priority = ?")
        values.append(task_update.priority)
    
    if task_update.tags is not None:
        update_fields.append("tags = ?")
        values.append(json.dumps(task_update.tags))
    
    update_fields.append("updated_at = ?")
    values.append(now)
    values.append(task_id)
    
    # Ejecutar actualización
    query = f"UPDATE tasks SET {', '.join(update_fields)} WHERE id = ?"
    cursor.execute(query, values)
    conn.commit()
    conn.close()
    
    # Actualizar en RAG
    if rag_service:
        try:
            title = task_update.title or existing['title']
            description = task_update.description or existing['description']
            tags = task_update.tags or json.loads(existing['tags'] or '[]')
            rag_service.update_task(task_id, title, description, tags)
        except Exception as e:
            print(f"Error actualizando tarea en RAG: {e}")
    
    # Devolver tarea actualizada
    return await get_task(task_id)

@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: int):
    """Eliminar tarea"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    
    conn.commit()
    conn.close()
    
    # Eliminar de RAG
    if rag_service:
        try:
            rag_service.delete_task(task_id)
        except Exception as e:
            print(f"Error eliminando tarea de RAG: {e}")
    
    return {"message": "Tarea eliminada correctamente"}

# === ENDPOINTS DE BÚSQUEDA ===

@app.post("/api/search")
async def search_tasks(search_query: SearchQuery):
    """Búsqueda contextual de tareas usando RAG"""
    if not rag_service:
        raise HTTPException(status_code=503, detail="Servicio de búsqueda no disponible")
    
    try:
        results = rag_service.search_tasks(search_query.query, search_query.limit)
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en búsqueda: {str(e)}")

# === ENDPOINTS DE RETROSPECTIVA ===

@app.post("/api/retrospective")
async def generate_retrospective(retro_request: RetroRequest):
    """Generar retrospectiva usando IA con manejo mejorado de errores"""
    print(f"[API] Iniciando generacion de retrospectiva: {retro_request.sprint_name}")
    
    # Verificar si el generador está disponible
    if not retro_generator:
        print("[WARN] Servicio de retrospectiva no disponible, creando generador basico")
        # Crear generador básico si no existe
        from retro import RetroGenerator
        temp_generator = RetroGenerator()
    else:
        temp_generator = retro_generator
    
    conn = None
    try:
        # Obtener tareas para la retrospectiva
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if retro_request.task_ids:
            # Tareas específicas
            print(f"[API] Obteniendo {len(retro_request.task_ids)} tareas especificas")
            placeholders = ','.join('?' * len(retro_request.task_ids))
            cursor.execute(f'SELECT * FROM tasks WHERE id IN ({placeholders})', retro_request.task_ids)
        else:
            # Todas las tareas (no solo completadas) para análisis más completo
            print("[API] Obteniendo todas las tareas para analisis completo")
            cursor.execute('''
                SELECT * FROM tasks 
                ORDER BY created_at DESC
                LIMIT 100
            ''')
        
        rows = cursor.fetchall()
        print(f"[API] Encontradas {len(rows)} tareas para analisis")
        
        # Convertir a formato para retrospectiva
        tasks_data = []
        for row in rows:
            try:
                task_dict = dict(row)
                # Manejar tags de forma segura
                if task_dict.get('tags'):
                    try:
                        if isinstance(task_dict['tags'], str):
                            task_dict['tags'] = json.loads(task_dict['tags'])
                    except (json.JSONDecodeError, TypeError):
                        print(f"[WARN] Error parseando tags para tarea {task_dict.get('id', 'unknown')}: {task_dict.get('tags')}")
                        task_dict['tags'] = []
                else:
                    task_dict['tags'] = []
                
                tasks_data.append(task_dict)
            except Exception as task_error:
                print(f"[WARN] Error procesando tarea: {task_error}")
                continue
        
        conn.close()
        conn = None
        
        print(f"[API] Procesadas {len(tasks_data)} tareas correctamente")
        
        # Generar retrospectiva
        print("[API] Generando retrospectiva...")
        retrospective = temp_generator.generate_retrospective(
            retro_request.sprint_name,
            tasks_data
        )
        
        # Guardar retrospectiva
        print("[API] Guardando retrospectiva en base de datos...")
        conn = get_db_connection()
        cursor = conn.cursor()
        
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute('''
            INSERT INTO retrospectives (sprint_name, content, created_at)
            VALUES (?, ?, ?)
        ''', (retro_request.sprint_name, json.dumps(retrospective), now))
        
        retro_id = cursor.lastrowid
        conn.commit()
        conn.close()
        conn = None
        
        print(f"[API] Retrospectiva generada y guardada con ID: {retro_id}")
        
        return {
            "id": retro_id,
            "sprint_name": retro_request.sprint_name,
            "retrospective": retrospective,
            "created_at": now
        }
        
    except Exception as e:
        print(f"[ERROR] Error generando retrospectiva: {str(e)}")
        print(f"Traceback completo: {traceback.format_exc()}")
        
        # Cerrar conexión si está abierta
        if conn:
            try:
                conn.close()
            except:
                pass
        
        # Intentar generar retrospectiva básica de emergencia
        try:
            print("[API] Intentando generar retrospectiva basica de emergencia...")
            emergency_generator = RetroGenerator()
            emergency_retro = emergency_generator.generate_retrospective(
                retro_request.sprint_name,
                []
            )
            
            return {
                "id": None,
                "sprint_name": retro_request.sprint_name,
                "retrospective": emergency_retro,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "warning": "Retrospectiva generada en modo de emergencia debido a errores técnicos"
            }
            
        except Exception as emergency_error:
            print(f"[ERROR] Error incluso en modo de emergencia: {emergency_error}")
            raise HTTPException(
                status_code=500, 
                detail=f"Error crítico generando retrospectiva: {str(e)}. Error de emergencia: {str(emergency_error)}"
            )

@app.get("/api/retrospectives")
async def get_retrospectives():
    """Obtener todas las retrospectivas"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM retrospectives ORDER BY created_at DESC')
        rows = cursor.fetchall()
        conn.close()
        
        retrospectives = []
        for row in rows:
            retro_dict = dict(row)
            try:
                retro_dict['content'] = json.loads(retro_dict['content'])
            except json.JSONDecodeError:
                retro_dict['content'] = {"error": "Contenido malformado"}
            retrospectives.append(retro_dict)
        
        print(f"[API] Devolviendo {len(retrospectives)} retrospectivas")
        return retrospectives
        
    except Exception as e:
        print(f"[ERROR] Error obteniendo retrospectivas: {e}")
        raise HTTPException(status_code=500, detail=f"Error obteniendo retrospectivas: {str(e)}")

if __name__ == "__main__":
    print("🚀 Iniciando servidor Kanban IA Backend...")
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        log_level="info",
        access_log=False
    )
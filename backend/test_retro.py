#!/usr/bin/env python3
"""
Script de prueba para el generador de retrospectivas
"""

import sys
import os
import json
from datetime import datetime, timezone

# Agregar el directorio backend al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from retro import RetroGenerator

def test_retrospective_generator():
    """Probar el generador de retrospectivas con datos de ejemplo"""
    
    print("[TEST] Iniciando pruebas del generador de retrospectivas...")
    
    # Crear generador
    generator = RetroGenerator()
    
    # Datos de prueba
    test_tasks = [
        {
            "id": 1,
            "title": "Implementar autenticación",
            "description": "Sistema de login con JWT",
            "status": "done",
            "priority": "high",
            "tags": ["backend", "security"],
            "created_at": "2024-01-01T10:00:00Z",
            "completed_at": "2024-01-03T15:30:00Z"
        },
        {
            "id": 2,
            "title": "Diseñar interfaz de usuario",
            "description": "Mockups y wireframes",
            "status": "done",
            "priority": "medium",
            "tags": ["frontend", "design"],
            "created_at": "2024-01-02T09:00:00Z",
            "completed_at": "2024-01-04T12:00:00Z"
        },
        {
            "id": 3,
            "title": "Configurar base de datos",
            "description": "Setup PostgreSQL",
            "status": "doing",
            "priority": "high",
            "tags": ["backend", "database"],
            "created_at": "2024-01-03T14:00:00Z"
        },
        {
            "id": 4,
            "title": "Escribir documentación",
            "description": "API docs y README",
            "status": "todo",
            "priority": "low",
            "tags": ["documentation"],
            "created_at": "2024-01-04T11:00:00Z"
        }
    ]
    
    # Prueba 1: Retrospectiva normal
    print("\n[TEST] Prueba 1: Retrospectiva con tareas mixtas")
    try:
        retro = generator.generate_retrospective("Sprint de Prueba", test_tasks)
        print("[OK] Retrospectiva generada exitosamente")
        print(f"   - Sprint: {retro['sprint_name']}")
        print(f"   - Resumen: {retro['executive_summary']}")
        print(f"   - Estadísticas: {retro['statistics']}")
        print(f"   - Recomendaciones: {len(retro['recommendations'])}")
    except Exception as e:
        print(f"[ERROR] Error en prueba 1: {e}")
        return False
    
    # Prueba 2: Sin tareas
    print("\n[TEST] Prueba 2: Retrospectiva sin tareas")
    try:
        retro_empty = generator.generate_retrospective("Sprint Vacio", [])
        print("[OK] Retrospectiva vacia generada exitosamente")
        print(f"   - Resumen: {retro_empty['executive_summary']}")
    except Exception as e:
        print(f"[ERROR] Error en prueba 2: {e}")
        return False
    
    # Prueba 3: Solo tareas completadas
    print("\n[TEST] Prueba 3: Solo tareas completadas")
    completed_tasks = [t for t in test_tasks if t['status'] == 'done']
    try:
        retro_completed = generator.generate_retrospective("Sprint Exitoso", completed_tasks)
        print("[OK] Retrospectiva de tareas completadas generada exitosamente")
        print(f"   - Tasa de completado: {retro_completed['statistics']['completion_rate']}")
    except Exception as e:
        print(f"[ERROR] Error en prueba 3: {e}")
        return False
    
    # Prueba 4: Tareas con tags problematicos
    print("\n[TEST] Prueba 4: Tareas con datos problematicos")
    problematic_tasks = [
        {
            "id": 5,
            "title": "Tarea con tags JSON string",
            "description": "",
            "status": "done",
            "priority": "medium",
            "tags": '["frontend", "react"]',  # String JSON en lugar de lista
            "created_at": "2024-01-01T10:00:00Z"
        },
        {
            "id": 6,
            "title": "Tarea sin tags",
            "description": "Sin tags definidos",
            "status": "done",
            "priority": None,  # Prioridad nula
            "created_at": "2024-01-01T10:00:00Z"
        }
    ]
    
    try:
        retro_problematic = generator.generate_retrospective("Sprint Problematico", problematic_tasks)
        print("[OK] Retrospectiva con datos problematicos generada exitosamente")
    except Exception as e:
        print(f"[ERROR] Error en prueba 4: {e}")
        return False
    
    print("\n[SUCCESS] Todas las pruebas pasaron exitosamente!")
    
    # Mostrar ejemplo de salida JSON
    print("\n[OUTPUT] Ejemplo de salida JSON:")
    print(json.dumps(retro, indent=2, ensure_ascii=False))
    
    return True

if __name__ == "__main__":
    success = test_retrospective_generator()
    sys.exit(0 if success else 1)
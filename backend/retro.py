"""
Generador de retrospectivas simplificado
"""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from collections import Counter
import traceback

class RetroGenerator:
    def __init__(self, llama_runner=None, rag_service=None):
        self.llama_runner = llama_runner
        self.rag_service = rag_service
        print(f"[RETRO] RetroGenerator inicializado - LLama: {llama_runner is not None}, RAG: {rag_service is not None}")
    
    def generate_retrospective(self, sprint_name: str, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generar retrospectiva completa con manejo de errores mejorado"""
        try:
            print(f"[RETRO] Generando retrospectiva para '{sprint_name}' con {len(tasks)} tareas")
            
            if not tasks:
                return self._create_empty_retrospective(sprint_name)
            
            # Análisis básico de tareas
            stats = self._calculate_basic_stats(tasks)
            
            # Generar secciones de análisis
            sections = self._generate_analysis_sections(tasks, stats)
            
            # Generar recomendaciones
            recommendations = self._generate_recommendations(stats, tasks)
            
            # Crear retrospectiva completa
            retrospective = {
                "sprint_name": sprint_name,
                "executive_summary": self._generate_executive_summary(stats, tasks),
                "statistics": stats,
                "sections": sections,
                "recommendations": recommendations,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "generator_version": "1.1"
            }
            
            print(f"[RETRO] Retrospectiva generada exitosamente")
            return retrospective
            
        except Exception as e:
            print(f"[ERROR] Error generando retrospectiva: {e}")
            print(f"Traceback: {traceback.format_exc()}")
            return self._create_fallback_retrospective(sprint_name, tasks, str(e))
    
    def _create_empty_retrospective(self, sprint_name: str) -> Dict[str, Any]:
        """Crear retrospectiva para cuando no hay tareas"""
        return {
            "sprint_name": sprint_name,
            "executive_summary": "No hay tareas disponibles para analizar en este sprint.",
            "statistics": {
                "total_tasks": 0,
                "completed_tasks": 0,
                "completion_rate": 0.0,
                "priority_distribution": {},
                "top_tags": {}
            },
            "sections": {
                "principales_logros": "No se registraron tareas completadas.",
                "desafios_y_blockers": "Sin información suficiente para identificar desafíos.",
                "areas_de_mejora": "Comenzar agregando tareas al sprint para poder generar análisis."
            },
            "recommendations": [
                "Agregar tareas al backlog del sprint",
                "Definir objetivos claros para el próximo sprint",
                "Establecer métricas de seguimiento"
            ],
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generator_version": "1.1"
        }
    
    def _calculate_basic_stats(self, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calcular estadísticas básicas de las tareas"""
        try:
            total_tasks = len(tasks)
            completed_tasks = len([t for t in tasks if t.get('status') == 'done'])
            in_progress_tasks = len([t for t in tasks if t.get('status') == 'doing'])
            todo_tasks = len([t for t in tasks if t.get('status') == 'todo'])
            
            completion_rate = completed_tasks / total_tasks if total_tasks > 0 else 0
            
            # Análisis por prioridad
            priority_counts = Counter(t.get('priority', 'medium') for t in tasks)
            
            # Análisis por tags
            all_tags = []
            for task in tasks:
                tags = task.get('tags', [])
                if isinstance(tags, str):
                    try:
                        tags = json.loads(tags) if tags else []
                    except json.JSONDecodeError:
                        tags = []
                elif not isinstance(tags, list):
                    tags = []
                all_tags.extend(tags)
            
            tag_counts = Counter(all_tags) if all_tags else Counter()
            
            # Calcular tiempo promedio de completado (si está disponible)
            avg_completion_time = self._calculate_avg_completion_time(tasks)
            
            stats = {
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "in_progress_tasks": in_progress_tasks,
                "todo_tasks": todo_tasks,
                "completion_rate": round(completion_rate, 3),
                "priority_distribution": dict(priority_counts),
                "top_tags": dict(tag_counts.most_common(10))
            }
            
            if avg_completion_time is not None:
                stats["avg_completion_time_days"] = avg_completion_time
            
            return stats
            
        except Exception as e:
            print(f"[ERROR] Error calculando estadisticas: {e}")
            return {
                "total_tasks": len(tasks),
                "completed_tasks": 0,
                "completion_rate": 0.0,
                "priority_distribution": {},
                "top_tags": {}
            }
    
    def _calculate_avg_completion_time(self, tasks: List[Dict[str, Any]]) -> Optional[float]:
        """Calcular tiempo promedio de completado en días"""
        try:
            completed_tasks = [t for t in tasks if t.get('status') == 'done' and t.get('completed_at') and t.get('created_at')]
            
            if not completed_tasks:
                return None
            
            total_days = 0
            valid_tasks = 0
            
            for task in completed_tasks:
                try:
                    created = datetime.fromisoformat(task['created_at'].replace('Z', '+00:00'))
                    completed = datetime.fromisoformat(task['completed_at'].replace('Z', '+00:00'))
                    days = (completed - created).days
                    if days >= 0:  # Solo contar tiempos válidos
                        total_days += days
                        valid_tasks += 1
                except (ValueError, KeyError):
                    continue
            
            return round(total_days / valid_tasks, 1) if valid_tasks > 0 else None
            
        except Exception as e:
            print(f"[ERROR] Error calculando tiempo promedio: {e}")
            return None
    
    def _generate_executive_summary(self, stats: Dict[str, Any], tasks: List[Dict[str, Any]]) -> str:
        """Generar resumen ejecutivo"""
        try:
            completion_rate = stats.get('completion_rate', 0)
            total_tasks = stats.get('total_tasks', 0)
            completed_tasks = stats.get('completed_tasks', 0)
            
            if completion_rate >= 0.9:
                performance = "excelente rendimiento"
            elif completion_rate >= 0.7:
                performance = "buen rendimiento"
            elif completion_rate >= 0.5:
                performance = "rendimiento moderado"
            else:
                performance = "rendimiento por debajo del objetivo"
            
            summary = f"Sprint completado con {completion_rate:.1%} de éxito ({completed_tasks}/{total_tasks} tareas), mostrando {performance}."
            
            # Agregar información adicional si está disponible
            if stats.get('avg_completion_time_days'):
                summary += f" Tiempo promedio de completado: {stats['avg_completion_time_days']} días."
            
            if stats.get('top_tags'):
                top_tag = list(stats['top_tags'].keys())[0] if stats['top_tags'] else None
                if top_tag:
                    summary += f" Área de enfoque principal: {top_tag}."
            
            return summary
            
        except Exception as e:
            print(f"[ERROR] Error generando resumen ejecutivo: {e}")
            return "Sprint completado. Ver estadísticas detalladas para más información."
    
    def _generate_analysis_sections(self, tasks: List[Dict[str, Any]], stats: Dict[str, Any]) -> Dict[str, str]:
        """Generar secciones de análisis detallado"""
        try:
            completed_tasks = [t for t in tasks if t.get('status') == 'done']
            pending_tasks = [t for t in tasks if t.get('status') in ['todo', 'doing']]
            
            # Principales logros
            achievements = self._analyze_achievements(completed_tasks, stats)
            
            # Desafíos y bloqueadores
            challenges = self._analyze_challenges(pending_tasks, stats)
            
            # Áreas de mejora
            improvements = self._analyze_improvements(tasks, stats)
            
            return {
                "principales_logros": achievements,
                "desafios_y_blockers": challenges,
                "areas_de_mejora": improvements
            }
            
        except Exception as e:
            print(f"[ERROR] Error generando secciones de analisis: {e}")
            return {
                "principales_logros": "Error analizando logros.",
                "desafios_y_blockers": "Error analizando desafíos.",
                "areas_de_mejora": "Error analizando mejoras."
            }
    
    def _analyze_achievements(self, completed_tasks: List[Dict[str, Any]], stats: Dict[str, Any]) -> str:
        """Analizar principales logros"""
        if not completed_tasks:
            return "No se completaron tareas en este sprint."
        
        achievements = []
        achievements.append(f"Se completaron exitosamente {len(completed_tasks)} tareas.")
        
        # Análisis por prioridad
        high_priority_completed = len([t for t in completed_tasks if t.get('priority') == 'high'])
        if high_priority_completed > 0:
            achievements.append(f"Se finalizaron {high_priority_completed} tareas de alta prioridad.")
        
        # Análisis por tags
        if stats.get('top_tags'):
            top_areas = list(stats['top_tags'].keys())[:3]
            if top_areas:
                achievements.append(f"Principales áreas de trabajo: {', '.join(top_areas)}.")
        
        # Tiempo de completado
        if stats.get('avg_completion_time_days') and stats['avg_completion_time_days'] <= 3:
            achievements.append("Excelente tiempo de respuesta en la finalización de tareas.")
        
        return "\n".join(achievements)
    
    def _analyze_challenges(self, pending_tasks: List[Dict[str, Any]], stats: Dict[str, Any]) -> str:
        """Analizar desafíos y bloqueadores"""
        if not pending_tasks:
            return "No se identificaron bloqueadores significativos. Todas las tareas fueron completadas."
        
        challenges = []
        challenges.append(f"{len(pending_tasks)} tareas quedaron pendientes de finalización.")
        
        # Análisis por prioridad de tareas pendientes
        high_priority_pending = len([t for t in pending_tasks if t.get('priority') == 'high'])
        if high_priority_pending > 0:
            challenges.append(f"{high_priority_pending} tareas de alta prioridad no se completaron.")
        
        # Análisis de tareas en progreso vs todo
        doing_tasks = len([t for t in pending_tasks if t.get('status') == 'doing'])
        todo_tasks = len([t for t in pending_tasks if t.get('status') == 'todo'])
        
        if doing_tasks > todo_tasks:
            challenges.append("Varias tareas quedaron en progreso, posible indicador de subestimación de esfuerzo.")
        elif todo_tasks > doing_tasks * 2:
            challenges.append("Muchas tareas no fueron iniciadas, posible problema de priorización.")
        
        return "\n".join(challenges) if challenges else "Sin desafíos significativos identificados."
    
    def _analyze_improvements(self, tasks: List[Dict[str, Any]], stats: Dict[str, Any]) -> str:
        """Analizar áreas de mejora"""
        improvements = []
        completion_rate = stats.get('completion_rate', 0)
        
        if completion_rate < 0.7:
            improvements.append("Mejorar la planificación y estimación de tareas para el próximo sprint.")
            improvements.append("Considerar reducir la carga de trabajo o aumentar la capacidad del equipo.")
        elif completion_rate < 0.9:
            improvements.append("Ajustar ligeramente la planificación para optimizar el rendimiento.")
        else:
            improvements.append("Mantener el excelente ritmo de trabajo actual.")
            improvements.append("Considerar incrementar gradualmente la capacidad del sprint.")
        
        # Análisis de distribución de prioridades
        priority_dist = stats.get('priority_distribution', {})
        if priority_dist.get('high', 0) > priority_dist.get('medium', 0) + priority_dist.get('low', 0):
            improvements.append("Balancear mejor la distribución de prioridades en el backlog.")
        
        # Análisis de tiempo promedio
        if stats.get('avg_completion_time_days') and stats['avg_completion_time_days'] > 7:
            improvements.append("Revisar el tamaño de las tareas para reducir el tiempo de completado.")
        
        return "\n".join(improvements) if improvements else "El sprint mostró un rendimiento óptimo."
    
    def _generate_recommendations(self, stats: Dict[str, Any], tasks: List[Dict[str, Any]]) -> List[str]:
        """Generar recomendaciones específicas"""
        try:
            recommendations = []
            completion_rate = stats.get('completion_rate', 0)
            
            # Recomendaciones basadas en tasa de completado
            if completion_rate < 0.5:
                recommendations.append("Reducir significativamente la carga del próximo sprint")
                recommendations.append("Revisar y mejorar el proceso de estimación de tareas")
            elif completion_rate < 0.8:
                recommendations.append("Ajustar ligeramente la planificación del próximo sprint")
                recommendations.append("Identificar y eliminar impedimentos recurrentes")
            else:
                recommendations.append("Mantener el excelente ritmo de trabajo")
                recommendations.append("Considerar incrementar gradualmente la capacidad")
            
            # Recomendaciones basadas en prioridades
            priority_dist = stats.get('priority_distribution', {})
            if priority_dist.get('high', 0) > 0:
                recommendations.append("Continuar priorizando tareas de alto impacto")
            
            # Recomendaciones basadas en tags
            if stats.get('top_tags'):
                top_tag = list(stats['top_tags'].keys())[0]
                recommendations.append(f"Mantener el enfoque en el área de {top_tag}")
            
            # Recomendación general
            recommendations.append("Realizar retrospectiva detallada con todo el equipo")
            
            return recommendations[:6]  # Limitar a 6 recomendaciones
            
        except Exception as e:
            print(f"[ERROR] Error generando recomendaciones: {e}")
            return [
                "Revisar el proceso de planificación del sprint",
                "Mejorar la comunicación del equipo",
                "Realizar retrospectiva completa"
            ]
    
    def _create_fallback_retrospective(self, sprint_name: str, tasks: List[Dict[str, Any]], error_msg: str) -> Dict[str, Any]:
        """Crear retrospectiva de respaldo en caso de error"""
        task_count = len(tasks) if tasks else 0
        completed_count = len([t for t in tasks if t.get('status') == 'done']) if tasks else 0
        
        return {
            "sprint_name": sprint_name,
            "executive_summary": f"Retrospectiva generada con funcionalidad limitada debido a un error técnico. {completed_count}/{task_count} tareas completadas.",
            "statistics": {
                "total_tasks": task_count,
                "completed_tasks": completed_count,
                "completion_rate": completed_count / task_count if task_count > 0 else 0,
                "priority_distribution": {},
                "top_tags": {}
            },
            "sections": {
                "principales_logros": f"Se completaron {completed_count} tareas durante el sprint.",
                "desafios_y_blockers": f"Error técnico en el análisis: {error_msg}",
                "areas_de_mejora": "Revisar la configuración del sistema de retrospectivas."
            },
            "recommendations": [
                "Verificar la configuración del sistema",
                "Contactar al administrador si el problema persiste",
                "Realizar retrospectiva manual mientras se resuelve el issue"
            ],
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generator_version": "1.1-fallback",
            "error": error_msg
        }
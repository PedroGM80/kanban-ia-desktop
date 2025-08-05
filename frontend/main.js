    
    // === RETROSPECTIVA ===
    
    openRetroModal() {
        document.getElementById('retroModal').classList.remove('hidden');
        document.getElementById('retroConfig').style.display = 'block';
        document.getElementById('retroLoading').classList.add('hidden');
        document.getElementById('retroContent').classList.add('hidden');
    }
    
    closeRetroModal() {
        document.getElementById('retroModal').classList.add('hidden');
    }
    
    async generateRetrospective() {
        const sprintName = document.getElementById('sprintName').value.trim() || 'Sprint Actual';
        
        try {
            // Mostrar loading
            document.getElementById('retroConfig').style.display = 'none';
            document.getElementById('retroLoading').classList.remove('hidden');
            document.getElementById('retroContent').classList.add('hidden');
            
            // Generar retrospectiva
            const response = await this.apiRequest('/api/retrospective', 'POST', {
                sprint_name: sprintName
            });
            
            this.displayRetrospective(response);
            
        } catch (error) {
            console.error('Error generando retrospectiva:', error);
            this.showNotification('Error generando retrospectiva. Generando resumen básico...', 'warning');
            
            // Fallback a resumen básico sin IA
            this.generateBasicRetrospective(sprintName);
        }
    }
    
    displayRetrospective(retroData) {
        // Ocultar loading y mostrar contenido
        document.getElementById('retroLoading').classList.add('hidden');
        document.getElementById('retroContent').classList.remove('hidden');
        
        // Resumen ejecutivo
        if (retroData.executive_summary) {
            document.getElementById('summaryText').textContent = retroData.executive_summary;
        }
        
        // Estadísticas
        const stats = retroData.statistics || {};
        document.getElementById('statTotalTasks').textContent = stats.total_tasks || 0;
        document.getElementById('statCompletedTasks').textContent = stats.completed_tasks || 0;
        document.getElementById('statCompletionRate').textContent = 
            stats.completion_rate ? `${Math.round(stats.completion_rate * 100)}%` : '0%';
        document.getElementById('statAvgTime').textContent = 
            stats.avg_completion_time_days ? `${stats.avg_completion_time_days}d` : '-';
        
        // Secciones de análisis
        const sections = retroData.sections || {};
        
        if (sections.principales_logros) {
            document.getElementById('achievements').innerHTML = this.formatRetroSection(sections.principales_logros);
        }
        
        if (sections.desafios_y_blockers) {
            document.getElementById('blockers').innerHTML = this.formatRetroSection(sections.desafios_y_blockers);
        }
        
        if (sections.areas_de_mejora) {
            document.getElementById('improvements').innerHTML = this.formatRetroSection(sections.areas_de_mejora);
        }
        
        // Recomendaciones
        const recommendations = retroData.recommendations || [];
        const recList = document.getElementById('recommendations');
        recList.innerHTML = recommendations.map(rec => `<li class="flex items-start"><i class="fas fa-arrow-right mr-2 mt-1"></i>${rec}</li>`).join('');
        
        // Guardar datos para exportación
        this.currentRetrospective = retroData;
    }
    
    formatRetroSection(content) {
        if (!content) return '<p class="text-gray-500">No hay información disponible</p>';
        
        // Convertir saltos de línea en párrafos
        return content.split('\n')
            .filter(line => line.trim())
            .map(line => `<p class="mb-2">${line.trim()}</p>`)
            .join('');
    }
    
    generateBasicRetrospective(sprintName) {
        // Generar estadísticas básicas cuando la IA no está disponible
        const completedTasks = this.tasks.filter(t => t.status === 'done');
        const totalTasks = this.tasks.length;
        const completionRate = totalTasks > 0 ? completedTasks.length / totalTasks : 0;
        
        // Análisis de prioridades
        const priorityStats = {
            high: this.tasks.filter(t => t.priority === 'high').length,
            medium: this.tasks.filter(t => t.priority === 'medium').length,
            low: this.tasks.filter(t => t.priority === 'low').length
        };
        
        // Tags más comunes
        const allTags = this.tasks.flatMap(t => t.tags || []);
        const tagCounts = {};
        allTags.forEach(tag => {
            tagCounts[tag] = (tagCounts[tag] || 0) + 1;
        });
        const topTags = Object.entries(tagCounts)
            .sort(([,a], [,b]) => b - a)
            .slice(0, 5);
        
        const basicRetro = {
            sprint_name: sprintName,
            executive_summary: `Sprint completado con ${Math.round(completionRate * 100)}% de éxito (${completedTasks.length}/${totalTasks} tareas). ${completionRate >= 0.8 ? 'Excelente rendimiento del equipo.' : completionRate >= 0.6 ? 'Buen rendimiento con margen de mejora.' : 'Rendimiento por debajo del objetivo.'}`,
            statistics: {
                total_tasks: totalTasks,
                completed_tasks: completedTasks.length,
                completion_rate: completionRate
            },
            sections: {
                principales_logros: completedTasks.length > 0 
                    ? `Se completaron ${completedTasks.length} tareas exitosamente.\n${priorityStats.high > 0 ? `${priorityStats.high} tareas de alta prioridad finalizadas.` : ''}\n${topTags.length > 0 ? `Áreas de trabajo principales: ${topTags.map(([tag]) => tag).join(', ')}.` : ''}`
                    : 'No se completaron tareas en este sprint.',
                    
                desafios_y_blockers: totalTasks - completedTasks.length > 0
                    ? `${totalTasks - completedTasks.length} tareas quedaron pendientes.\n${priorityStats.high > completedTasks.filter(t => t.priority === 'high').length ? 'Algunas tareas de alta prioridad no se completaron.' : ''}`
                    : 'No se identificaron bloqueadores significativos.',
                    
                areas_de_mejora: completionRate < 0.8
                    ? `Mejorar la planificación para alcanzar más tareas.\nRevisar estimaciones de esfuerzo.\n${priorityStats.high > 0 ? 'Enfocarse en tareas de alta prioridad.' : ''}`
                    : 'Mantener el buen ritmo de trabajo.\nConsiderar aumentar ligeramente la capacidad.'
            },
            recommendations: [
                completionRate < 0.7 ? 'Reducir la carga de trabajo del próximo sprint' : 'Mantener o incrementar ligeramente la capacidad',
                'Revisar y ajustar estimaciones basadas en el rendimiento actual',
                topTags.length > 0 ? `Continuar enfoque en: ${topTags[0][0]}` : 'Definir áreas de enfoque más claras',
                'Realizar retrospectiva completa con el equipo'
            ].filter(Boolean)
        };
        
        this.displayRetrospective(basicRetro);
    }
    
    async exportRetrospective() {
        if (!this.currentRetrospective) {
            this.showNotification('No hay retrospectiva para exportar', 'warning');
            return;
        }
        
        try {
            // Generar contenido Markdown
            const markdown = this.generateMarkdownExport(this.currentRetrospective);
            
            // Si estamos en Tauri, usar la API de archivos
            if (window.__TAURI__) {
                const { save } = window.__TAURI__.dialog;
                const { writeTextFile } = window.__TAURI__.fs;
                
                const filePath = await save({
                    filters: [{
                        name: 'Markdown',
                        extensions: ['md']
                    }],
                    defaultPath: `retrospectiva-${this.currentRetrospective.sprint_name.toLowerCase().replace(/\s+/g, '-')}.md`
                });
                
                if (filePath) {
                    await writeTextFile(filePath, markdown);
                    this.showNotification('Retrospectiva exportada correctamente', 'success');
                }
            } else {
                // Fallback a descarga del navegador
                this.downloadFile(markdown, `retrospectiva-${Date.now()}.md`, 'text/markdown');
                this.showNotification('Retrospectiva descargada', 'success');
            }
            
        } catch (error) {
            console.error('Error exportando retrospectiva:', error);
            this.showNotification('Error exportando retrospectiva', 'error');
        }
    }
    
    generateMarkdownExport(retroData) {
        const lines = [];
        
        lines.push(`# Retrospectiva: ${retroData.sprint_name}`);
        lines.push(`*Generada el ${new Date().toLocaleDateString()}*\n`);
        
        if (retroData.executive_summary) {
            lines.push('## 📋 Resumen Ejecutivo');
            lines.push(retroData.executive_summary + '\n');
        }
        
        if (retroData.statistics) {
            const stats = retroData.statistics;
            lines.push('## 📊 Métricas Clave');
            lines.push(`- **Tareas totales:** ${stats.total_tasks || 0}`);
            lines.push(`- **Tareas completadas:** ${stats.completed_tasks || 0}`);
            lines.push(`- **Tasa de finalización:** ${Math.round((stats.completion_rate || 0) * 100)}%`);
            if (stats.avg_completion_time_days) {
                lines.push(`- **Tiempo promedio:** ${stats.avg_completion_time_days} días`);
            }
            lines.push('');
        }
        
        const sections = retroData.sections || {};
        const sectionTitles = {
            principales_logros: '🏆 Principales Logros',
            desafios_y_blockers: '🚧 Desafíos y Bloqueadores',
            areas_de_mejora: '📈 Áreas de Mejora'
        };
        
        Object.entries(sections).forEach(([key, content]) => {
            if (content) {
                const title = sectionTitles[key] || key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
                lines.push(`## ${title}`);
                lines.push(content + '\n');
            }
        });
        
        if (retroData.recommendations && retroData.recommendations.length > 0) {
            lines.push('## 💡 Recomendaciones');
            retroData.recommendations.forEach((rec, i) => {
                lines.push(`${i + 1}. ${rec}`);
            });
            lines.push('');
        }
        
        return lines.join('\n');
    }
    
    downloadFile(content, fileName, mimeType) {
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        
        const a = document.createElement('a');
        a.href = url;
        a.download = fileName;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        
        URL.revokeObjectURL(url);
    }
    
    // === UTILIDADES ===
    
    showLoading(show) {
        const overlay = document.getElementById('loadingOverlay');
        if (show) {
            overlay.classList.remove('hidden');
        } else {
            overlay.classList.add('hidden');
        }
    }
    
    showNotification(message, type = 'info') {
        const container = document.getElementById('notifications');
        const notification = document.createElement('div');
        
        const colors = {
            success: 'bg-green-100 border-green-400 text-green-700',
            error: 'bg-red-100 border-red-400 text-red-700',
            warning: 'bg-yellow-100 border-yellow-400 text-yellow-700',
            info: 'bg-blue-100 border-blue-400 text-blue-700'
        };
        
        const icons = {
            success: 'fa-check-circle',
            error: 'fa-exclamation-circle',
            warning: 'fa-exclamation-triangle',
            info: 'fa-info-circle'
        };
        
        notification.className = `notification border-l-4 p-4 rounded shadow-md ${colors[type] || colors.info}`;
        notification.innerHTML = `
            <div class="flex items-center">
                <i class="fas ${icons[type] || icons.info} mr-2"></i>
                <span>${message}</span>
                <button class="ml-auto text-gray-500 hover:text-gray-700" onclick="this.parentElement.parentElement.remove()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;
        
        container.appendChild(notification);
        
        // Auto-remove después de 5 segundos
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 5000);
    }
}

// Hacer disponible globalmente para eventos HTML
window.handleDrop = function(event) {
    if (window.kanbanApp) {
        window.kanbanApp.handleDrop(event);
    }
};

window.handleDragOver = function(event) {
    if (window.kanbanApp) {
        window.kanbanApp.handleDragOver(event);
    }
};

// Inicializar aplicación cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', () => {
    window.kanbanApp = new KanbanApp();
});

// Manejo de errores globales
window.addEventListener('error', (event) => {
    console.error('Error global:', event.error);
    if (window.kanbanApp) {
        window.kanbanApp.showNotification('Se produjo un error inesperado', 'error');
    }
});

// Manejo de promesas rechazadas
window.addEventListener('unhandledrejection', (event) => {
    console.error('Promesa rechazada:', event.reason);
    if (window.kanbanApp) {
        window.kanbanApp.showNotification('Error en operación asíncrona', 'error');
    }
});

console.log('🎯 Kanban IA Desktop - Frontend cargado correctamente');/**
 * Kanban IA Desktop - Frontend JavaScript
 * Maneja la interfaz de usuario y comunicación con el backend
 */

class KanbanApp {
    constructor() {
        this.tasks = [];
        this.currentEditingTask = null;
        this.backendUrl = 'http://localhost:8000';
        this.isBackendConnected = false;
        
        this.init();
    }
    
    async init() {
        console.log('🚀 Inicializando Kanban IA Desktop...');
        
        this.setupEventListeners();
        await this.checkBackendConnection();
        await this.loadTasks();
        
        console.log('✅ Aplicación inicializada');
    }
    
    setupEventListeners() {
        // Botones principales
        document.getElementById('addTaskBtn').addEventListener('click', () => this.openTaskModal());
        document.getElementById('retroBtn').addEventListener('click', () => this.openRetroModal());
        
        // Modal de tarea
        document.getElementById('closeModal').addEventListener('click', () => this.closeTaskModal());
        document.getElementById('cancelTask').addEventListener('click', () => this.closeTaskModal());
        document.getElementById('taskForm').addEventListener('submit', (e) => this.saveTask(e));
        
        // Modal de retrospectiva
        document.getElementById('closeRetroModal').addEventListener('click', () => this.closeRetroModal());
        document.getElementById('generateRetroBtn').addEventListener('click', () => this.generateRetrospective());
        document.getElementById('exportRetroBtn').addEventListener('click', () => this.exportRetrospective());
        
        // Búsqueda
        document.getElementById('searchInput').addEventListener('input', (e) => this.handleSearch(e));
        document.getElementById('closeSearchModal').addEventListener('click', () => this.closeSearchModal());
        
        // Cerrar modales con ESC
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeTaskModal();
                this.closeRetroModal();
                this.closeSearchModal();
            }
        });
        
        // Drag and drop setup
        this.setupDragAndDrop();
    }
    
    async checkBackendConnection() {
        try {
            const response = await this.apiRequest('/health', 'GET');
            this.isBackendConnected = true;
            this.updateConnectionStatus('Conectado', 'green');
            console.log('✅ Backend conectado:', response);
        } catch (error) {
            this.isBackendConnected = false;
            this.updateConnectionStatus('Desconectado', 'red');
            console.error('❌ Error conectando al backend:', error);
            
            // Intentar iniciar el backend si estamos en Tauri
            if (window.tauriInvoke) {
                try {
                    await window.tauriInvoke('start_backend');
                    // Esperar un poco y reintentar
                    setTimeout(() => this.checkBackendConnection(), 2000);
                } catch (tauri_error) {
                    console.error('Error iniciando backend desde Tauri:', tauri_error);
                }
            }
        }
    }
    
    updateConnectionStatus(text, color) {
        const statusEl = document.getElementById('connectionStatus');
        statusEl.textContent = text;
        statusEl.className = `ml-4 px-2 py-1 text-xs rounded-full bg-${color}-100 text-${color}-600`;
    }
    
    async apiRequest(endpoint, method = 'GET', data = null) {
        // Si estamos en Tauri, usar el comando personalizado
        if (window.tauriInvoke) {
            try {
                return await window.tauriInvoke('api_request', {
                    endpoint: endpoint,
                    method: method,
                    body: data
                });
            } catch (error) {
                throw new Error(`API Error: ${error}`);
            }
        }
        
        // Fallback a fetch directo
        const options = {
            method: method,
            headers: {
                'Content-Type': 'application/json',
            },
        };
        
        if (data && method !== 'GET') {
            options.body = JSON.stringify(data);
        }
        
        const response = await fetch(`${this.backendUrl}${endpoint}`, options);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    }
    
    async loadTasks() {
        try {
            this.showLoading(true);
            const tasks = await this.apiRequest('/api/tasks');
            this.tasks = tasks;
            this.renderTasks();
            this.updateStats();
            console.log(`📋 Cargadas ${tasks.length} tareas`);
        } catch (error) {
            console.error('Error cargando tareas:', error);
            this.showNotification('Error cargando tareas', 'error');
        } finally {
            this.showLoading(false);
        }
    }
    
    renderTasks() {
        // Limpiar columnas
        document.getElementById('todoColumn').innerHTML = '';
        document.getElementById('doingColumn').innerHTML = '';
        document.getElementById('doneColumn').innerHTML = '';
        
        // Agrupar tareas por estado
        const tasksByStatus = {
            todo: this.tasks.filter(task => task.status === 'todo'),
            doing: this.tasks.filter(task => task.status === 'doing'),
            done: this.tasks.filter(task => task.status === 'done')
        };
        
        // Renderizar cada grupo
        Object.keys(tasksByStatus).forEach(status => {
            const column = document.getElementById(`${status}Column`);
            tasksByStatus[status].forEach(task => {
                const taskElement = this.createTaskElement(task);
                column.appendChild(taskElement);
            });
        });
        
        // Actualizar contadores
        document.getElementById('todoCount').textContent = tasksByStatus.todo.length;
        document.getElementById('doingCount').textContent = tasksByStatus.doing.length;
        document.getElementById('doneCount').textContent = tasksByStatus.done.length;
    }
    
    createTaskElement(task) {
        const taskDiv = document.createElement('div');
        taskDiv.className = `task-card bg-white border border-gray-200 rounded-lg p-4 shadow-sm priority-${task.priority}`;
        taskDiv.draggable = true;
        taskDiv.dataset.taskId = task.id;
        
        // Preparar tags
        const tagsHtml = task.tags && task.tags.length > 0 
            ? task.tags.map(tag => `<span class="inline-block bg-gray-100 text-gray-700 px-2 py-1 rounded-full text-xs mr-1 mb-1">${tag}</span>`).join('')
            : '';
        
        // Icono de prioridad
        const priorityIcons = {
            high: '<i class="fas fa-exclamation-circle text-red-500"></i>',
            medium: '<i class="fas fa-minus-circle text-yellow-500"></i>',
            low: '<i class="fas fa-arrow-down text-green-500"></i>'
        };
        
        taskDiv.innerHTML = `
            <div class="flex justify-between items-start mb-2">
                <h3 class="text-sm font-medium text-gray-900 flex-1 mr-2">${task.title}</h3>
                <div class="flex items-center space-x-1">
                    ${priorityIcons[task.priority]}
                    <button class="text-gray-400 hover:text-gray-600 text-xs" onclick="kanbanApp.editTask(${task.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="text-gray-400 hover:text-red-600 text-xs" onclick="kanbanApp.deleteTask(${task.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
            
            ${task.description ? `<p class="text-xs text-gray-600 mb-2">${task.description}</p>` : ''}
            
            ${tagsHtml ? `<div class="mb-2">${tagsHtml}</div>` : ''}
            
            <div class="flex justify-between items-center text-xs text-gray-500">
                <span class="capitalize">${task.priority}</span>
                ${task.created_at ? `<span>${new Date(task.created_at).toLocaleDateString()}</span>` : ''}
            </div>
        `;
        
        // Eventos de drag and drop
        taskDiv.addEventListener('dragstart', (e) => this.handleDragStart(e));
        taskDiv.addEventListener('dragend', (e) => this.handleDragEnd(e));
        
        return taskDiv;
    }
    
    setupDragAndDrop() {
        const columns = ['todoColumn', 'doingColumn', 'doneColumn'];
        
        columns.forEach(columnId => {
            const column = document.getElementById(columnId);
            column.addEventListener('dragover', (e) => this.handleDragOver(e));
            column.addEventListener('drop', (e) => this.handleDrop(e));
        });
    }
    
    handleDragStart(e) {
        e.dataTransfer.setData('text/plain', e.target.dataset.taskId);
        e.target.classList.add('dragging');
    }
    
    handleDragEnd(e) {
        e.target.classList.remove('dragging');
    }
    
    handleDragOver(e) {
        e.preventDefault();
        e.dataTransfer.dropEffect = 'move';
    }
    
    async handleDrop(e) {
        e.preventDefault();
        
        const taskId = parseInt(e.dataTransfer.getData('text/plain'));
        const newStatus = e.currentTarget.dataset.status;
        
        if (!taskId || !newStatus) return;
        
        try {
            await this.updateTaskStatus(taskId, newStatus);
        } catch (error) {
            console.error('Error actualizando estado de tarea:', error);
            this.showNotification('Error actualizando tarea', 'error');
        }
    }
    
    async updateTaskStatus(taskId, newStatus) {
        const task = this.tasks.find(t => t.id === taskId);
        if (!task || task.status === newStatus) return;
        
        try {
            const updatedTask = await this.apiRequest(`/api/tasks/${taskId}`, 'PUT', {
                status: newStatus
            });
            
            // Actualizar en memoria
            const index = this.tasks.findIndex(t => t.id === taskId);
            if (index !== -1) {
                this.tasks[index] = updatedTask;
            }
            
            this.renderTasks();
            this.updateStats();
            this.showNotification(`Tarea movida a ${this.getStatusLabel(newStatus)}`, 'success');
        } catch (error) {
            throw error;
        }
    }
    
    getStatusLabel(status) {
        const labels = {
            todo: 'Por Hacer',
            doing: 'En Progreso', 
            done: 'Completado'
        };
        return labels[status] || status;
    }
    
    updateStats() {
        const stats = {
            total: this.tasks.length,
            todo: this.tasks.filter(t => t.status === 'todo').length,
            doing: this.tasks.filter(t => t.status === 'doing').length,
            done: this.tasks.filter(t => t.status === 'done').length
        };
        
        document.getElementById('totalTasks').textContent = stats.total;
        document.getElementById('pendingTasks').textContent = stats.todo;
        document.getElementById('inProgressTasks').textContent = stats.doing;
        document.getElementById('completedTasks').textContent = stats.done;
    }
    
    // === MODAL DE TAREAS ===
    
    openTaskModal(task = null) {
        this.currentEditingTask = task;
        const modal = document.getElementById('taskModal');
        const modalTitle = document.getElementById('modalTitle');
        
        if (task) {
            modalTitle.textContent = 'Editar Tarea';
            this.populateTaskForm(task);
        } else {
            modalTitle.textContent = 'Nueva Tarea';
            this.clearTaskForm();
        }
        
        modal.classList.remove('hidden');
        document.getElementById('taskTitle').focus();
    }
    
    closeTaskModal() {
        document.getElementById('taskModal').classList.add('hidden');
        this.currentEditingTask = null;
        this.clearTaskForm();
    }
    
    populateTaskForm(task) {
        document.getElementById('taskTitle').value = task.title || '';
        document.getElementById('taskDescription').value = task.description || '';
        document.getElementById('taskPriority').value = task.priority || 'medium';
        document.getElementById('taskStatus').value = task.status || 'todo';
        document.getElementById('taskTags').value = task.tags ? task.tags.join(', ') : '';
    }
    
    clearTaskForm() {
        document.getElementById('taskTitle').value = '';
        document.getElementById('taskDescription').value = '';
        document.getElementById('taskPriority').value = 'medium';
        document.getElementById('taskStatus').value = 'todo';
        document.getElementById('taskTags').value = '';
    }
    
    async saveTask(e) {
        e.preventDefault();
        
        const formData = {
            title: document.getElementById('taskTitle').value.trim(),
            description: document.getElementById('taskDescription').value.trim(),
            priority: document.getElementById('taskPriority').value,
            status: document.getElementById('taskStatus').value,
            tags: document.getElementById('taskTags').value
                .split(',')
                .map(tag => tag.trim())
                .filter(tag => tag.length > 0)
        };
        
        if (!formData.title) {
            this.showNotification('El título es requerido', 'error');
            return;
        }
        
        try {
            this.showLoading(true);
            
            let savedTask;
            if (this.currentEditingTask) {
                // Actualizar tarea existente
                savedTask = await this.apiRequest(`/api/tasks/${this.currentEditingTask.id}`, 'PUT', formData);
                
                // Actualizar en memoria
                const index = this.tasks.findIndex(t => t.id === this.currentEditingTask.id);
                if (index !== -1) {
                    this.tasks[index] = savedTask;
                }
                
                this.showNotification('Tarea actualizada correctamente', 'success');
            } else {
                // Crear nueva tarea
                savedTask = await this.apiRequest('/api/tasks', 'POST', formData);
                this.tasks.push(savedTask);
                this.showNotification('Tarea creada correctamente', 'success');
            }
            
            this.renderTasks();
            this.updateStats();
            this.closeTaskModal();
            
        } catch (error) {
            console.error('Error guardando tarea:', error);
            this.showNotification('Error guardando tarea', 'error');
        } finally {
            this.showLoading(false);
        }
    }
    
    async editTask(taskId) {
        const task = this.tasks.find(t => t.id === taskId);
        if (task) {
            this.openTaskModal(task);
        }
    }
    
    async deleteTask(taskId) {
        if (!confirm('¿Estás seguro de que quieres eliminar esta tarea?')) {
            return;
        }
        
        try {
            this.showLoading(true);
            
            await this.apiRequest(`/api/tasks/${taskId}`, 'DELETE');
            
            // Eliminar de memoria
            this.tasks = this.tasks.filter(t => t.id !== taskId);
            
            this.renderTasks();
            this.updateStats();
            this.showNotification('Tarea eliminada correctamente', 'success');
            
        } catch (error) {
            console.error('Error eliminando tarea:', error);
            this.showNotification('Error eliminando tarea', 'error');
        } finally {
            this.showLoading(false);
        }
    }
    
    // === BÚSQUEDA ===
    
    async handleSearch(e) {
        const query = e.target.value.trim();
        
        if (query.length < 2) {
            this.closeSearchModal();
            return;
        }
        
        try {
            const response = await this.apiRequest('/api/search', 'POST', {
                query: query,
                limit: 10
            });
            
            this.displaySearchResults(response.results);
            
        } catch (error) {
            console.error('Error en búsqueda:', error);
            // Fallback a búsqueda local
            this.performLocalSearch(query);
        }
    }
    
    performLocalSearch(query) {
        const results = this.tasks.filter(task =>
            task.title.toLowerCase().includes(query.toLowerCase()) ||
            task.description.toLowerCase().includes(query.toLowerCase()) ||
            (task.tags && task.tags.some(tag => tag.toLowerCase().includes(query.toLowerCase())))
        ).map(task => ({
            task_id: task.id,
            title: task.title,
            description: task.description,
            tags: task.tags,
            similarity_score: 1.0
        }));
        
        this.displaySearchResults(results);
    }
    
    displaySearchResults(results) {
        const modal = document.getElementById('searchModal');
        const container = document.getElementById('searchResults');
        
        if (results.length === 0) {
            container.innerHTML = '<p class="text-gray-500 text-center py-4">No se encontraron resultados</p>';
        } else {
            container.innerHTML = results.map(result => `
                <div class="border border-gray-200 rounded-lg p-3 hover:bg-gray-50 cursor-pointer" onclick="kanbanApp.selectSearchResult(${result.task_id})">
                    <div class="flex justify-between items-start">
                        <h4 class="font-medium text-gray-900">${result.title}</h4>
                        ${result.similarity_score ? `<span class="text-xs text-gray-500">${Math.round(result.similarity_score * 100)}%</span>` : ''}
                    </div>
                    ${result.description ? `<p class="text-sm text-gray-600 mt-1">${result.description}</p>` : ''}
                    ${result.tags && result.tags.length > 0 ? `
                        <div class="mt-2">
                            ${result.tags.map(tag => `<span class="inline-block bg-gray-100 text-gray-700 px-2 py-1 rounded-full text-xs mr-1">${tag}</span>`).join('')}
                        </div>
                    ` : ''}
                </div>
            `).join('');
        }
        
        modal.classList.remove('hidden');
    }
    
    selectSearchResult(taskId) {
        this.closeSearchModal();
        this.editTask(taskId);
    }
    
    closeSearchModal() {
        document.getElementById('searchModal').classList.add('hidden');
        document.getElementById('searchInput').value = '';
    }
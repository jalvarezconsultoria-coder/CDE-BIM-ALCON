/**
 * CDE-BIM Dashboard
 * Lógica principal del dashboard
 */

document.addEventListener('DOMContentLoaded', () => {
    // Verify authentication
    const token = localStorage.getItem('cde_token');
    if (!token) {
        window.location.href = '/';
        return;
    }

    // Initialize dashboard
    initDashboard();
});

// Global state
let currentUser = null;
let projects = [];
let documents = [];

// Initialize
async function initDashboard() {
    try {
        // Load user info
        await loadUserInfo();
        
        // Setup navigation
        setupNavigation();
        
        // Setup modals
        setupModals();
        
        // Setup upload
        setupUpload();
        
        // Load initial data
        await loadOverviewData();
        
    } catch (error) {
        console.error('Init error:', error);
        showToast('Error al cargar el dashboard', 'error');
    }
}

// Load user info
async function loadUserInfo() {
    try {
        const userData = localStorage.getItem('cde_user');
        if (userData) {
            currentUser = JSON.parse(userData);
        } else {
            const result = await api.getCurrentUser();
            currentUser = result;
            localStorage.setItem('cde_user', JSON.stringify(currentUser));
        }
        
        // Update UI
        document.getElementById('user-name').textContent = currentUser.full_name;
        document.getElementById('user-role').textContent = currentUser.role;
        
        // Show admin section if coordinator
        if (currentUser.role === 'coordinador') {
            document.getElementById('admin-section').style.display = 'block';
        }
        
    } catch (error) {
        console.error('Error loading user:', error);
        // Redirect to login
        localStorage.removeItem('cde_token');
        localStorage.removeItem('cde_user');
        window.location.href = '/';
    }
}

// Navigation
function setupNavigation() {
    const navItems = document.querySelectorAll('.nav-item[data-section]');
    
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const section = item.dataset.section;
            navigateTo(section);
        });
    });
    
    // Logout
    document.getElementById('btn-logout').addEventListener('click', () => {
        localStorage.removeItem('cde_token');
        localStorage.removeItem('cde_user');
        window.location.href = '/';
    });
    
    // Mobile menu
    document.getElementById('btn-menu').addEventListener('click', () => {
        document.getElementById('sidebar').classList.toggle('active');
    });
    
    // Quick upload button
    document.getElementById('btn-quick-upload').addEventListener('click', () => {
        navigateTo('upload');
    });
}

function navigateTo(section) {
    // Update nav
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
        if (item.dataset.section === section) {
            item.classList.add('active');
        }
    });
    
    // Update title
    const titles = {
        'overview': 'Resumen',
        'projects': 'Proyectos',
        'documents': 'Documentos',
        'upload': 'Subir Archivo',
        'reviews': 'Revisiones',
        'users': 'Usuarios',
        'settings': 'Configuración'
    };
    document.getElementById('page-title').textContent = titles[section] || section;
    
    // Show section
    document.querySelectorAll('.content-section').forEach(sec => {
        sec.classList.add('hidden');
    });
    document.getElementById(`section-${section}`).classList.remove('hidden');
    
    // Load section data
    loadSectionData(section);
    
    // Close mobile sidebar
    document.getElementById('sidebar').classList.remove('active');
}

async function loadSectionData(section) {
    switch(section) {
        case 'overview':
            await loadOverviewData();
            break;
        case 'projects':
            await loadProjects();
            break;
        case 'documents':
            await loadDocuments();
            break;
        case 'upload':
            await loadUploadData();
            break;
        case 'reviews':
            await loadReviews();
            break;
        case 'users':
            await loadUsers();
            break;
        case 'settings':
            await loadSettings();
            break;
    }
}

// Overview
async function loadOverviewData() {
    try {
        // Load projects
        const projectsResult = await api.getProjects();
        projects = projectsResult.projects || [];
        
        // Load documents
        const docsResult = await api.getDocuments();
        documents = docsResult.documents || [];
        
        // Update stats
        document.getElementById('stat-projects').textContent = projects.length;
        document.getElementById('stat-documents').textContent = documents.length;
        
        const pendingDocs = documents.filter(d => d.state === 'S0').length;
        const publishedDocs = documents.filter(d => d.state && d.state.startsWith('A')).length;
        
        document.getElementById('stat-pending').textContent = pendingDocs;
        document.getElementById('stat-published').textContent = publishedDocs;
        
        // Load pending reviews count for badge
        if (currentUser.role === 'coordinador') {
            try {
                const reviewsResult = await api.getPendingReviews();
                const pendingCount = (reviewsResult.requests || []).length;
                const badge = document.getElementById('pending-badge');
                if (pendingCount > 0) {
                    badge.textContent = pendingCount;
                    badge.style.display = 'inline';
                } else {
                    badge.style.display = 'none';
                }
            } catch (e) {}
        }
        
    } catch (error) {
        console.error('Error loading overview:', error);
    }
}

// Projects
async function loadProjects() {
    try {
        const result = await api.getProjects();
        projects = result.projects || [];
        
        const grid = document.getElementById('projects-grid');
        
        if (projects.length === 0) {
            grid.innerHTML = '<p class="empty-state">No hay proyectos creados</p>';
            return;
        }
        
        grid.innerHTML = projects.map(project => `
            <div class="project-card">
                <div class="project-card-header">
                    <div class="project-cui">CUI: ${project.cui}</div>
                    <div class="project-name">${project.name}</div>
                </div>
                <div class="project-card-body">
                    <p class="project-description">${project.description || 'Sin descripción'}</p>
                    <p class="project-meta">Creado por: ${project.creator_name || 'N/A'}</p>
                </div>
            </div>
        `).join('');
        
    } catch (error) {
        console.error('Error loading projects:', error);
        showToast('Error al cargar proyectos', 'error');
    }
}

// New Project
document.getElementById('btn-new-project')?.addEventListener('click', () => {
    if (currentUser.role !== 'coordinador') {
        showToast('Solo los coordinadores pueden crear proyectos', 'error');
        return;
    }
    openModal('modal-new-project');
});

document.getElementById('form-new-project')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const data = {
        cui: formData.get('cui'),
        name: formData.get('name'),
        description: formData.get('description')
    };
    
    try {
        await api.createProject(data);
        showToast('Proyecto creado exitosamente', 'success');
        closeModal('modal-new-project');
        e.target.reset();
        await loadProjects();
    } catch (error) {
        showToast(error.message, 'error');
    }
});

// Documents
async function loadDocuments() {
    try {
        // Update project filter
        const projectFilter = document.getElementById('filter-project');
        if (projects.length === 0) {
            const result = await api.getProjects();
            projects = result.projects || [];
        }
        
        projectFilter.innerHTML = '<option value="">Todos los proyectos</option>' +
            projects.map(p => `<option value="${p.id}">${p.cui} - ${p.name}</option>`).join('');
        
        // Load documents
        const projectId = document.getElementById('filter-project').value || null;
        const folder = document.getElementById('filter-folder').value || null;
        
        const result = await api.getDocuments(projectId, folder);
        documents = result.documents || [];
        
        const tbody = document.getElementById('documents-tbody');
        
        if (documents.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No hay documentos</td></tr>';
            return;
        }
        
        tbody.innerHTML = documents.map(doc => `
            <tr>
                <td>
                    <div style="display: flex; align-items: center; gap: 8px;">
                        <span>📄</span>
                        <span title="${doc.filename}">${truncateFilename(doc.filename)}</span>
                    </div>
                </td>
                <td>${doc.project_cui || 'N/A'}</td>
                <td>${doc.folder}</td>
                <td><span class="state-badge ${doc.state?.toLowerCase()}">${doc.state}</span></td>
                <td>${doc.uploader_name || 'N/A'}</td>
                <td>${formatDate(doc.created_at)}</td>
                <td>
                    <button class="btn btn-secondary" onclick="downloadDocument(${doc.id})" title="Descargar">
                        ⬇️
                    </button>
                    ${currentUser.role === 'modelador' && doc.state === 'S0' ? `
                        <button class="btn btn-secondary" onclick="requestDocumentReview(${doc.id})" title="Solicitar revisión">
                            📤
                        </button>
                    ` : ''}
                </td>
            </tr>
        `).join('');
        
    } catch (error) {
        console.error('Error loading documents:', error);
        showToast('Error al cargar documentos', 'error');
    }
}

// Document filters
document.getElementById('filter-project')?.addEventListener('change', loadDocuments);
document.getElementById('filter-folder')?.addEventListener('change', loadDocuments);

// Download document
async function downloadDocument(id) {
    try {
        window.open(`/api/documents/${id}/download`, '_blank');
    } catch (error) {
        showToast('Error al descargar documento', 'error');
    }
}

// Request review
async function requestDocumentReview(id) {
    const targetState = prompt('Ingrese el estado de destino (ej: S1, S2, S3, S4, S5):');
    if (!targetState) return;
    
    const comment = prompt('Comentario (opcional):');
    
    try {
        await api.requestReview(id, targetState, comment);
        showToast('Solicitud de revisión enviada', 'success');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// Upload
let selectedFile = null;
let validationResult = null;

async function loadUploadData() {
    // Load projects for select
    if (projects.length === 0) {
        const result = await api.getProjects();
        projects = result.projects || [];
    }
    
    const select = document.getElementById('upload-project');
    select.innerHTML = '<option value="">Seleccionar proyecto...</option>' +
        projects.map(p => `<option value="${p.id}">${p.cui} - ${p.name}</option>`).join('');
}

function setupUpload() {
    const uploadZone = document.getElementById('upload-zone');
    const fileInput = document.getElementById('upload-file');
    const filePreview = document.getElementById('file-preview');
    const btnRemove = document.getElementById('btn-remove-file');
    const btnUpload = document.getElementById('btn-upload');
    const uploadForm = document.getElementById('form-upload');
    
    // Click to select
    uploadZone.addEventListener('click', () => fileInput.click());
    
    // Drag and drop
    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('dragover');
    });
    
    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('dragover');
    });
    
    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });
    
    // File input change
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });
    
    // Remove file
    btnRemove.addEventListener('click', () => {
        selectedFile = null;
        validationResult = null;
        fileInput.value = '';
        filePreview.classList.add('hidden');
        uploadZone.style.display = 'block';
        btnUpload.disabled = true;
    });
    
    // Submit
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const projectId = document.getElementById('upload-project').value;
        
        if (!projectId) {
            showToast('Seleccione un proyecto', 'error');
            return;
        }
        
        if (!selectedFile || !validationResult?.is_valid) {
            showToast('Seleccione un archivo válido', 'error');
            return;
        }
        
        btnUpload.disabled = true;
        btnUpload.textContent = 'Subiendo...';
        
        try {
            await api.uploadDocument(selectedFile, projectId);
            showToast('Documento subido exitosamente', 'success');
            
            // Reset form
            selectedFile = null;
            validationResult = null;
            fileInput.value = '';
            filePreview.classList.add('hidden');
            uploadZone.style.display = 'block';
            
        } catch (error) {
            showToast(error.message, 'error');
        } finally {
            btnUpload.disabled = false;
            btnUpload.textContent = 'Subir Archivo';
        }
    });
}

async function handleFileSelect(file) {
    selectedFile = file;
    
    // Show preview
    document.getElementById('upload-zone').style.display = 'none';
    document.getElementById('file-preview').classList.remove('hidden');
    document.getElementById('preview-filename').textContent = file.name;
    document.getElementById('preview-filesize').textContent = formatFileSize(file.size);
    
    // Validate nomenclature
    const statusEl = document.getElementById('validation-status');
    const detailsEl = document.getElementById('validation-details');
    const fieldsEl = document.getElementById('nomenclature-fields');
    
    statusEl.textContent = 'Validando nomenclatura...';
    statusEl.className = 'validation-status';
    detailsEl.classList.add('hidden');
    
    try {
        validationResult = await api.validateDocumentName(file.name);
        
        if (validationResult.is_valid) {
            statusEl.innerHTML = '✓ Nomenclatura válida';
            statusEl.className = 'validation-status valid';
            
            // Show fields
            const fields = validationResult.fields;
            fieldsEl.innerHTML = `
                <tr><td>Proyecto</td><td>${fields.proyecto}</td></tr>
                <tr><td>Creador</td><td>${fields.creador}</td></tr>
                <tr><td>Volumen/Sistema</td><td>${fields.volumen}</td></tr>
                <tr><td>Nivel</td><td>${fields.nivel}</td></tr>
                <tr><td>Tipo de Documento</td><td>${fields.tipo_doc}</td></tr>
                <tr><td>Disciplina</td><td>${fields.disciplina}</td></tr>
                <tr><td>Número</td><td>${fields.numero}</td></tr>
                <tr><td>Descripción</td><td>${fields.descripcion}</td></tr>
                <tr><td>Estado</td><td>${fields.estado}</td></tr>
                <tr><td>Revisión</td><td>${fields.revision}</td></tr>
            `;
            detailsEl.classList.remove('hidden');
            
            // Enable upload
            document.getElementById('btn-upload').disabled = false;
            
        } else {
            statusEl.innerHTML = `✕ ${validationResult.error_message}`;
            statusEl.className = 'validation-status invalid';
            document.getElementById('btn-upload').disabled = true;
        }
        
    } catch (error) {
        statusEl.innerHTML = '✕ Error al validar';
        statusEl.className = 'validation-status invalid';
        document.getElementById('btn-upload').disabled = true;
    }
}

// Reviews
async function loadReviews() {
    if (currentUser.role !== 'coordinador') {
        document.getElementById('reviews-list').innerHTML = 
            '<p class="empty-state">Solo los coordinadores pueden ver las revisiones pendientes</p>';
        return;
    }
    
    try {
        const result = await api.getPendingReviews();
        const reviews = result.requests || [];
        
        const listEl = document.getElementById('reviews-list');
        
        if (reviews.length === 0) {
            listEl.innerHTML = '<p class="empty-state">No hay solicitudes pendientes</p>';
            return;
        }
        
        listEl.innerHTML = reviews.map(review => `
            <div class="review-card">
                <div class="review-card-header">
                    <span class="state-badge ${review.current_state?.toLowerCase()}">${review.current_state}</span>
                    <span>→</span>
                    <span class="state-badge ${review.target_state?.toLowerCase()}">${review.target_state}</span>
                </div>
                <div class="review-card-body">
                    <div class="review-filename">${review.filename}</div>
                    <div class="review-meta">
                        Solicitado por: ${review.requester_name}<br>
                        ${review.comment ? `Comentario: ${review.comment}` : ''}
                    </div>
                    <div class="review-actions">
                        <button class="btn btn-primary" onclick="approveReview(${review.id})">
                            ✓ Aprobar
                        </button>
                        <button class="btn btn-secondary" onclick="rejectReview(${review.id})">
                            ✕ Rechazar
                        </button>
                    </div>
                </div>
            </div>
        `).join('');
        
    } catch (error) {
        console.error('Error loading reviews:', error);
        showToast('Error al cargar revisiones', 'error');
    }
}

async function approveReview(id) {
    const comment = prompt('Comentario de aprobación (opcional):');
    
    try {
        await api.respondReview(id, true, comment);
        showToast('Solicitud aprobada', 'success');
        await loadReviews();
        await loadOverviewData();
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function rejectReview(id) {
    const comment = prompt('Motivo del rechazo:');
    if (!comment) {
        showToast('Debe indicar un motivo', 'error');
        return;
    }
    
    try {
        await api.respondReview(id, false, comment);
        showToast('Solicitud rechazada', 'success');
        await loadReviews();
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// Users
async function loadUsers() {
    if (currentUser.role !== 'coordinador') {
        return;
    }
    
    try {
        const result = await api.getUsers();
        const users = result.users || [];
        
        const tbody = document.getElementById('users-tbody');
        
        if (users.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No hay usuarios</td></tr>';
            return;
        }
        
        tbody.innerHTML = users.map(user => `
            <tr>
                <td>${user.full_name}</td>
                <td>${user.email}</td>
                <td>${user.username}</td>
                <td><span style="text-transform: capitalize;">${user.role}</span></td>
                <td>${user.is_active ? '✓ Activo' : '✕ Inactivo'}</td>
                <td>${formatDate(user.created_at)}</td>
            </tr>
        `).join('');
        
    } catch (error) {
        console.error('Error loading users:', error);
    }
}

// New User
document.getElementById('btn-new-user')?.addEventListener('click', () => {
    openModal('modal-new-user');
});

document.getElementById('form-new-user')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const data = {
        full_name: formData.get('full_name'),
        email: formData.get('email'),
        username: formData.get('username'),
        password: formData.get('password'),
        role: formData.get('role')
    };
    
    try {
        await api.createUser(data);
        showToast('Usuario creado exitosamente', 'success');
        closeModal('modal-new-user');
        e.target.reset();
        await loadUsers();
    } catch (error) {
        showToast(error.message, 'error');
    }
});

// Settings
async function loadSettings() {
    try {
        const health = await api.getHealthCheck();
        const statusEl = document.getElementById('connection-status');
        
        if (health.dropbox_connected) {
            statusEl.innerHTML = 'Dropbox: Conectado';
            statusEl.className = 'connection-status connected';
        } else {
            statusEl.innerHTML = 'Dropbox: No conectado';
            statusEl.className = 'connection-status disconnected';
        }
        
    } catch (error) {
        console.error('Error loading settings:', error);
    }
}

// Modals
function setupModals() {
    // Close buttons
    document.querySelectorAll('.modal-close, [data-modal]').forEach(btn => {
        btn.addEventListener('click', (e) => {
            if (e.target.hasAttribute('data-modal')) {
                closeModal(e.target.dataset.modal);
            }
        });
    });
    
    // Close on backdrop click
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeModal(modal.id);
            }
        });
    });
}

function openModal(id) {
    document.getElementById(id).classList.add('active');
}

function closeModal(id) {
    document.getElementById(id).classList.remove('active');
}

// Toast notifications
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, 4000);
}

// Utilities
function formatDate(dateString) {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    return date.toLocaleDateString('es-PE', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function truncateFilename(filename, maxLength = 40) {
    if (!filename || filename.length <= maxLength) return filename;
    const ext = filename.split('.').pop();
    const name = filename.slice(0, -(ext.length + 1));
    const truncated = name.slice(0, maxLength - ext.length - 4) + '...';
    return truncated + '.' + ext;
}

/**
 * CDE-BIM API Client
 * Wrapper para llamadas al backend
 */

class APIClient {
    constructor() {
        this.baseUrl = '';
        this.token = localStorage.getItem('cde_token');
    }

    getHeaders() {
        const headers = {
            'Content-Type': 'application/json'
        };
        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }
        return headers;
    }

    async request(method, endpoint, data = null) {
        const config = {
            method,
            headers: this.getHeaders()
        };

        if (data && method !== 'GET') {
            config.body = JSON.stringify(data);
        }

        try {
            const response = await fetch(`${this.baseUrl}${endpoint}`, config);
            
            // Check for unauthorized
            if (response.status === 401) {
                localStorage.removeItem('cde_token');
                localStorage.removeItem('cde_user');
                window.location.href = '/';
                return null;
            }

            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.detail || 'Error en la solicitud');
            }

            return result;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    async uploadFile(endpoint, formData) {
        const headers = {};
        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }

        try {
            const response = await fetch(`${this.baseUrl}${endpoint}`, {
                method: 'POST',
                headers,
                body: formData
            });

            if (response.status === 401) {
                localStorage.removeItem('cde_token');
                localStorage.removeItem('cde_user');
                window.location.href = '/';
                return null;
            }

            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.detail || 'Error al subir archivo');
            }

            return result;
        } catch (error) {
            console.error('Upload Error:', error);
            throw error;
        }
    }

    // Auth
    async getCurrentUser() {
        return this.request('GET', '/api/auth/me');
    }

    // Projects
    async getProjects() {
        return this.request('GET', '/api/projects');
    }

    async getProject(id) {
        return this.request('GET', `/api/projects/${id}`);
    }

    async createProject(data) {
        return this.request('POST', '/api/projects', data);
    }

    // Documents
    async getDocuments(projectId = null, folder = null) {
        let query = [];
        if (projectId) query.push(`project_id=${projectId}`);
        if (folder) query.push(`folder=${encodeURIComponent(folder)}`);
        const queryString = query.length > 0 ? `?${query.join('&')}` : '';
        return this.request('GET', `/api/documents${queryString}`);
    }

    async getDocument(id) {
        return this.request('GET', `/api/documents/${id}`);
    }

    async validateDocumentName(filename) {
        const formData = new FormData();
        formData.append('filename', filename);
        
        const headers = {};
        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }

        const response = await fetch('/api/documents/validate-name', {
            method: 'POST',
            headers,
            body: formData
        });
        return response.json();
    }

    async uploadDocument(file, projectId) {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('project_id', projectId);
        return this.uploadFile('/api/documents/upload', formData);
    }

    // Reviews
    async getPendingReviews() {
        return this.request('GET', '/api/reviews/pending');
    }

    async requestReview(documentId, targetState, comment = null) {
        return this.request('POST', '/api/reviews/request', {
            document_id: documentId,
            target_state: targetState,
            comment
        });
    }

    async respondReview(requestId, approved, comment = null) {
        return this.request('POST', '/api/reviews/respond', {
            request_id: requestId,
            approved,
            comment
        });
    }

    // Users
    async getUsers() {
        return this.request('GET', '/api/users');
    }

    async createUser(data) {
        return this.request('POST', '/api/auth/register', data);
    }

    // Utilities
    async getNomenclatureOptions() {
        return this.request('GET', '/api/nomenclature/options');
    }

    async getHealthCheck() {
        return this.request('GET', '/api/health');
    }
}

// Global instance
const api = new APIClient();

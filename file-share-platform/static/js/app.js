// File Share Platform - Main JavaScript

const API_BASE = '/api/v1';

// Token Management
const TokenManager = {
    getToken() {
        return localStorage.getItem('access_token');
    },

    setToken(token) {
        localStorage.setItem('access_token', token);
    },

    getRefreshToken() {
        return localStorage.getItem('refresh_token');
    },

    setRefreshToken(token) {
        localStorage.setItem('refresh_token', token);
    },

    clearTokens() {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
    },

    isLoggedIn() {
        return !!this.getToken();
    }
};

// API Client
class APIClient {
    async request(url, options = {}) {
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };

        const token = TokenManager.getToken();
        if (token && !options.skipAuth) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        try {
            const response = await fetch(`${API_BASE}${url}`, {
                ...options,
                headers
            });

            if (response.status === 401 && !options.skipAuth) {
                // Token expired, try refresh
                await this.refreshToken();
                return this.request(url, options);
            }

            if (!response.ok) {
                const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
                throw new Error(error.detail || 'Request failed');
            }

            return response;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    async refreshToken() {
        const refreshToken = TokenManager.getRefreshToken();
        if (!refreshToken) {
            TokenManager.clearTokens();
            window.location.href = '/login';
            throw new Error('No refresh token');
        }

        const response = await fetch(`${API_BASE}/auth/refresh`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh_token: refreshToken })
        });

        if (!response.ok) {
            TokenManager.clearTokens();
            window.location.href = '/login';
            throw new Error('Token refresh failed');
        }

        const data = await response.json();
        TokenManager.setToken(data.access_token);
        if (data.refresh_token) {
            TokenManager.setRefreshToken(data.refresh_token);
        }
    }

    // Auth endpoints
    async login(email, password) {
        const response = await this.request('/auth/login', {
            method: 'POST',
            skipAuth: true,
            body: JSON.stringify({ email, password })
        });
        return response.json();
    }

    async register(email, username, password) {
        const response = await this.request('/auth/register', {
            method: 'POST',
            skipAuth: true,
            body: JSON.stringify({ email, username, password })
        });
        return response.json();
    }

    async getCurrentUser() {
        const response = await this.request('/auth/me');
        return response.json();
    }

    // File endpoints
    async uploadFile(file, folderId = null) {
        const formData = new FormData();
        formData.append('file', file);

        const url = folderId ? `/files/upload?folder_id=${folderId}` : '/files/upload';
        const token = TokenManager.getToken();

        const response = await fetch(`${API_BASE}${url}`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            },
            body: formData
        });

        if (!response.ok) {
            throw new Error('Upload failed');
        }

        return response.json();
    }

    async listFiles(folderId = null) {
        const url = folderId ? `/files/list?folder_id=${folderId}` : '/files/list';
        const response = await this.request(url);
        return response.json();
    }

    async deleteFile(fileId) {
        const response = await this.request(`/files/${fileId}`, {
            method: 'DELETE'
        });
        return response.json();
    }

    async downloadFile(fileId) {
        const token = TokenManager.getToken();
        window.open(`${API_BASE}/files/${fileId}/download`, '_blank');
    }

    async searchFiles(query) {
        const response = await this.request(`/files/search/query?q=${encodeURIComponent(query)}`);
        return response.json();
    }

    async moveFile(fileId, targetFolderId) {
        const url = targetFolderId
            ? `/files/${fileId}/move?target_folder_id=${targetFolderId}`
            : `/files/${fileId}/move`;
        const response = await this.request(url, { method: 'POST' });
        return response.json();
    }

    async copyFile(fileId, targetFolderId, newName) {
        let url = `/files/${fileId}/copy`;
        const params = [];
        if (targetFolderId) params.push(`target_folder_id=${targetFolderId}`);
        if (newName) params.push(`new_name=${encodeURIComponent(newName)}`);
        if (params.length > 0) url += '?' + params.join('&');

        const response = await this.request(url, { method: 'POST' });
        return response.json();
    }

    async listTrash() {
        const response = await this.request('/files/trash/list');
        return response.json();
    }

    async restoreFile(fileId) {
        const response = await this.request(`/files/trash/${fileId}/restore`, {
            method: 'POST'
        });
        return response.json();
    }

    async emptyTrash() {
        const response = await this.request('/files/trash/empty', {
            method: 'DELETE'
        });
        return response.json();
    }

    // Folder endpoints
    async createFolder(name, parentId = null) {
        const response = await this.request('/folders/', {
            method: 'POST',
            body: JSON.stringify({ name, parent_id: parentId })
        });
        return response.json();
    }

    async listFolders(parentId = null) {
        const url = parentId ? `/folders/list?parent_id=${parentId}` : '/folders/list';
        const response = await this.request(url);
        return response.json();
    }

    async getFolderContents(folderId = null) {
        const url = folderId ? `/folders/contents?folder_id=${folderId}` : '/folders/contents';
        const response = await this.request(url);
        return response.json();
    }

    async deleteFolder(folderId) {
        const response = await this.request(`/folders/${folderId}`, {
            method: 'DELETE'
        });
        return response.json();
    }

    // Share endpoints
    async createShare(fileId, permission = 'read', isPublic = true, expiresAt = null) {
        const response = await this.request('/shares/', {
            method: 'POST',
            body: JSON.stringify({
                file_id: fileId,
                permission,
                is_public: isPublic,
                expires_at: expiresAt
            })
        });
        return response.json();
    }

    async listShares(fileId = null) {
        const url = fileId ? `/shares/?file_id=${fileId}` : '/shares/';
        const response = await this.request(url);
        return response.json();
    }

    async deleteShare(shareId) {
        const response = await this.request(`/shares/${shareId}`, {
            method: 'DELETE'
        });
        return response.json();
    }
}

const api = new APIClient();

// UI Utilities
const UI = {
    showAlert(message, type = 'info') {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type}`;
        alertDiv.textContent = message;

        const container = document.querySelector('.main-content') || document.body;
        container.insertBefore(alertDiv, container.firstChild);

        setTimeout(() => alertDiv.remove(), 5000);
    },

    showLoading(button) {
        button.disabled = true;
        button.dataset.originalText = button.innerHTML;
        button.innerHTML = '<span class="loading"></span> Loading...';
    },

    hideLoading(button) {
        button.disabled = false;
        button.innerHTML = button.dataset.originalText;
    },

    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
    },

    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
    },

    getFileIcon(filename, isFolder = false) {
        if (isFolder) return '📁';

        const ext = filename.split('.').pop().toLowerCase();
        const icons = {
            'pdf': '📄',
            'doc': '📝', 'docx': '📝',
            'xls': '📊', 'xlsx': '📊',
            'ppt': '📊', 'pptx': '📊',
            'jpg': '🖼️', 'jpeg': '🖼️', 'png': '🖼️', 'gif': '🖼️',
            'mp4': '🎥', 'avi': '🎥', 'mov': '🎥',
            'mp3': '🎵', 'wav': '🎵',
            'zip': '📦', 'rar': '📦',
            'txt': '📃'
        };

        return icons[ext] || '📄';
    }
};

// Modal Manager
class Modal {
    constructor(id) {
        this.element = document.getElementById(id);
        this.closeBtn = this.element?.querySelector('.close-btn');

        if (this.closeBtn) {
            this.closeBtn.addEventListener('click', () => this.hide());
        }

        this.element?.addEventListener('click', (e) => {
            if (e.target === this.element) {
                this.hide();
            }
        });
    }

    show() {
        this.element?.classList.add('active');
    }

    hide() {
        this.element?.classList.remove('active');
    }
}

// Export for use in HTML
window.api = api;
window.TokenManager = TokenManager;
window.UI = UI;
window.Modal = Modal;

import axios, { AxiosInstance, AxiosError } from 'axios';

/**
 * API Client
 * 
 * Centralized API client for all backend requests.
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:3001';

export const api: AxiosInstance = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
    timeout: 30000,
});

// Request interceptor for auth
api.interceptors.request.use((config) => {
    const token = localStorage.getItem('token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// Response interceptor for error handling
api.interceptors.response.use(
    (response) => response,
    (error: AxiosError) => {
        if (error.response?.status === 401) {
            // Handle unauthorized - clear token and redirect
            localStorage.removeItem('token');
            // window.location.href = '/login';
        }
        return Promise.reject(error);
    }
);

// ============================================================================
// WORKFLOW API
// ============================================================================

export const workflowApi = {
    /**
     * Get all workflows
     */
    getAll: () => api.get('/workflows').then((res) => res.data),

    /**
     * Get a single workflow by ID
     */
    getOne: (id: string) => api.get(`/workflows/${id}`).then((res) => res.data),

    /**
     * Create a new workflow
     */
    create: (data: { name: string; description?: string }) =>
        api.post('/workflows', data).then((res) => res.data),

    /**
     * Update a workflow
     */
    update: (id: string, data: { name?: string; description?: string; active?: boolean; definition?: any }) =>
        api.patch(`/workflows/${id}`, data).then((res) => res.data),

    /**
     * Delete a workflow
     */
    delete: (id: string) => api.delete(`/workflows/${id}`).then((res) => res.data),

    /**
     * Duplicate a workflow
     */
    duplicate: (id: string) => api.post(`/workflows/${id}/duplicate`).then((res) => res.data),
};

// ============================================================================
// EXECUTION API
// ============================================================================

export const executionApi = {
    /**
     * Execute a workflow
     */
    execute: (workflowId: string, triggerData: any = {}) =>
        api.post(`/engine/execute/${workflowId}`, triggerData).then((res) => res.data),

    /**
     * Get execution by ID
     */
    getOne: (executionId: string) =>
        api.get(`/engine/execution/${executionId}`).then((res) => res.data),

    /**
     * Get all executions
     */
    getAll: (limit?: number) =>
        api.get('/executions', { params: { limit } }).then((res) => res.data),

    /**
     * Get executions for a workflow
     */
    getByWorkflow: (workflowId: string, limit?: number) =>
        api.get(`/executions/workflow/${workflowId}`, { params: { limit } }).then((res) => res.data),

    /**
     * Get execution stats
     */
    getStats: () => api.get('/executions/stats/summary').then((res) => res.data),

    /**
     * Get queue stats
     */
    getQueueStats: () => api.get('/engine/stats').then((res) => res.data),
};

// ============================================================================
// AI API
// ============================================================================

export const aiApi = {
    /**
     * Generate workflow from natural language
     */
    generate: (prompt: string, context?: any) =>
        api.post('/ai/generate', { prompt, context }).then((res) => res.data),

    /**
     * Get available node types
     */
    getNodeTypes: () => api.get('/ai/node-types').then((res) => res.data),
};

// ============================================================================
// CREDENTIALS API
// ============================================================================

export const credentialsApi = {
    /**
     * Get all credentials (without values)
     */
    getAll: () => api.get('/credentials').then((res) => res.data),

    /**
     * Create a credential
     */
    create: (data: { name: string; type: string; value: string }) =>
        api.post('/credentials', data).then((res) => res.data),

    /**
     * Delete a credential
     */
    delete: (id: string) => api.delete(`/credentials/${id}`).then((res) => res.data),

    /**
     * Test a credential
     */
    test: (id: string) => api.post(`/credentials/${id}/test`).then((res) => res.data),
};

// ============================================================================
// AUTH API
// ============================================================================

export const authApi = {
    /**
     * Login
     */
    login: (email: string, password: string) =>
        api.post('/auth/login', { email, password }).then((res) => {
            if (res.data.token) {
                localStorage.setItem('token', res.data.token);
            }
            return res.data;
        }),

    /**
     * Register
     */
    register: (email: string, password: string, name: string) =>
        api.post('/auth/register', { email, password, name }).then((res) => res.data),

    /**
     * Logout
     */
    logout: () => {
        localStorage.removeItem('token');
    },

    /**
     * Get current user
     */
    me: () => api.get('/auth/me').then((res) => res.data),
};

export default api;

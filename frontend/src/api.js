import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach JWT token to requests if available
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('securegraphrag_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error) => Promise.reject(error));

// Handle 401 Unauthorized globally
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      // Optional auto-logout on expired token
      if (!window.location.pathname.includes('/login')) {
        console.warn('Session expired or unauthorized.');
      }
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  login: (username, password) => apiClient.post('/auth/login', { username, password }),
  register: (userData) => apiClient.post('/auth/register', userData),
  getMe: () => apiClient.get('/auth/me'),
  getUsers: () => apiClient.get('/auth/users'),
};

export const documentsAPI = {
  list: () => apiClient.get('/documents'),
  getById: (id) => apiClient.get(`/documents/${id}`),
  upload: (formData) => apiClient.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  delete: (id) => apiClient.delete(`/documents/${id}`),
  getGraph: (id) => apiClient.get(`/documents/${id}/graph`),
};

export const graphAPI = {
  getGlobal: () => apiClient.get('/graph/global'),
  getEntities: (type) => apiClient.get('/graph/entities', { params: { entity_type: type } }),
  traverse: (startEntities, maxDepth = 2, docId = null) => 
    apiClient.post('/graph/traverse', { start_entities: startEntities, max_depth: maxDepth, document_id: docId }),
};

export const chatAPI = {
  query: (query, accessPurpose = 'RESEARCH', topK = 5, maxDepth = 2) =>
    apiClient.post('/chat/query', {
      query,
      access_purpose: accessPurpose,
      top_k: topK,
      max_depth: maxDepth
    }),
};

export const policiesAPI = {
  list: () => apiClient.get('/policies'),
  update: (id, updates) => apiClient.put(`/policies/${id}`, updates),
};

export const auditAPI = {
  getLogs: (limit = 50, action = null, decision = null) =>
    apiClient.get('/audit', { params: { limit, action, decision } }),
};

export const dashboardAPI = {
  getStats: () => apiClient.get('/dashboard/stats'),
};

export const evaluationAPI = {
  getMetrics: () => apiClient.get('/evaluation/metrics'),
  runBenchmark: (role = 'RESEARCHER') => apiClient.post(`/evaluation/run?role=${role}`),
};

export default apiClient;

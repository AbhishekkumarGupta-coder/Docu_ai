import axios from 'axios';

const api = axios.create({ baseURL: '/api/v1' });

// Attach JWT to all requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('docuai_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Handle 401 → redirect to login ONLY if not on auth endpoints
api.interceptors.response.use(
  (r) => r,
  (error) => {
    const isAuthEndpoint = error.config?.url?.includes('/auth/');
    if (error.response?.status === 401 && !isAuthEndpoint) {
      localStorage.removeItem('docuai_token');
      localStorage.removeItem('docuai_refresh');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  refresh: (data) => api.post('/auth/refresh', data),
  me: () => api.get('/auth/me'),
};

export const documentsAPI = {
  upload: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return api.post('/documents/upload', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  list: () => api.get('/documents/'),
  get: (id) => api.get(`/documents/${id}`),
  delete: (id) => api.delete(`/documents/${id}`),
};

export const mediaAPI = {
  upload: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return api.post('/media/upload', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  list: () => api.get('/media/'),
  get: (id) => api.get(`/media/${id}`),
  streamUrl: (id) => { const token = localStorage.getItem('docuai_token'); return `/api/v1/media/${id}/stream?token=${token}`; },
  delete: (id) => api.delete(`/media/${id}`),
};

export const chatAPI = {
  ask: (data) => api.post('/chat/ask', data),
  askStream: (data) => {
    const token = localStorage.getItem('docuai_token');
    return fetch('/api/v1/chat/ask/stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(data),
    });
  },
  listSessions: () => api.get('/chat/sessions'),
  deleteSession: (id) => api.delete(`/chat/sessions/${id}`),
  summarize: (data) => api.post('/chat/summarize', data),
};

export default api;
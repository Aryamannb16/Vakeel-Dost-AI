import axios from 'axios';

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
});

client.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

client.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

export const authAPI = {
  login: (data) => client.post('/auth/login', data),
  signup: (data) => client.post('/auth/signup', data),
};

// Routes that go through the full legal brain (GPT-4o → Groq fallback)
export const legalAPI = {
  auto: (data) => client.post('/api/auto', data),
  research: (data) => client.post('/api/research', data),
  draft: (data) => client.post('/api/draft', data),
  strategy: (data) => client.post('/api/strategy', data),
  counter: (data) => client.post('/api/counter', data),
  analyse: (data) => client.post('/api/analyse', data),
  sentencing: (data) => client.post('/api/sentencing', data),
  procedure: (data) => client.post('/api/procedure', data),
  chat: (data) => client.post('/api/chat', data),
  export: (data) =>
    client.post('/api/export', data, { responseType: 'blob' }),
  exportPdf: (data) =>
    client.post('/api/export-pdf', data, { responseType: 'blob' }),
  exportConversation: (data) =>
    client.post('/api/export-conversation', data, { responseType: 'blob' }),
  citations: (text) =>
    client.get('/api/citations', { params: { text } }),
  createShare: (data) => client.post('/api/share', data),
  revokeShare: (token) => client.delete(`/api/share/${token}`),
  review:       (data) => client.post('/api/review', data),
  crossExamine: (data) => client.post('/api/cross-examine', data),
  hearingPrep:  (data) => client.post('/api/hearing-prep', data),
  calculateFee: (data) => client.post('/api/calculate-fee', data),
};

export const matterAPI = {
  list:   ()           => client.get('/api/matters'),
  create: (data)       => client.post('/api/matters', data),
  update: (id, data)   => client.patch(`/api/matters/${id}`, data),
  delete: (id)         => client.delete(`/api/matters/${id}`),
};

export const conversationAPI = {
  list:       (q)             => client.get('/api/conversations', q ? { params: { q } } : undefined),
  get:        (id)            => client.get(`/api/conversations/${id}`),
  create:     (data)          => client.post('/api/conversations', data),
  addMessage: (id, data)      => client.post(`/api/conversations/${id}/messages`, data),
  archive:    (id)            => client.delete(`/api/conversations/${id}`),
  linkMatter: (id, matterId)  => client.patch(`/api/conversations/${id}/matter?matter_id=${matterId}`),
};

// Legacy route (kept for compatibility)
export const queryAPI = {
  query: (data) => client.post('/query/', data),
  export: (data) =>
    client.post('/query/export', data, { responseType: 'blob' }),
};

export default client;

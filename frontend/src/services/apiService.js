import axios from 'axios';
import { getAuthToken, removeAuthToken } from './authService';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const apiClient = axios.create({ baseURL: API_URL });

apiClient.interceptors.request.use((config) => {
  const token = getAuthToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // A 401 at the login page only means a wrong password.
    if (error.response?.status === 401 && !error.config.url.startsWith('/auth/')) {
      removeAuthToken();
      if (window.location.pathname !== '/login') window.location.assign('/login');
    }
    return Promise.reject(error);
  }
);

/** The reason the server gives, in words, or the fallback. */
export const reasonOf = (error, fallback) => {
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return `${detail[0].loc?.slice(-1)[0]}: ${detail[0].msg}`;
  return error.response ? fallback : 'The server cannot be reached. Is the backend running?';
};

export const totalOf = (response) => parseInt(response.headers['x-total-count'] || '0', 10);

/** Leave out empty filters. The server would take them for values. */
const filled = (params = {}) =>
  Object.fromEntries(Object.entries(params).filter(([, value]) => value !== '' && value != null));

// Account
export const getAuthStatus = () => apiClient.get('/auth/status');
export const login = (email, password) =>
  apiClient.post('/auth/login', new URLSearchParams({ username: email, password }));
export const register = (email, password) => apiClient.post('/auth/register', { email, password });
export const getCurrentUser = () => apiClient.get('/users/me');
export const deleteAccount = () => apiClient.delete('/users/me');
export const getUserSettings = () => apiClient.get('/users/me/settings');
export const updateUserSettings = (settings) => apiClient.put('/users/me/settings', settings);

// Telegram
export const startTelegramAuth = (phone) => apiClient.post('/telegram/connect', { phone });
export const confirmTelegramAuth = (authId, answer) =>
  apiClient.post('/telegram/confirm', { auth_id: authId, ...answer });
export const syncTelegram = () => apiClient.post('/telegram/sync');
export const resetTelegramSession = () => apiClient.delete('/telegram/session');

// Messages
export const getMessages = (params) => apiClient.get('/messages', { params: filled(params) });
export const getMessage = (id) => apiClient.get(`/messages/${id}`);
export const updateMessage = (id, data) => apiClient.put(`/messages/${id}`, data);
export const respondToMessage = (id, text) =>
  apiClient.post(`/messages/${id}/respond`, { response_text: text });
export const categorizeMessage = (id) => apiClient.post(`/messages/${id}/categorize`);

// Contacts
export const getContacts = (params) => apiClient.get('/contacts', { params: filled(params) });
export const getContactWithMessages = (id) => apiClient.get(`/contacts/${id}/with-messages`);
export const updateContact = (id, data) => apiClient.put(`/contacts/${id}`, data);
export const createContact = (data) => apiClient.post('/contacts', data);

// Categories
export const predictMessageCategory = (id) => apiClient.post('/ml/predict', { message_id: Number(id) });
export const submitMLFeedback = (id, category) =>
  apiClient.post('/ml/feedback', { message_id: Number(id), correct_category: category });
export const getMLStats = () => apiClient.get('/ml/stats');
export const retrainModel = () => apiClient.post('/ml/retrain');

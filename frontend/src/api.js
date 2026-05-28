/**
 * api.js — ScriptCare API utility layer
 *
 * Provides:
 *  - JWT token management (localStorage)
 *  - Axios instance with auth interceptor
 *  - Helper functions for every backend endpoint
 */

import axios from 'axios';

// ── Token helpers ────────────────────────────────────────────────────────────
const TOKEN_KEY = 'scriptcare_token';
const USERNAME_KEY = 'scriptcare_username';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USERNAME_KEY);
}

export function getUsername() {
  return localStorage.getItem(USERNAME_KEY);
}

export function setUsername(username) {
  localStorage.setItem(USERNAME_KEY, username);
}

export function isAuthenticated() {
  return !!getToken();
}

// ── Axios client ─────────────────────────────────────────────────────────────
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 120_000, // 2 min — pipeline can be slow
});

// Attach JWT to every request
apiClient.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auto-logout on 401
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      clearToken();
      // Only redirect if we're not already on login/register
      if (!window.location.pathname.match(/^\/(login|register)?$/)) {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// ── Auth endpoints ───────────────────────────────────────────────────────────

/**
 * Login and store JWT token.
 * Backend expects OAuth2 form: username + password (form-urlencoded).
 */
export async function login(username, password) {
  const formData = new URLSearchParams();
  formData.append('username', username);
  formData.append('password', password);

  const res = await apiClient.post('/token', formData, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  });

  setToken(res.data.access_token);
  setUsername(username);
  return res.data;
}

/**
 * Register a new user.
 */
export async function register(username, password) {
  const res = await apiClient.post('/register', { username, password });
  return res.data;
}

// ── Prescription analysis ────────────────────────────────────────────────────

/**
 * Upload and analyze a prescription image.
 * @param {File} file - The image file
 * @param {string} [unavailableDrugs] - Comma-separated drug names
 * @returns {Promise<object>} Analysis result
 */
export async function analyzePrescription(file, unavailableDrugs = '') {
  const formData = new FormData();
  formData.append('file', file);
  if (unavailableDrugs) {
    formData.append('unavailable_drugs', unavailableDrugs);
  }

  const res = await apiClient.post('/analyze', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return res.data;
}

// ── History / Prescriptions ──────────────────────────────────────────────────

export async function fetchPrescriptions(skip = 0, limit = 50) {
  const res = await apiClient.get('/prescriptions', { params: { skip, limit } });
  return res.data;
}

export async function fetchPrescriptionById(reportId) {
  const res = await apiClient.get(`/prescriptions/${reportId}`);
  return res.data;
}

export async function deletePrescription(reportId) {
  const res = await apiClient.delete(`/prescriptions/${reportId}`);
  return res.data;
}

// ── Reports ──────────────────────────────────────────────────────────────────

/**
 * Download a report file (PDF or JSON).
 * Opens in new tab or triggers download.
 */
export function getReportUrl(reportId, format = 'pdf') {
  return `/api/report/${reportId}.${format}`;
}

export async function downloadReport(reportId, format = 'pdf') {
  const res = await apiClient.get(`/report/${reportId}.${format}`, {
    responseType: 'blob',
  });

  const url = window.URL.createObjectURL(res.data);
  const link = document.createElement('a');
  link.href = url;
  link.download = `${reportId}.${format}`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}

// ── Detailed Analysis Report ─────────────────────────────────────────────────

/**
 * Get comprehensive analysis report for a saved prescription.
 * @param {string} reportId
 */
export async function getDetailedAnalysis(reportId) {
  const res = await apiClient.get(`/analyze-detailed/${reportId}`);
  return res.data;
}

/**
 * Upload + analyze + get comprehensive report in one call.
 * Returns { report_id, result, detailed_report, report_pdf_url }
 */
export async function analyzeDetailed(file, unavailableDrugs = '') {
  const formData = new FormData();
  formData.append('file', file);
  if (unavailableDrugs) formData.append('unavailable_drugs', unavailableDrugs);
  const res = await apiClient.post('/analyze-detailed-inline', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 180_000,
  });
  return res.data;
}

// ── WhatsApp bot status ───────────────────────────────────────────────────────

export async function getWhatsAppStatus() {
  const res = await apiClient.get('/whatsapp/status');
  return res.data;
}

// ── Health check ─────────────────────────────────────────────────────────────

export async function healthCheck() {
  const res = await apiClient.get('/health');
  return res.data;
}

export default apiClient;

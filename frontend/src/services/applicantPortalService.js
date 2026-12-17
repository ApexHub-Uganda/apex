import axios from 'axios';
import { API_BASE_URL } from './api';

const applicantApi = axios.create({ baseURL: API_BASE_URL, timeout: 30000 });
const TOKEN_KEY = 'apex_applicant_token';

const unwrap = (response) => {
  const body = response?.data ?? response;
  return body?.data ?? body;
};

const request = (config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  return applicantApi({
    ...config,
    headers: {
      ...(config.headers || {}),
      ...(token ? { Authorization: `Applicant ${token}` } : {}),
    },
  }).then(unwrap).catch((error) => {
    if (error.response?.status === 401) localStorage.removeItem(TOKEN_KEY);
    return Promise.reject(error);
  });
};

export const applicantPortalService = {
  hasSession: () => Boolean(localStorage.getItem(TOKEN_KEY)),
  requestCode: (email) => request({ method: 'post', url: '/admissions/applicant-auth/request-code/', data: { email } }),
  verifyCode: async (email, code) => {
    const result = await request({ method: 'post', url: '/admissions/applicant-auth/verify-code/', data: { email, code } });
    if (result?.token) localStorage.setItem(TOKEN_KEY, result.token);
    return result;
  },
  logout: async () => {
    try { await request({ method: 'post', url: '/admissions/applicant-auth/logout/' }); } finally {
      localStorage.removeItem(TOKEN_KEY);
    }
  },
  me: () => request({ method: 'get', url: '/admissions/applicant/me/' }),
  schools: (params = {}, { signal } = {}) => request({ method: 'get', url: '/admissions/public/schools/', params, signal }),
  school: (slug) => request({ method: 'get', url: `/admissions/public/schools/${encodeURIComponent(slug)}/` }),
  applications: () => request({ method: 'get', url: '/admissions/applicant/applications/' }),
  createApplication: (vacancy, campus) => request({
    method: 'post', url: '/admissions/applicant/applications/', data: { vacancy, campus },
  }),
  application: (id) => request({ method: 'get', url: `/admissions/applicant/applications/${id}/` }),
  saveApplication: (id, payload) => request({ method: 'patch', url: `/admissions/applicant/applications/${id}/`, data: payload }),
  submitApplication: (id) => request({ method: 'post', url: `/admissions/applicant/applications/${id}/submit/`, data: {} }),
  withdrawApplication: (id) => request({ method: 'post', url: `/admissions/applicant/applications/${id}/withdraw/`, data: {} }),
  uploadDocument: (id, category, file) => {
    const data = new FormData();
    data.append('category', category);
    data.append('file', file);
    return request({ method: 'post', url: `/admissions/applicant/applications/${id}/documents/`, data });
  },
  deleteDocument: (id) => request({ method: 'delete', url: `/admissions/applicant/documents/${id}/` }),
  downloadDocument: async (id) => {
    const token = localStorage.getItem(TOKEN_KEY);
    const response = await applicantApi.get(`/admissions/applicant/documents/${id}/download/`, {
      responseType: 'blob', headers: token ? { Authorization: `Applicant ${token}` } : {},
    });
    return response.data;
  },
};

export function applicantApiError(error) {
  const data = error?.response?.data;
  return data?.message || data?.error?.message || data?.detail || 'We could not complete that request. Please try again.';
}

export default applicantPortalService;

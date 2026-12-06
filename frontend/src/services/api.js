import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
});

export const uploadImage = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await axios.post(`${API_BASE_URL}/uploads/`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

export const analyzeImage = async (imagePath, productCategory = 'general') => {
  const response = await api.post('/analysis/analyze', {
    image_path: imagePath,
    product_category: productCategory,
  });
  return response.data;
};

export const saveInspection = async (payload) => {
  const response = await api.post('/dashboard/inspections', payload);
  return response.data;
};

export const getDashboardSummary = async () => {
  const response = await api.get('/dashboard/summary');
  return response.data;
};

export const listInspections = async () => {
  const response = await api.get('/dashboard/inspections');
  return response.data;
};

export const deleteInspection = async (id) => {
  const response = await api.delete(`/dashboard/inspections/${id}`);
  return response.data;
};

export const clearAllInspections = async () => {
  const response = await api.delete('/dashboard/inspections');
  return response.data;
};

export const listRules = async () => {
  const response = await api.get('/rules');
  return response.data;
};

export const createRule = async (rule) => {
  const response = await api.post('/rules', rule);
  return response.data;
};

export const deleteRule = async (ruleId) => {
  const response = await api.delete(`/rules/${ruleId}`);
  return response.data;
};

// ---------- Reports ----------
export const generateReport = async (inspectionId) => {
  const response = await api.post(`/reports/${inspectionId}/pdf`);
  return response.data;
};

export const getReportDownloadUrl = (reportId) =>
  `http://localhost:8000/api/v1/reports/${reportId}/download`;

// ---------- Health ----------
export const healthCheck = async () => {
  const response = await axios.get('http://localhost:8000/health');
  return response.data;
};

export default api;
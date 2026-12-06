
import axios from 'axios';

// Backend URL from environment, with Render as production fallback
const API_ORIGIN = (
  import.meta.env.VITE_API_URL ||
  'https://legallens-ad2f.onrender.com'
).replace(/\/+$/, '');

const API_BASE_URL = `${API_ORIGIN}/api/v1`;

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 180000,
  headers: {
    Accept: 'application/json',
  },
});

// ---------- Image Upload ----------
export const uploadImage = async (file) => {
  if (!file) {
    throw new Error('Please select an image first.');
  }

  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post('/uploads/', formData);

  return response.data;
};

// ---------- Image Analysis ----------
export const analyzeImage = async (
  imagePath,
  productCategory = 'general'
) => {
  if (!imagePath) {
    throw new Error('Image path is missing.');
  }

  const response = await api.post('/analysis/analyze', {
    image_path: imagePath,
    product_category: productCategory,
  });

  const data = response.data;

  // Convert relative annotated-image URL to the correct backend URL
  if (data.annotated_image_url) {
    data.annotated_image_url = new URL(
      data.annotated_image_url,
      API_ORIGIN
    ).toString();
  }

  return data;
};

// ---------- Dashboard ----------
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

// ---------- Rules ----------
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
  `${API_BASE_URL}/reports/${reportId}/download`;

// ---------- Health ----------
export const healthCheck = async () => {
  const response = await axios.get(`${API_ORIGIN}/health`, {
    timeout: 30000,
  });

  return response.data;
};

// ---------- Default API ----------
export default api;

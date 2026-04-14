import axios from "axios";
import { API_V2_BASE_URL } from "./runtimeConfig";

const api = axios.create({
  baseURL: API_V2_BASE_URL,
  timeout: 60 * 60 * 1000,
});

api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message = error.response?.data?.detail || error.message || "Request failed";
    return Promise.reject(new Error(message));
  },
);

export const uploadVideoV2 = async (file, options = {}, onProgress) => {
  const formData = new FormData();
  formData.append("file", file);
  if (options.llmModel) {
    formData.append("llm_model", options.llmModel);
  }
  if (options.llmBaseUrl) {
    formData.append("llm_base_url", options.llmBaseUrl);
  }
  if (options.llmApiKey !== undefined) {
    formData.append("llm_api_key", options.llmApiKey);
  }
  if (options.whisperModelSize) {
    formData.append("whisper_model_size", options.whisperModelSize);
  }
  if (options.whisperBackend) {
    formData.append("whisper_backend", options.whisperBackend);
  }
  if (options.whisperDevice) {
    formData.append("whisper_device", options.whisperDevice);
  }
  return api.post("/jobs/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (!event.total) return;
      onProgress?.(Math.round((event.loaded * 100) / event.total));
    },
  });
};

export const getJobStatusV2 = async (taskId) => api.get(`/jobs/${taskId}`);
export const getHistoryV2 = async () => api.get("/history");
export const getReportV2 = async (taskId) => api.get(`/jobs/${taskId}/report`);
export const deleteJobV2 = async (taskId) => api.delete(`/jobs/${taskId}`);
export const getHealthV2 = async () => api.get("/health");
export const getModelsV2 = async (params = {}) => api.get("/models", { params });
export const runNpuSelfCheckV2 = async (params = {}) => api.post("/npu-self-check", null, { params });
export const getAppSettingsV2 = async () => api.get("/settings");
export const updateAppSettingsV2 = async (payload) => api.put("/settings", payload);
export const getTranscriptV2 = async (taskId) => api.get(`/jobs/${taskId}/transcript`);
export const createManualReportV2 = async (taskId, analysisText) =>
  api.post(`/jobs/${taskId}/manual-report`, { analysis_text: analysisText });

export default api;

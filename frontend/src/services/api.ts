import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export interface User {
  id: string;
  username: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
  last_login?: string;
}

export interface CreateUserRequest {
  username: string;
  email: string;
  password: string;
  role: string;
}

export interface UpdateUserRequest {
  username?: string;
  email?: string;
  password?: string;
  role?: string;
  is_active?: boolean;
}

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface Document {
  _id: string;
  user_id: string;
  filename: string;
  original_filename: string;
  file_size: number;
  file_type: string;
  upload_date: string;
  analysis_status: string;
  analysis_type: string;
  query: string;
  file_path: string;
}

export interface AnalysisResult {
  _id: string;
  document_id: string;
  user_id: string;
  analysis_type: string;
  query: string;
  result: string;
  confidence_score?: number;
  risk_rating?: string;
  investment_recommendation?: string;
  created_at: string;
  processing_time?: number;
  agent_used?: string;
  tools_used?: string[];
}

export interface AnalysisRequest {
  file: File;
  query: string;
  analysis_type: string;
  provider?: string;
  model?: string;
}

export interface AIProvider {
  name: string;
  configured: boolean;
  available_models: string[];
  default_model: string | null;
}

export interface ProviderModels {
  provider: string;
  models: string[];
  configured: boolean;
}

export const authService = {
  login: async (credentials: LoginCredentials): Promise<TokenResponse> => {
    const response = await api.post('/auth/login', credentials);
    return response.data;
  },

  getCurrentUser: async (): Promise<User> => {
    const response = await api.get('/auth/me');
    return response.data;
  },

  register: async (userData: any): Promise<any> => {
    const response = await api.post('/auth/register', userData);
    return response.data;
  },
};

export const documentService = {
  uploadAndAnalyze: async (formData: FormData): Promise<any> => {
    const response = await api.post('/analyze', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  uploadAndAnalyzeWithProvider: async (formData: FormData): Promise<any> => {
    const response = await api.post('/ai/analyze', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  getDocuments: async (limit = 50, skip = 0): Promise<{ documents: Document[]; total: number }> => {
    const response = await api.get(`/documents?limit=${limit}&skip=${skip}`);
    return response.data;
  },

  getDocument: async (documentId: string): Promise<Document> => {
    const response = await api.get(`/documents/${documentId}`);
    return response.data;
  },
};

export const analysisService = {
  getHistory: async (limit = 50, skip = 0): Promise<{ analyses: AnalysisResult[]; total: number }> => {
    const response = await api.get(`/analysis/history?limit=${limit}&skip=${skip}`);
    return response.data;
  },

  getResult: async (resultId: string): Promise<AnalysisResult> => {
    const response = await api.get(`/analysis/${resultId}`);
    return response.data;
  },
};

export const aiProviderService = {
  getProviders: async (): Promise<{ providers: AIProvider[]; default_provider: string }> => {
    const response = await api.get('/ai/providers');
    return response.data;
  },

  getProviderModels: async (provider: string): Promise<ProviderModels> => {
    const response = await api.get(`/ai/providers/${provider}/models`);
    return response.data;
  },
};

export const adminService = {
  getUsers: async (): Promise<{ users: User[]; total: number; limit: number; skip: number }> => {
    const response = await api.get('/admin/users');
    return response.data;
  },

  createUser: async (userData: CreateUserRequest): Promise<{ message: string; user_id: string }> => {
    const response = await api.post('/auth/register', userData);
    return response.data;
  },

  updateUser: async (userId: string, userData: UpdateUserRequest): Promise<{ message: string; user_id: string }> => {
    const response = await api.put(`/admin/users/${userId}`, userData);
    return response.data;
  },

  getAuditLogs: async (userId?: string, limit = 100, skip = 0): Promise<any> => {
    const params = new URLSearchParams();
    if (userId) params.append('user_id', userId);
    params.append('limit', limit.toString());
    params.append('skip', skip.toString());
    
    const response = await api.get(`/admin/audit-logs?${params}`);
    return response.data;
  },

  getMetrics: async (metricType?: string, hours = 24): Promise<any> => {
    const params = new URLSearchParams();
    if (metricType) params.append('metric_type', metricType);
    params.append('hours', hours.toString());
    
    const response = await api.get(`/admin/metrics?${params}`);
    return response.data;
  },

  getStats: async (): Promise<any> => {
    const response = await api.get('/admin/stats');
    return response.data;
  },
};

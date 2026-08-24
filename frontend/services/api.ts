import { 
  IssueResponse, 
  IssueDetailResponse, 
  PredictionResponse, 
  SimilarIssueResponse, 
  BottleneckStat, 
  ResolutionTimeStat, 
  DashboardSummary,
  ModelVersionResponse
} from '../types';

const API_BASE = 'http://127.0.0.1:8000/api';

function getToken() {
  if (typeof window !== 'undefined') {
    return localStorage.getItem('token');
  }
  return null;
}

async function fetchAPI<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
    ...(token ? { 'Authorization': `Bearer ${token}` } : {})
  };

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && typeof window !== 'undefined' && !window.location.pathname.includes('/login')) {
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`API Error ${response.status}: ${text}`);
  }

  return response.json();
}

export const api = {
  // Issues
  getIssues: (skip = 0, limit = 100) => fetchAPI<IssueResponse[]>(`/issues?skip=${skip}&limit=${limit}`),
  getIssueDetails: (id: string) => fetchAPI<IssueDetailResponse>(`/issues/${id}`),
  getIssueRisk: (id: string) => fetchAPI<PredictionResponse>(`/issues/${id}/risk`),
  getSimilarIssues: (id: string) => fetchAPI<SimilarIssueResponse[]>(`/issues/${id}/similar`),

  // Analytics
  getDashboardSummary: () => fetchAPI<DashboardSummary>('/dashboard/summary'),
  getBottlenecks: () => fetchAPI<BottleneckStat[]>('/analytics/bottlenecks'),
  getResolutionTimes: () => fetchAPI<ResolutionTimeStat[]>('/analytics/resolution-times'),
  
  // Models (Mocked for now since backend endpoint doesn't exist)
  getModels: async (): Promise<ModelVersionResponse[]> => {
    try {
      return await fetchAPI<ModelVersionResponse[]>('/models');
    } catch {
      // Fallback if backend /models isn't implemented
      return [{
        id: 'mock-123',
        model_name: 'xgb_classifier',
        version: 'v1.0.0',
        training_date: new Date().toISOString(),
        dataset_version: 'v1-xgboost',
        metrics: {
          'roc_auc': 0.89,
          'f1_score': 0.84,
          'accuracy': 0.86
        }
      }];
    }
  },
  
  // Auth
  login: async (email: string, password: string) => {
    const response = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: new URLSearchParams({
        username: email,
        password: password,
      }),
    });
    if (!response.ok) {
      throw new Error('Login failed');
    }
    return response.json();
  }
};

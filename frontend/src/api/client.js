/**
 * ComplianceIQ — API Client
 * ============================
 * Centralized HTTP client for all backend API calls.
 */

const API_BASE = import.meta.env.VITE_API_URL || '';

class ApiClient {
  constructor() {
    this.baseUrl = `${API_BASE}/api`;
  }

  getHeaders() {
    const token = localStorage.getItem('access_token');
    const headers = { 'Content-Type': 'application/json' };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    return headers;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const config = {
      headers: this.getHeaders(),
      ...options,
    };

    try {
      const response = await fetch(url, config);

      if (response.status === 401) {
        localStorage.removeItem('access_token');
        window.location.href = '/login';
        return null;
      }

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(error.detail || 'API request failed');
      }

      if (response.status === 204) return null;
      return response.json();
    } catch (error) {
      console.error(`API Error [${endpoint}]:`, error);
      throw error;
    }
  }

  // ── Auth ──
  async login(email, password) {
    const data = await this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    if (data?.access_token) {
      localStorage.setItem('access_token', data.access_token);
    }
    return data;
  }

  // ── Dashboard ──
  async getDashboardStats() {
    return this.request('/dashboard/stats');
  }

  async getRiskHeatmap() {
    return this.request('/dashboard/risk-heatmap');
  }

  async getRecentUpdates(limit = 10) {
    return this.request(`/dashboard/recent-updates?limit=${limit}`);
  }

  async getComplianceCalendar(days = 30) {
    return this.request(`/dashboard/compliance-calendar?days=${days}`);
  }

  // ── Documents ──
  async getDocuments(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/documents?${query}`);
  }

  async getDocument(id) {
    return this.request(`/documents/${id}`);
  }

  async triggerProcessing(limit = 50) {
    return this.request('/documents/process', {
      method: 'POST',
      body: JSON.stringify({ limit }),
    });
  }

  // ── Alerts ──
  async getAlerts(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/alerts?${query}`);
  }

  async updateAlert(id, data) {
    return this.request(`/alerts/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  async dispatchAlerts() {
    return this.request('/alerts/dispatch', { method: 'POST' });
  }

  // ── Deadlines ──
  async getDeadlines(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/deadlines?${query}`);
  }

  async updateDeadline(id, data) {
    return this.request(`/deadlines/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  // ── Clients ──
  async getClients(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/clients?${query}`);
  }

  async getClient(id) {
    return this.request(`/clients/${id}`);
  }

  async createClient(data) {
    return this.request('/clients', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateClient(id, data) {
    return this.request(`/clients/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  // ── Query Engine ──
  async askQuestion(question, clientId = null) {
    return this.request('/ask', {
      method: 'POST',
      body: JSON.stringify({ question, client_id: clientId }),
    });
  }

  // ── Crawler ──
  async runCrawl(regulatorCodes = null, force = false) {
    return this.request('/crawl/run', {
      method: 'POST',
      body: JSON.stringify({ regulator_codes: regulatorCodes, force }),
    });
  }

  // ── Health ──
  async checkHealth() {
    return fetch(`${API_BASE}/health`).then(r => r.json());
  }
}

const api = new ApiClient();
export default api;

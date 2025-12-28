// API Service Layer for BidRoom
import Constants from 'expo-constants';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { LoginCredentials, RegisterData, User, Job, BidRoom, ContractorProfile } from '../types';

const API_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

class ApiService {
  private baseUrl: string;
  private token: string | null = null;

  constructor() {
    this.baseUrl = `${API_URL}/api`;
    this.loadToken();
  }

  private async loadToken() {
    try {
      const token = await AsyncStorage.getItem('auth_token');
      this.token = token;
    } catch (error) {
      console.error('Failed to load token:', error);
    }
  }

  async setToken(token: string) {
    this.token = token;
    await AsyncStorage.setItem('auth_token', token);
  }

  async clearToken() {
    this.token = null;
    await AsyncStorage.removeItem('auth_token');
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    };

    const config: RequestInit = {
      ...options,
      headers,
    };

    try {
      console.log('API Request:', url);
      const response = await fetch(url, config);
      
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'API request failed');
      }

      return await response.json();
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  // Auth endpoints
  async register(data: RegisterData) {
    return this.request<{ access_token: string; user_id: string; role: string }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async login(credentials: LoginCredentials) {
    return this.request<{ access_token: string; user_id: string; role: string }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    });
  }

  async getCurrentUser() {
    if (!this.token) {
      await this.loadToken();
    }
    return this.request<User>(`/users/me?token=${this.token}`);
  }

  // Contractor endpoints
  async createContractorProfile(data: { business_name: string; trades: string[] }) {
    return this.request('/contractors/profile', {
      method: 'POST',
      body: JSON.stringify(data),
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
    });
  }

  async updateAvailability(status: string) {
    return this.request('/contractors/availability', {
      method: 'POST',
      body: JSON.stringify({ status }),
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
    });
  }

  async getAvailableContractors(trade?: string) {
    const query = trade ? `?trade=${trade}` : '';
    return this.request<ContractorProfile[]>(`/contractors/available${query}`);
  }

  // Job endpoints
  async createJob(data: any) {
    return this.request<{ id: string; status: string }>('/jobs', {
      method: 'POST',
      body: JSON.stringify(data),
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
    });
  }

  async getJob(jobId: string) {
    return this.request<Job>(`/jobs/${jobId}?token=${this.token}`);
  }

  async listJobs() {
    return this.request<Job[]>(`/jobs?token=${this.token}`);
  }

  async uploadJobMedia(jobId: string, uri: string) {
    const formData = new FormData();
    const filename = uri.split('/').pop() || 'photo.jpg';
    
    formData.append('file', {
      uri,
      name: filename,
      type: 'image/jpeg',
    } as any);

    const response = await fetch(`${this.baseUrl}/jobs/${jobId}/media?token=${this.token}`, {
      method: 'POST',
      body: formData,
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });

    if (!response.ok) {
      throw new Error('Failed to upload media');
    }

    return response.json();
  }

  // Bid Room endpoints
  async createBidRoom(data: { job_id: string; duration_minutes: number; contractor_ids: string[] }) {
    return this.request<{ room_id: string; status: string }>('/bid-rooms', {
      method: 'POST',
      body: JSON.stringify(data),
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
    });
  }

  async getBidRoom(roomId: string) {
    return this.request<BidRoom>(`/bid-rooms/${roomId}?token=${this.token}`);
  }

  async startBidRoom(roomId: string) {
    return this.request(`/bid-rooms/${roomId}/start`, {
      method: 'POST',
      body: JSON.stringify({}),
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
    });
  }

  async joinBidRoom(roomId: string) {
    return this.request(`/bid-rooms/${roomId}/join`, {
      method: 'POST',
      body: JSON.stringify({}),
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
    });
  }

  // Contract endpoints
  async createContract(data: { contractor_id: string; amount: number }) {
    return this.request('/contracts', {
      method: 'POST',
      body: JSON.stringify(data),
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
    });
  }

  async def completeContract(contractId: string) {
    return this.request(`/contracts/${contractId}/complete`, {
      method: 'POST',
      body: JSON.stringify({}),
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
    });
  }

  // Legal endpoints
  async getLegalTerms() {
    return this.request<{ version: string; content: string; effective_date: string }>('/legal/terms');
  }

  async getLegalPrivacy() {
    return this.request<{ version: string; content: string; effective_date: string }>('/legal/privacy');
  }

  async getContractorAcknowledgment() {
    return this.request<{ version: string; content: string; effective_date: string }>('/legal/contractor-acknowledgment');
  }

  async acceptLegalAgreements(data: {
    terms_accepted?: boolean;
    privacy_accepted?: boolean;
    contractor_acknowledgment_accepted?: boolean;
  }) {
    return this.request('/legal/accept', {
      method: 'POST',
      body: JSON.stringify(data),
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
    });
  }

  async getLegalStatus() {
    return this.request(`/legal/status?token=${this.token}`);
  }
}

export const api = new ApiService();

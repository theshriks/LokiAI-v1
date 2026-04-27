import { apiClient } from './client';
import type { AuthRequest, AuthResponse, RefreshRequest } from '../types/api';

export async function signup(payload: AuthRequest): Promise<AuthResponse> {
  const response = await apiClient.post<AuthResponse>('/auth/signup', payload);
  return response.data;
}

export async function login(payload: AuthRequest): Promise<AuthResponse> {
  const response = await apiClient.post<AuthResponse>('/auth/login', payload);
  return response.data;
}

export async function refresh(payload: RefreshRequest): Promise<AuthResponse> {
  const response = await apiClient.post<AuthResponse>('/auth/refresh', payload);
  return response.data;
}

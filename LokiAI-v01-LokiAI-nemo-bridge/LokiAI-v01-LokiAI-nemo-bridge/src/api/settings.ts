import { apiClient } from './client';
import type {
  SettingsResponse,
  UpdateSettingsRequest,
  VerifyApiKeyRequest,
  VerifyApiKeyResponse,
} from '../types/api';

export async function getSettings(): Promise<SettingsResponse> {
  const response = await apiClient.get<SettingsResponse>('/api/settings');
  return response.data;
}

export async function patchSettings(payload: UpdateSettingsRequest): Promise<SettingsResponse> {
  const response = await apiClient.patch<SettingsResponse>('/api/settings', payload);
  return response.data;
}

export async function verifyApiKey(payload: VerifyApiKeyRequest): Promise<VerifyApiKeyResponse> {
  const response = await apiClient.post<VerifyApiKeyResponse>('/api/settings/verify-api-key', payload);
  return response.data;
}

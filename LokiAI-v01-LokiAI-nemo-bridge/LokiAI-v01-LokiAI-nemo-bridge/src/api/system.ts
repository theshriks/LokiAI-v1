import { apiClient } from './client';
import type { GPUStatusResponse, SystemStatusResponse } from '../types/api';

export async function getSystemStatus(): Promise<SystemStatusResponse> {
  const response = await apiClient.get<SystemStatusResponse>('/api/system/status');
  return response.data;
}

export async function getGPUStatus(): Promise<GPUStatusResponse> {
  const response = await apiClient.get<GPUStatusResponse>('/api/system/gpu');
  return response.data;
}

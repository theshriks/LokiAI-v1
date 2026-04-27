import { apiClient } from './client';
import type { DeployModelResponse, ModelListResponse } from '../types/api';

export async function getModels(): Promise<ModelListResponse> {
  const response = await apiClient.get<ModelListResponse>('/models');
  return response.data;
}

export async function deployModel(id: string): Promise<DeployModelResponse> {
  const response = await apiClient.post<DeployModelResponse>(`/models/${id}/deploy`);
  return response.data;
}

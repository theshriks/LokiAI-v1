import { apiClient } from './client';
import type { DatasetListResponse, DatasetResponse } from '../types/api';

export async function uploadDataset(formData: FormData): Promise<DatasetResponse> {
  const response = await apiClient.post<DatasetResponse>('/datasets/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
}

export async function getDatasets(): Promise<DatasetListResponse> {
  const response = await apiClient.get<DatasetListResponse>('/datasets');
  return response.data;
}

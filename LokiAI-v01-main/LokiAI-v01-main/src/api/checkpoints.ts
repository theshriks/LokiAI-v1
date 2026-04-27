import { apiClient } from './client';
import type {
  CheckpointDownloadRequest,
  CheckpointDownloadResponse,
  CheckpointListResponse,
} from '../types/api';

export async function getCheckpoints(): Promise<CheckpointListResponse> {
  const response = await apiClient.get<CheckpointListResponse>('/api/checkpoints');
  return response.data;
}

export async function deleteCheckpoint(id: string): Promise<void> {
  await apiClient.delete(`/api/checkpoints/${id}`);
}

export async function downloadCheckpoint(
  payload: CheckpointDownloadRequest,
): Promise<CheckpointDownloadResponse> {
  const response = await apiClient.post<CheckpointDownloadResponse>(
    '/api/checkpoints/download',
    payload,
  );
  return response.data;
}

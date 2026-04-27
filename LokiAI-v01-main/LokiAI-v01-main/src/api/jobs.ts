import { apiClient } from './client';
import type { JobStatusResponse, TrainJobRequest, TrainJobResponse } from '../types/api';

export async function trainJob(payload: TrainJobRequest): Promise<TrainJobResponse> {
  const response = await apiClient.post<TrainJobResponse>('/jobs/train', payload);
  return response.data;
}

export async function getJobStatus(id: string): Promise<JobStatusResponse> {
  const response = await apiClient.get<JobStatusResponse>(`/jobs/${id}/status`);
  return response.data;
}

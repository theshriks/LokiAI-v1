import { apiClient } from './client';
import type { EvalResponse } from '../types/api';

export async function getEval(modelId: string): Promise<EvalResponse> {
  const response = await apiClient.get<EvalResponse>(`/eval/${modelId}`);
  return response.data;
}

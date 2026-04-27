export interface ApiError {
  message: string;
  status: number;
  details?: unknown;
}

export interface AuthRequest {
  [key: string]: unknown;
}

export interface RefreshRequest {
  refreshToken: string;
}

export interface AuthResponse {
  accessToken?: string;
  refreshToken?: string;
  user?: unknown;
  [key: string]: unknown;
}

export interface TrainJobRequest {
  [key: string]: unknown;
}

export interface TrainJobResponse {
  id?: string;
  [key: string]: unknown;
}

export interface JobStatusResponse {
  id?: string;
  status?: unknown;
  [key: string]: unknown;
}

export interface DatasetResponse {
  id?: string;
  name?: string;
  [key: string]: unknown;
}

export interface DatasetListResponse {
  datasets?: DatasetResponse[];
  [key: string]: unknown;
}

export interface ModelResponse {
  id?: string;
  [key: string]: unknown;
}

export interface ModelListResponse {
  models?: ModelResponse[];
  [key: string]: unknown;
}

export interface DeployModelResponse {
  [key: string]: unknown;
}

export interface EvalResponse {
  modelId?: string;
  [key: string]: unknown;
}

export interface CheckpointResponse {
  id?: string;
  [key: string]: unknown;
}

export interface CheckpointListResponse {
  checkpoints?: CheckpointResponse[];
  [key: string]: unknown;
}

export interface CheckpointDownloadRequest {
  [key: string]: unknown;
}

export interface CheckpointDownloadResponse {
  [key: string]: unknown;
}

export interface SettingsResponse {
  [key: string]: unknown;
}

export interface UpdateSettingsRequest {
  [key: string]: unknown;
}

export interface VerifyApiKeyRequest {
  [key: string]: unknown;
}

export interface VerifyApiKeyResponse {
  [key: string]: unknown;
}

export interface SystemStatusResponse {
  [key: string]: unknown;
}

export interface GPUStatusResponse {
  [key: string]: unknown;
}

export type TrainingStreamEventType =
  | 'training.step'
  | 'training.completed'
  | 'training.failed'
  | 'eval.result'
  | 'eval.completed'
  | 'deploy.live';

export interface TrainingStreamEvent {
  type: TrainingStreamEventType;
  payload?: unknown;
  [key: string]: unknown;
}

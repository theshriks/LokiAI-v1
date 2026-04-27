import { create } from 'zustand';
import { getJobStatus, trainJob } from '../api/jobs';
import { normalizeApiError } from '../api/client';
import { useUIStore } from './uiStore';
import type { JobStatusResponse, TrainJobRequest, TrainJobResponse, TrainingStreamEvent } from '../types/api';

interface JobState {
  activeJobs: Record<string, JobStatusResponse>;
  jobHistory: JobStatusResponse[];
  startJob: (payload: TrainJobRequest) => Promise<TrainJobResponse>;
  fetchJobStatus: (id: string) => Promise<JobStatusResponse>;
  updateFromWebSocket: (event: TrainingStreamEvent) => void;
}

const JOB_ACTION_KEY = 'jobs';

export const useJobStore = create<JobState>((set, get) => ({
  activeJobs: {},
  jobHistory: [],
  startJob: async (payload) => {
    const ui = useUIStore.getState();
    ui.setLoading(JOB_ACTION_KEY, true);
    ui.clearError(JOB_ACTION_KEY);

    try {
      const response = await trainJob(payload);
      if (response.id) {
        const status = await get().fetchJobStatus(response.id);
        set((state) => ({
          activeJobs: { ...state.activeJobs, [response.id as string]: status },
        }));
      }
      return response;
    } catch (error) {
      const normalized = normalizeApiError(error);
      ui.setError(JOB_ACTION_KEY, normalized.message);
      throw normalized;
    } finally {
      ui.setLoading(JOB_ACTION_KEY, false);
    }
  },
  fetchJobStatus: async (id) => {
    const ui = useUIStore.getState();
    ui.setLoading(`${JOB_ACTION_KEY}:status:${id}`, true);
    ui.clearError(`${JOB_ACTION_KEY}:status:${id}`);

    try {
      const response = await getJobStatus(id);
      set((state) => ({
        activeJobs: { ...state.activeJobs, [id]: response },
      }));
      return response;
    } catch (error) {
      const normalized = normalizeApiError(error);
      ui.setError(`${JOB_ACTION_KEY}:status:${id}`, normalized.message);
      throw normalized;
    } finally {
      ui.setLoading(`${JOB_ACTION_KEY}:status:${id}`, false);
    }
  },
  updateFromWebSocket: (event) => {
    const payload =
      typeof event.payload === 'object' && event.payload !== null
        ? (event.payload as Record<string, unknown>)
        : null;
    const jobIdValue = payload?.jobId;
    if (typeof jobIdValue !== 'string') {
      return;
    }

    set((state) => {
      const prior = state.activeJobs[jobIdValue] ?? { id: jobIdValue };
      const nextStatus: JobStatusResponse = {
        ...prior,
        ...(payload as JobStatusResponse),
      };

      return {
        activeJobs: {
          ...state.activeJobs,
          [jobIdValue]: nextStatus,
        },
        jobHistory: [
          nextStatus,
          ...state.jobHistory.filter((job) => job.id !== jobIdValue),
        ],
      };
    });
  },
}));

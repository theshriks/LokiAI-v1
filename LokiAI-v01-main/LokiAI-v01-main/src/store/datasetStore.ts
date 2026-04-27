import { create } from 'zustand';
import { getDatasets, uploadDataset } from '../api/datasets';
import { normalizeApiError } from '../api/client';
import { useUIStore } from './uiStore';
import type { DatasetResponse } from '../types/api';

interface DatasetState {
  datasets: DatasetResponse[];
  uploadProgress: number;
  uploadDataset: (formData: FormData) => Promise<DatasetResponse>;
  fetchDatasets: () => Promise<DatasetResponse[]>;
}

const DATASET_ACTION_KEY = 'datasets';

export const useDatasetStore = create<DatasetState>((set) => ({
  datasets: [],
  uploadProgress: 0,
  uploadDataset: async (formData) => {
    const ui = useUIStore.getState();
    ui.setLoading(`${DATASET_ACTION_KEY}:upload`, true);
    ui.clearError(`${DATASET_ACTION_KEY}:upload`);
    set({ uploadProgress: 0 });

    try {
      const response = await uploadDataset(formData);
      set((state) => ({
        datasets: [response, ...state.datasets.filter((item) => item.id !== response.id)],
        uploadProgress: 100,
      }));
      return response;
    } catch (error) {
      const normalized = normalizeApiError(error);
      ui.setError(`${DATASET_ACTION_KEY}:upload`, normalized.message);
      throw normalized;
    } finally {
      ui.setLoading(`${DATASET_ACTION_KEY}:upload`, false);
    }
  },
  fetchDatasets: async () => {
    const ui = useUIStore.getState();
    ui.setLoading(DATASET_ACTION_KEY, true);
    ui.clearError(DATASET_ACTION_KEY);

    try {
      const response = await getDatasets();
      const datasets = Array.isArray(response.datasets) ? response.datasets : [];
      set({ datasets });
      return datasets;
    } catch (error) {
      const normalized = normalizeApiError(error);
      ui.setError(DATASET_ACTION_KEY, normalized.message);
      throw normalized;
    } finally {
      ui.setLoading(DATASET_ACTION_KEY, false);
    }
  },
}));

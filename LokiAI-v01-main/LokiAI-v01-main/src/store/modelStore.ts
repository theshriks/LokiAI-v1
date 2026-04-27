import { create } from 'zustand';
import { deployModel, getModels } from '../api/models';
import { normalizeApiError } from '../api/client';
import { useUIStore } from './uiStore';
import type { DeployModelResponse, ModelResponse } from '../types/api';

interface ModelState {
  models: ModelResponse[];
  selectedModel: ModelResponse | null;
  fetchModels: () => Promise<ModelResponse[]>;
  deployModel: (id: string) => Promise<DeployModelResponse>;
  setSelectedModel: (model: ModelResponse | null) => void;
}

const MODEL_ACTION_KEY = 'models';

export const useModelStore = create<ModelState>((set) => ({
  models: [],
  selectedModel: null,
  fetchModels: async () => {
    const ui = useUIStore.getState();
    ui.setLoading(MODEL_ACTION_KEY, true);
    ui.clearError(MODEL_ACTION_KEY);

    try {
      const response = await getModels();
      const models = Array.isArray(response.models) ? response.models : [];
      set({ models });
      return models;
    } catch (error) {
      const normalized = normalizeApiError(error);
      ui.setError(MODEL_ACTION_KEY, normalized.message);
      throw normalized;
    } finally {
      ui.setLoading(MODEL_ACTION_KEY, false);
    }
  },
  deployModel: async (id) => {
    const ui = useUIStore.getState();
    ui.setLoading(`${MODEL_ACTION_KEY}:deploy:${id}`, true);
    ui.clearError(`${MODEL_ACTION_KEY}:deploy:${id}`);

    try {
      return await deployModel(id);
    } catch (error) {
      const normalized = normalizeApiError(error);
      ui.setError(`${MODEL_ACTION_KEY}:deploy:${id}`, normalized.message);
      throw normalized;
    } finally {
      ui.setLoading(`${MODEL_ACTION_KEY}:deploy:${id}`, false);
    }
  },
  setSelectedModel: (model) => set({ selectedModel: model }),
}));

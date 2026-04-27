import { create } from 'zustand';

interface UIState {
  loading: Record<string, boolean>;
  errors: Record<string, string | null>;
  setLoading: (key: string, isLoading: boolean) => void;
  setError: (key: string, message: string | null) => void;
  clearError: (key: string) => void;
}

export const useUIStore = create<UIState>((set) => ({
  loading: {},
  errors: {},
  setLoading: (key, isLoading) =>
    set((state) => ({ loading: { ...state.loading, [key]: isLoading } })),
  setError: (key, message) => set((state) => ({ errors: { ...state.errors, [key]: message } })),
  clearError: (key) =>
    set((state) => ({
      errors: {
        ...state.errors,
        [key]: null,
      },
    })),
}));

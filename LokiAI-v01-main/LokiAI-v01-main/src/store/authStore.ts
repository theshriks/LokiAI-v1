import { create } from 'zustand';
import { login, refresh, signup } from '../api/auth';
import { configureApiClient } from '../api/client';
import { clearStoredSession, loadStoredSession, saveStoredSession } from '../lib/storage';
import type { AuthRequest, AuthResponse } from '../types/api';

interface AuthState {
  user: unknown | null;
  accessToken: string | null;
  refreshTokenValue: string | null;
  login: (payload: AuthRequest) => Promise<void>;
  signup: (payload: AuthRequest) => Promise<void>;
  logout: () => void;
  refreshToken: () => Promise<string | null>;
}

const initialSession = loadStoredSession();

function deriveSession(response: AuthResponse): {
  user: unknown | null;
  accessToken: string | null;
  refreshToken: string | null;
} {
  return {
    user: response.user ?? null,
    accessToken: typeof response.accessToken === 'string' ? response.accessToken : null,
    refreshToken: typeof response.refreshToken === 'string' ? response.refreshToken : null,
  };
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: initialSession.user,
  accessToken: initialSession.accessToken,
  refreshTokenValue: initialSession.refreshToken,
  login: async (payload) => {
    const response = await login(payload);
    const session = deriveSession(response);
    set({
      user: session.user,
      accessToken: session.accessToken,
      refreshTokenValue: session.refreshToken,
    });
    saveStoredSession(session);
  },
  signup: async (payload) => {
    const response = await signup(payload);
    const session = deriveSession(response);
    set({
      user: session.user,
      accessToken: session.accessToken,
      refreshTokenValue: session.refreshToken,
    });
    saveStoredSession(session);
  },
  logout: () => {
    set({ user: null, accessToken: null, refreshTokenValue: null });
    clearStoredSession();
  },
  refreshToken: async () => {
    const currentRefreshToken = get().refreshTokenValue;
    if (!currentRefreshToken) {
      get().logout();
      return null;
    }

    try {
      const response = await refresh({ refreshToken: currentRefreshToken });
      const session = deriveSession(response);
      const nextRefreshToken = session.refreshToken ?? currentRefreshToken;

      set({
        user: session.user,
        accessToken: session.accessToken,
        refreshTokenValue: nextRefreshToken,
      });

      saveStoredSession({
        user: session.user,
        accessToken: session.accessToken,
        refreshToken: nextRefreshToken,
      });

      return session.accessToken;
    } catch {
      get().logout();
      return null;
    }
  },
}));

configureApiClient({
  getAccessToken: () => useAuthStore.getState().accessToken,
  onUnauthorized: () => useAuthStore.getState().refreshToken(),
});

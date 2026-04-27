import { useEffect } from 'react';
import { useJobStore } from '../store/jobStore';
import type { TrainingStreamEvent, TrainingStreamEventType } from '../types/api';

const SUPPORTED_EVENT_TYPES: ReadonlySet<TrainingStreamEventType> = new Set([
  'training.step',
  'training.completed',
  'training.failed',
  'eval.result',
  'eval.completed',
  'deploy.live',
]);

interface UseTrainingStreamOptions {
  enabled?: boolean;
  reconnectDelayMs?: number;
}

function parseEvent(raw: string): TrainingStreamEvent | null {
  const parsed: unknown = JSON.parse(raw);
  if (typeof parsed !== 'object' || parsed === null) {
    return null;
  }

  const event = parsed as Record<string, unknown>;
  if (typeof event.type !== 'string') {
    return null;
  }

  if (!SUPPORTED_EVENT_TYPES.has(event.type as TrainingStreamEventType)) {
    return null;
  }

  return {
    ...(event as TrainingStreamEvent),
    type: event.type as TrainingStreamEventType,
  };
}

export function useTrainingStream(options?: UseTrainingStreamOptions): void {
  const enabled = options?.enabled ?? true;
  const reconnectDelayMs = options?.reconnectDelayMs ?? 2000;

  useEffect(() => {
    if (!enabled) {
      return;
    }

    const wsBaseUrl = import.meta.env.VITE_WS_BASE_URL as string | undefined;
    if (!wsBaseUrl) {
      return;
    }

    const updateFromWebSocket = useJobStore.getState().updateFromWebSocket;
    let socket: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let shouldReconnect = true;

    const connect = () => {
      socket = new WebSocket(wsBaseUrl);

      socket.onopen = () => {
        if (reconnectTimer) {
          clearTimeout(reconnectTimer);
          reconnectTimer = null;
        }
      };

      socket.onmessage = (event) => {
        if (typeof event.data !== 'string') {
          return;
        }

        try {
          const parsed = parseEvent(event.data);
          if (parsed) {
            updateFromWebSocket(parsed);
          }
        } catch {
          // Ignore malformed JSON events from stream.
        }
      };

      socket.onerror = () => {
        if (socket && socket.readyState === WebSocket.OPEN) {
          socket.close();
        }
      };

      socket.onclose = () => {
        if (!shouldReconnect) {
          return;
        }

        reconnectTimer = setTimeout(connect, reconnectDelayMs);
      };
    };

    connect();

    return () => {
      shouldReconnect = false;
      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
      }
      if (socket && socket.readyState === WebSocket.OPEN) {
        socket.close();
      }
    };
  }, [enabled, reconnectDelayMs]);
}

/**
 * IndexedDB Service
 * Client-side persistence for drafts, temporary logs, and UI recovery
 * 
 * IMPORTANT: IndexedDB is NEVER the source of truth.
 * It's used for:
 * - Draft workflows (unsaved changes)
 * - Unsaved node configurations
 * - Temporary execution logs (cache)
 * - UI state recovery after refresh
 */

const DB_NAME = 'flowengine';
const DB_VERSION = 1;

// Store names
const STORES = {
    DRAFTS: 'drafts',
    NODE_CONFIGS: 'nodeConfigs',
    EXECUTION_LOGS: 'executionLogs',
    UI_STATE: 'uiState',
    AI_SESSIONS: 'aiSessions',
} as const;

type StoreName = typeof STORES[keyof typeof STORES];

// Draft workflow stored in IndexedDB
export interface DraftWorkflow {
    id: string; // Same as workflow ID, or 'new' for unsaved
    name: string;
    nodes: unknown[];
    edges: unknown[];
    lastModified: number;
    isDirty: boolean;
    autoSave: boolean;
}

// Unsaved node configuration
export interface DraftNodeConfig {
    id: string;
    workflowId: string;
    nodeId: string;
    config: Record<string, unknown>;
    lastModified: number;
}

// Cached execution log
export interface CachedExecutionLog {
    id: string;
    workflowId: string;
    data: unknown;
    cachedAt: number;
    expiresAt: number;
}

// UI State for recovery
export interface UIState {
    key: string;
    value: unknown;
    updatedAt: number;
}

// AI Chat session persistence
export interface AISessionData {
    id: string;
    messages: unknown[];
    currentWorkflow?: unknown;
    updatedAt: number;
}

class IndexedDBService {
    private db: IDBDatabase | null = null;
    private initPromise: Promise<void> | null = null;

    /**
     * Initialize the database
     */
    async init(): Promise<void> {
        if (this.db) return;

        if (this.initPromise) {
            return this.initPromise;
        }

        this.initPromise = new Promise((resolve, reject) => {
            if (typeof indexedDB === 'undefined') {
                console.warn('IndexedDB not available - running in memory mode');
                resolve();
                return;
            }

            const request = indexedDB.open(DB_NAME, DB_VERSION);

            request.onerror = () => {
                console.error('Failed to open IndexedDB:', request.error);
                reject(request.error);
            };

            request.onsuccess = () => {
                this.db = request.result;
                console.log('IndexedDB initialized successfully');
                resolve();
            };

            request.onupgradeneeded = (event) => {
                const db = (event.target as IDBOpenDBRequest).result;

                // Create stores with indexes
                if (!db.objectStoreNames.contains(STORES.DRAFTS)) {
                    const draftsStore = db.createObjectStore(STORES.DRAFTS, { keyPath: 'id' });
                    draftsStore.createIndex('lastModified', 'lastModified');
                }

                if (!db.objectStoreNames.contains(STORES.NODE_CONFIGS)) {
                    const nodeConfigStore = db.createObjectStore(STORES.NODE_CONFIGS, { keyPath: 'id' });
                    nodeConfigStore.createIndex('workflowId', 'workflowId');
                    nodeConfigStore.createIndex('nodeId', 'nodeId');
                }

                if (!db.objectStoreNames.contains(STORES.EXECUTION_LOGS)) {
                    const logsStore = db.createObjectStore(STORES.EXECUTION_LOGS, { keyPath: 'id' });
                    logsStore.createIndex('workflowId', 'workflowId');
                    logsStore.createIndex('expiresAt', 'expiresAt');
                }

                if (!db.objectStoreNames.contains(STORES.UI_STATE)) {
                    db.createObjectStore(STORES.UI_STATE, { keyPath: 'key' });
                }

                if (!db.objectStoreNames.contains(STORES.AI_SESSIONS)) {
                    const aiStore = db.createObjectStore(STORES.AI_SESSIONS, { keyPath: 'id' });
                    aiStore.createIndex('updatedAt', 'updatedAt');
                }

                console.log('IndexedDB schema created/upgraded');
            };
        });

        return this.initPromise;
    }

    /**
     * Check if database is available
     */
    isAvailable(): boolean {
        return this.db !== null;
    }

    // ============================================================================
    // DRAFT WORKFLOWS
    // ============================================================================

    /**
     * Save a draft workflow
     */
    async saveDraft(draft: DraftWorkflow): Promise<void> {
        await this.init();
        if (!this.db) return;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.DRAFTS, 'readwrite');
            const store = tx.objectStore(STORES.DRAFTS);

            const request = store.put({
                ...draft,
                lastModified: Date.now(),
            });

            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * Get a draft workflow by ID
     */
    async getDraft(id: string): Promise<DraftWorkflow | null> {
        await this.init();
        if (!this.db) return null;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.DRAFTS, 'readonly');
            const store = tx.objectStore(STORES.DRAFTS);
            const request = store.get(id);

            request.onsuccess = () => resolve(request.result || null);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * Get all drafts
     */
    async getAllDrafts(): Promise<DraftWorkflow[]> {
        await this.init();
        if (!this.db) return [];

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.DRAFTS, 'readonly');
            const store = tx.objectStore(STORES.DRAFTS);
            const request = store.getAll();

            request.onsuccess = () => resolve(request.result || []);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * Delete a draft
     */
    async deleteDraft(id: string): Promise<void> {
        await this.init();
        if (!this.db) return;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.DRAFTS, 'readwrite');
            const store = tx.objectStore(STORES.DRAFTS);
            const request = store.delete(id);

            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * Check if there's a dirty draft
     */
    async hasDirtyDraft(id: string): Promise<boolean> {
        const draft = await this.getDraft(id);
        return draft?.isDirty ?? false;
    }

    // ============================================================================
    // EXECUTION LOGS (Cache)
    // ============================================================================

    /**
     * Cache execution log
     */
    async cacheExecutionLog(log: CachedExecutionLog): Promise<void> {
        await this.init();
        if (!this.db) return;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.EXECUTION_LOGS, 'readwrite');
            const store = tx.objectStore(STORES.EXECUTION_LOGS);

            const request = store.put({
                ...log,
                cachedAt: Date.now(),
                expiresAt: log.expiresAt || Date.now() + 3600000, // 1 hour default
            });

            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * Get cached execution log
     */
    async getCachedExecutionLog(id: string): Promise<CachedExecutionLog | null> {
        await this.init();
        if (!this.db) return null;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.EXECUTION_LOGS, 'readonly');
            const store = tx.objectStore(STORES.EXECUTION_LOGS);
            const request = store.get(id);

            request.onsuccess = () => {
                const result = request.result;
                // Check if expired
                if (result && result.expiresAt < Date.now()) {
                    this.clearExpiredLogs();
                    resolve(null);
                } else {
                    resolve(result || null);
                }
            };
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * Clear expired logs
     */
    async clearExpiredLogs(): Promise<void> {
        await this.init();
        if (!this.db) return;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.EXECUTION_LOGS, 'readwrite');
            const store = tx.objectStore(STORES.EXECUTION_LOGS);
            const index = store.index('expiresAt');
            const range = IDBKeyRange.upperBound(Date.now());
            const request = index.openCursor(range);

            request.onsuccess = (event) => {
                const cursor = (event.target as IDBRequest).result;
                if (cursor) {
                    cursor.delete();
                    cursor.continue();
                } else {
                    resolve();
                }
            };
            request.onerror = () => reject(request.error);
        });
    }

    // ============================================================================
    // UI STATE
    // ============================================================================

    /**
     * Save UI state
     */
    async saveUIState(key: string, value: unknown): Promise<void> {
        await this.init();
        if (!this.db) return;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.UI_STATE, 'readwrite');
            const store = tx.objectStore(STORES.UI_STATE);

            const request = store.put({
                key,
                value,
                updatedAt: Date.now(),
            });

            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * Get UI state
     */
    async getUIState<T = unknown>(key: string): Promise<T | null> {
        await this.init();
        if (!this.db) return null;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.UI_STATE, 'readonly');
            const store = tx.objectStore(STORES.UI_STATE);
            const request = store.get(key);

            request.onsuccess = () => resolve(request.result?.value ?? null);
            request.onerror = () => reject(request.error);
        });
    }

    // ============================================================================
    // AI SESSIONS
    // ============================================================================

    /**
     * Save AI session
     */
    async saveAISession(session: AISessionData): Promise<void> {
        await this.init();
        if (!this.db) return;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.AI_SESSIONS, 'readwrite');
            const store = tx.objectStore(STORES.AI_SESSIONS);

            const request = store.put({
                ...session,
                updatedAt: Date.now(),
            });

            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * Get AI session
     */
    async getAISession(id: string): Promise<AISessionData | null> {
        await this.init();
        if (!this.db) return null;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.AI_SESSIONS, 'readonly');
            const store = tx.objectStore(STORES.AI_SESSIONS);
            const request = store.get(id);

            request.onsuccess = () => resolve(request.result || null);
            request.onerror = () => reject(request.error);
        });
    }

    /**
     * Get latest AI session
     */
    async getLatestAISession(): Promise<AISessionData | null> {
        await this.init();
        if (!this.db) return null;

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(STORES.AI_SESSIONS, 'readonly');
            const store = tx.objectStore(STORES.AI_SESSIONS);
            const index = store.index('updatedAt');
            const request = index.openCursor(null, 'prev');

            request.onsuccess = () => {
                const cursor = request.result;
                resolve(cursor?.value || null);
            };
            request.onerror = () => reject(request.error);
        });
    }

    // ============================================================================
    // UTILITIES
    // ============================================================================

    /**
     * Clear all data (for testing or user request)
     */
    async clearAll(): Promise<void> {
        await this.init();
        if (!this.db) return;

        const storeNames = Object.values(STORES);

        return new Promise((resolve, reject) => {
            const tx = this.db!.transaction(storeNames, 'readwrite');

            storeNames.forEach(storeName => {
                tx.objectStore(storeName).clear();
            });

            tx.oncomplete = () => resolve();
            tx.onerror = () => reject(tx.error);
        });
    }

    /**
     * Close database connection
     */
    close(): void {
        if (this.db) {
            this.db.close();
            this.db = null;
            this.initPromise = null;
        }
    }
}

// Singleton instance
export const indexedDBService = new IndexedDBService();

// Initialize on import
if (typeof window !== 'undefined') {
    indexedDBService.init().catch(err => {
        console.warn('Failed to initialize IndexedDB:', err);
    });
}

export default indexedDBService;

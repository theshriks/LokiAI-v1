/**
 * CANONICAL EXECUTION TYPES
 * Single source of truth for execution tracking
 */

// ============================================================================
// EXECUTION STATUS
// ============================================================================

export enum ExecutionStatus {
    PENDING = 'PENDING',
    QUEUED = 'QUEUED',
    RUNNING = 'RUNNING',
    COMPLETED = 'COMPLETED',
    FAILED = 'FAILED',
    CANCELLED = 'CANCELLED',
    TIMED_OUT = 'TIMED_OUT',
}

// ============================================================================
// EXECUTION RECORDS
// ============================================================================

export interface Execution {
    id: string;
    workflowId: string;
    workflowVersionId: string;
    status: ExecutionStatus;
    triggerData?: unknown;
    result?: unknown;
    error?: ExecutionError;
    startTime: Date | string;
    endTime?: Date | string;
    duration?: number; // ms
    steps: ExecutionStep[];
}

export interface ExecutionStep {
    id: string;
    executionId: string;
    nodeId: string;
    nodeType: string;
    status: StepStatus;
    input?: unknown;
    output?: unknown;
    error?: string;
    startTime: Date | string;
    endTime?: Date | string;
    duration?: number; // ms
    retryCount: number;
}

export enum StepStatus {
    PENDING = 'PENDING',
    RUNNING = 'RUNNING',
    COMPLETED = 'COMPLETED',
    FAILED = 'FAILED',
    SKIPPED = 'SKIPPED',
    WAITING = 'WAITING',
}

export interface ExecutionError {
    code: string;
    message: string;
    nodeId?: string;
    stack?: string;
}

// ============================================================================
// EXECUTION LOG (for frontend display)
// ============================================================================

export interface ExecutionLog {
    id: string;
    workflowId: string;
    workflowName?: string;
    startTime: string;
    endTime?: string;
    duration: number; // ms
    status: 'SUCCESS' | 'FAILURE' | 'RUNNING' | 'PENDING';
    trigger: string;
    nodeCount?: number;
    errorMessage?: string;
}

// ============================================================================
// QUEUE JOB TYPES
// ============================================================================

export interface QueueJob {
    id: string;
    name: string;
    data: JobData;
    opts: JobOptions;
    status: JobStatus;
    createdAt: Date | string;
    processedAt?: Date | string;
    finishedAt?: Date | string;
    failedReason?: string;
    attemptsMade: number;
}

export interface JobData {
    executionId: string;
    workflowId: string;
    workflowVersionId: string;
    nodeId: string;
    input: unknown;
    depth: number;
    retryCount: number;
}

export interface JobOptions {
    jobId?: string;
    delay?: number;
    attempts?: number;
    backoff?: {
        type: 'exponential' | 'fixed';
        delay: number;
    };
    removeOnComplete?: boolean;
    removeOnFail?: boolean;
    timeout?: number;
}

export enum JobStatus {
    WAITING = 'waiting',
    ACTIVE = 'active',
    COMPLETED = 'completed',
    FAILED = 'failed',
    DELAYED = 'delayed',
}

// ============================================================================
// EXECUTION EVENTS (for real-time updates)
// ============================================================================

export type ExecutionEvent =
    | { type: 'execution:started'; executionId: string; workflowId: string }
    | { type: 'execution:completed'; executionId: string; result: unknown }
    | { type: 'execution:failed'; executionId: string; error: ExecutionError }
    | { type: 'step:started'; executionId: string; nodeId: string }
    | { type: 'step:completed'; executionId: string; nodeId: string; output: unknown }
    | { type: 'step:failed'; executionId: string; nodeId: string; error: string };

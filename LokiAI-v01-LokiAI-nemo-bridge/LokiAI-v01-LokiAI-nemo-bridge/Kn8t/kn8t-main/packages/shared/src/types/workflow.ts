/**
 * CANONICAL WORKFLOW SCHEMA
 * Single source of truth for all workflow types
 * Used by: Frontend, Backend, Worker, AI Agent
 */

// ============================================================================
// CORE WORKFLOW TYPES
// ============================================================================

export interface Workflow {
    id: string;
    name: string;
    description?: string;
    active: boolean;
    version: number;
    nodes: WorkflowNode[];
    edges: WorkflowEdge[];
    settings?: WorkflowSettings;
    metadata?: WorkflowMetadata;
    createdAt: Date | string;
    updatedAt: Date | string;
}

export interface WorkflowSettings {
    timezone?: string;
    errorHandling?: 'stop' | 'continue' | 'retry';
    maxRetries?: number;
    retryDelayMs?: number;
    maxExecutionTimeMs?: number;
    maxDepth?: number; // Prevents infinite loops
    maxNodes?: number; // Limits workflow complexity
}

export interface WorkflowMetadata {
    createdBy?: string;
    tags?: string[];
    environment?: 'development' | 'staging' | 'production';
}

export interface WorkflowNode {
    id: string;
    type: string;
    position: { x: number; y: number };
    data: NodeData;
}

export interface NodeData {
    label: string;
    type: string;
    description?: string;
    config: Record<string, unknown>;
    credentials?: string; // Reference to credential ID
    status?: NodeExecutionStatus;
    errorMessage?: string;
    version?: string;
}

export type NodeExecutionStatus = 'idle' | 'running' | 'success' | 'error' | 'skipped';

export interface WorkflowEdge {
    id: string;
    source: string;
    target: string;
    sourceHandle?: string;
    targetHandle?: string;
    label?: string;
    condition?: EdgeCondition;
}

export interface EdgeCondition {
    field: string;
    operator: 'equals' | 'not_equals' | 'contains' | 'gt' | 'lt' | 'gte' | 'lte' | 'exists' | 'not_exists';
    value: unknown;
}

// ============================================================================
// WORKFLOW VERSION (for persistence layer)
// ============================================================================

export interface WorkflowVersion {
    id: string;
    workflowId: string;
    version: number;
    definition: WorkflowDefinition;
    isActive: boolean;
    createdAt: Date | string;
    changelog?: string;
}

export interface WorkflowDefinition {
    nodes: WorkflowNode[];
    edges: WorkflowEdge[];
    settings?: WorkflowSettings;
}

// ============================================================================
// WORKFLOW STATUS & DISPLAY
// ============================================================================

export enum WorkflowStatus {
    ACTIVE = 'ACTIVE',
    INACTIVE = 'INACTIVE',
    DRAFT = 'DRAFT',
    ERROR = 'ERROR',
}

export interface WorkflowListItem {
    id: string;
    name: string;
    description?: string;
    active: boolean;
    status: WorkflowStatus;
    lastRun?: string;
    lastEdited: string;
    createdAt?: string;
    updatedAt?: string;
    stats: {
        success: number;
        failure: number;
    };
    tags: string[];
}

// ============================================================================
// ENVIRONMENT & VIEW STATE
// ============================================================================

export enum Environment {
    DEV = 'Development',
    STAGING = 'Staging',
    PROD = 'Production',
}

export enum ViewState {
    DASHBOARD = 'DASHBOARD',
    WORKFLOWS = 'WORKFLOWS',
    EDITOR = 'EDITOR',
    EXECUTIONS = 'EXECUTIONS',
    SETTINGS = 'SETTINGS',
    AI_ASSISTANT = 'AI_ASSISTANT',
}

export type EditorMode = 'VISUAL' | 'JSON' | 'AI';

// ============================================================================
// VALIDATION LIMITS (Safety)
// ============================================================================

export const WORKFLOW_LIMITS = {
    MAX_NODES: 100,
    MAX_EDGES: 200,
    MAX_DEPTH: 50, // Maximum execution depth to prevent infinite loops
    MAX_EXECUTION_TIME_MS: 300000, // 5 minutes
    MAX_WORKFLOW_SIZE_BYTES: 1048576, // 1MB
    MAX_NODE_CONFIG_SIZE_BYTES: 65536, // 64KB
} as const;

// ============================================================================
// VALIDATION
// ============================================================================

export interface ValidationError {
    path: string;
    message: string;
    code: string;
}

export interface ValidationResult {
    valid: boolean;
    errors: ValidationError[];
}

export function validateWorkflowLimits(workflow: Workflow): ValidationResult {
    const errors: ValidationError[] = [];

    if (workflow.nodes.length > WORKFLOW_LIMITS.MAX_NODES) {
        errors.push({
            path: 'nodes',
            message: `Workflow exceeds maximum node count (${WORKFLOW_LIMITS.MAX_NODES})`,
            code: 'MAX_NODES_EXCEEDED',
        });
    }

    if (workflow.edges.length > WORKFLOW_LIMITS.MAX_EDGES) {
        errors.push({
            path: 'edges',
            message: `Workflow exceeds maximum edge count (${WORKFLOW_LIMITS.MAX_EDGES})`,
            code: 'MAX_EDGES_EXCEEDED',
        });
    }

    // Check for size
    const size = JSON.stringify(workflow).length;
    if (size > WORKFLOW_LIMITS.MAX_WORKFLOW_SIZE_BYTES) {
        errors.push({
            path: '',
            message: `Workflow exceeds maximum size (${WORKFLOW_LIMITS.MAX_WORKFLOW_SIZE_BYTES} bytes)`,
            code: 'MAX_SIZE_EXCEEDED',
        });
    }

    return { valid: errors.length === 0, errors };
}

// ============================================================================
// GRAPH UTILITIES (Cycle Detection)
// ============================================================================

export interface CycleDetectionResult {
    hasCycle: boolean;
    cyclePath?: string[];
}

export function detectCycles(nodes: WorkflowNode[], edges: WorkflowEdge[]): CycleDetectionResult {
    const adjacencyList = new Map<string, string[]>();

    // Build adjacency list
    nodes.forEach(node => adjacencyList.set(node.id, []));
    edges.forEach(edge => {
        const neighbors = adjacencyList.get(edge.source) || [];
        neighbors.push(edge.target);
        adjacencyList.set(edge.source, neighbors);
    });

    const visited = new Set<string>();
    const recursionStack = new Set<string>();
    const path: string[] = [];

    function dfs(nodeId: string): string[] | null {
        visited.add(nodeId);
        recursionStack.add(nodeId);
        path.push(nodeId);

        const neighbors = adjacencyList.get(nodeId) || [];
        for (const neighbor of neighbors) {
            if (!visited.has(neighbor)) {
                const cyclePath = dfs(neighbor);
                if (cyclePath) return cyclePath;
            } else if (recursionStack.has(neighbor)) {
                // Found cycle - return the cycle path
                const cycleStart = path.indexOf(neighbor);
                return [...path.slice(cycleStart), neighbor];
            }
        }

        path.pop();
        recursionStack.delete(nodeId);
        return null;
    }

    for (const node of nodes) {
        if (!visited.has(node.id)) {
            const cyclePath = dfs(node.id);
            if (cyclePath) {
                return { hasCycle: true, cyclePath };
            }
        }
    }

    return { hasCycle: false };
}

export function getStartNodes(nodes: WorkflowNode[], edges: WorkflowEdge[]): WorkflowNode[] {
    const targetNodeIds = new Set(edges.map(e => e.target));
    return nodes.filter(node => !targetNodeIds.has(node.id) || node.type.startsWith('trigger'));
}

export function getNextNodes(currentNodeId: string, nodes: WorkflowNode[], edges: WorkflowEdge[]): WorkflowNode[] {
    const outgoingEdges = edges.filter(e => e.source === currentNodeId);
    const targetIds = outgoingEdges.map(e => e.target);
    return nodes.filter(n => targetIds.includes(n.id));
}

export function calculateMaxDepth(nodes: WorkflowNode[], edges: WorkflowEdge[]): number {
    const adjacencyList = new Map<string, string[]>();
    nodes.forEach(node => adjacencyList.set(node.id, []));
    edges.forEach(edge => {
        const neighbors = adjacencyList.get(edge.source) || [];
        neighbors.push(edge.target);
        adjacencyList.set(edge.source, neighbors);
    });

    const memo = new Map<string, number>();

    function getDepth(nodeId: string, visited: Set<string>): number {
        if (visited.has(nodeId)) return 0; // Cycle detected, handled elsewhere
        if (memo.has(nodeId)) return memo.get(nodeId)!;

        const neighbors = adjacencyList.get(nodeId) || [];
        if (neighbors.length === 0) return 1;

        visited.add(nodeId);
        const maxChildDepth = Math.max(...neighbors.map(n => getDepth(n, visited)));
        visited.delete(nodeId);

        const depth = 1 + maxChildDepth;
        memo.set(nodeId, depth);
        return depth;
    }

    const startNodes = getStartNodes(nodes, edges);
    if (startNodes.length === 0) return 0;

    return Math.max(...startNodes.map(n => getDepth(n.id, new Set())));
}

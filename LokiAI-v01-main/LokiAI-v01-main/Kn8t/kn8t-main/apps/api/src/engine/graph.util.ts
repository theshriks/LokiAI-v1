/**
 * Graph Utilities
 * 
 * Workflow graph analysis functions for:
 * - Cycle detection
 * - Start node resolution
 * - Path finding
 * - Depth calculation
 */

export interface WorkflowNode {
    id: string;
    type: string;
    position: { x: number; y: number };
    data?: any;
}

export interface WorkflowEdge {
    id: string;
    source: string;
    target: string;
    sourceHandle?: string;
    targetHandle?: string;
}

export interface CycleDetectionResult {
    hasCycle: boolean;
    cyclePath?: string[];
}

export const WORKFLOW_LIMITS = {
    MAX_NODES: 100,
    MAX_EDGES: 200,
    MAX_DEPTH: 50,
    MAX_EXECUTION_TIME_MS: 300000,
    MAX_WORKFLOW_SIZE_BYTES: 1048576,
} as const;

/**
 * Detect cycles in the workflow graph using DFS
 */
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

/**
 * Get start nodes (nodes with no incoming edges or trigger types)
 */
export function getStartNodes(nodes: WorkflowNode[], edges: WorkflowEdge[]): WorkflowNode[] {
    const targetNodeIds = new Set(edges.map(e => e.target));
    return nodes.filter(node => !targetNodeIds.has(node.id) || node.type.startsWith('trigger'));
}

/**
 * Get next nodes from a given node
 */
export function getNextNodes(currentNodeId: string, nodes: WorkflowNode[], edges: WorkflowEdge[]): WorkflowNode[] {
    const outgoingEdges = edges.filter(e => e.source === currentNodeId);
    const targetIds = outgoingEdges.map(e => e.target);
    return nodes.filter(n => targetIds.includes(n.id));
}

/**
 * Get next nodes filtered by handle (for branching nodes like If/Else)
 */
export function getNextNodesByHandle(
    currentNodeId: string,
    handle: string,
    nodes: WorkflowNode[],
    edges: WorkflowEdge[]
): WorkflowNode[] {
    const outgoingEdges = edges.filter(e =>
        e.source === currentNodeId &&
        (e.sourceHandle === handle || (!e.sourceHandle && handle === 'default'))
    );
    const targetIds = outgoingEdges.map(e => e.target);
    return nodes.filter(n => targetIds.includes(n.id));
}

/**
 * Calculate the maximum depth of the workflow
 */
export function calculateMaxDepth(nodes: WorkflowNode[], edges: WorkflowEdge[]): number {
    if (nodes.length === 0) return 0;

    const adjacencyList = new Map<string, string[]>();
    nodes.forEach(node => adjacencyList.set(node.id, []));
    edges.forEach(edge => {
        const neighbors = adjacencyList.get(edge.source) || [];
        neighbors.push(edge.target);
        adjacencyList.set(edge.source, neighbors);
    });

    const memo = new Map<string, number>();

    function getDepth(nodeId: string, visited: Set<string>): number {
        if (visited.has(nodeId)) return 0; // Cycle - handled by detectCycles
        if (memo.has(nodeId)) return memo.get(nodeId)!;

        const neighbors = adjacencyList.get(nodeId) || [];
        if (neighbors.length === 0) return 1;

        visited.add(nodeId);
        const maxChildDepth = Math.max(...neighbors.map(n => getDepth(n, new Set(visited))));
        visited.delete(nodeId);

        const depth = 1 + maxChildDepth;
        memo.set(nodeId, depth);
        return depth;
    }

    const startNodes = getStartNodes(nodes, edges);
    if (startNodes.length === 0) {
        // If no start nodes, find nodes with no incoming edges
        const hasIncoming = new Set(edges.map(e => e.target));
        const noIncoming = nodes.filter(n => !hasIncoming.has(n.id));
        if (noIncoming.length === 0) return 1;
        return Math.max(...noIncoming.map(n => getDepth(n.id, new Set())));
    }

    return Math.max(...startNodes.map(n => getDepth(n.id, new Set())));
}

/**
 * Topological sort of nodes
 */
export function topologicalSort(nodes: WorkflowNode[], edges: WorkflowEdge[]): WorkflowNode[] {
    const inDegree = new Map<string, number>();
    const adjacencyList = new Map<string, string[]>();

    // Initialize
    nodes.forEach(node => {
        inDegree.set(node.id, 0);
        adjacencyList.set(node.id, []);
    });

    edges.forEach(edge => {
        adjacencyList.get(edge.source)?.push(edge.target);
        inDegree.set(edge.target, (inDegree.get(edge.target) || 0) + 1);
    });

    // Queue nodes with no incoming edges
    const queue: string[] = [];
    nodes.forEach(node => {
        if (inDegree.get(node.id) === 0) {
            queue.push(node.id);
        }
    });

    const result: WorkflowNode[] = [];
    const nodeMap = new Map(nodes.map(n => [n.id, n]));

    while (queue.length > 0) {
        const nodeId = queue.shift()!;
        const node = nodeMap.get(nodeId);
        if (node) result.push(node);

        const neighbors = adjacencyList.get(nodeId) || [];
        for (const neighbor of neighbors) {
            const newDegree = (inDegree.get(neighbor) || 0) - 1;
            inDegree.set(neighbor, newDegree);
            if (newDegree === 0) {
                queue.push(neighbor);
            }
        }
    }

    return result;
}

/**
 * Validate a single node's connections
 */
export function validateNodeConnections(
    nodeId: string,
    nodes: WorkflowNode[],
    edges: WorkflowEdge[]
): { valid: boolean; errors: string[] } {
    const errors: string[] = [];
    const node = nodes.find(n => n.id === nodeId);

    if (!node) {
        errors.push(`Node ${nodeId} not found`);
        return { valid: false, errors };
    }

    // Check if non-trigger nodes have inputs
    if (!node.type.startsWith('trigger')) {
        const hasInput = edges.some(e => e.target === nodeId);
        if (!hasInput) {
            errors.push(`Node "${node.data?.label || nodeId}" has no incoming connections`);
        }
    }

    return { valid: errors.length === 0, errors };
}

// For backward compatibility
export class GraphUtil {
    static getStartNodes = getStartNodes;
    static getNextNodes = getNextNodes;
    static detectCycles = detectCycles;
    static calculateMaxDepth = calculateMaxDepth;
}

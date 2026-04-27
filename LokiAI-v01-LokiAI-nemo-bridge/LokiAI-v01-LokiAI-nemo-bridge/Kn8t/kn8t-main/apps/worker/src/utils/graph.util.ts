import { WorkflowNode, WorkflowEdge } from '../types';

// Duplicated from API for now to avoid shared build step issues in this environment
export class WorkerGraphUtil {
    static getNextNodes(currentNodeId: string, nodes: WorkflowNode[], edges: WorkflowEdge[]): WorkflowNode[] {
        const outgoingEdges = edges.filter(e => e.source === currentNodeId);
        const targetIds = outgoingEdges.map(e => e.target);
        return nodes.filter(n => targetIds.includes(n.id));
    }
}

// Inlined types to avoid @flowengine/shared build dependency
export interface NodeInput {
    input: any;
    triggerData?: any;
    config: Record<string, any>;
    credentials?: Record<string, any>;
}

export interface NodeOutput {
    status: 'success' | 'failed';
    data?: any;
    error?: string;
    next?: string[];
}

export interface INode {
    type: string;
    version: string;
    label: string;
    description?: string;
    execute(context: NodeInput): Promise<NodeOutput>;
}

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
}

/**
 * AI AGENT TYPES
 * Types for AI workflow generation
 */

// ============================================================================
// AI WORKFLOW GENERATION
// ============================================================================

export interface AIWorkflowRequest {
    prompt: string;
    context?: AIContext;
    constraints?: AIConstraints;
}

export interface AIContext {
    existingWorkflow?: {
        nodes: unknown[];
        edges: unknown[];
    };
    availableCredentials?: string[];
    preferredNodeTypes?: string[];
}

export interface AIConstraints {
    maxNodes?: number;
    allowedNodeTypes?: string[];
    disallowedNodeTypes?: string[];
    mustIncludeNodeTypes?: string[];
}

export interface AIWorkflowResponse {
    success: boolean;
    workflow?: AIGeneratedWorkflow;
    error?: string;
    reasoning?: string;
    suggestedName?: string;
    suggestedDescription?: string;
}

export interface AIGeneratedWorkflow {
    nodes: AIGeneratedNode[];
    edges: AIGeneratedEdge[];
    explanation: string;
}

export interface AIGeneratedNode {
    id: string;
    type: string;
    position: { x: number; y: number };
    data: {
        label: string;
        type: string;
        config: Record<string, unknown>;
    };
}

export interface AIGeneratedEdge {
    id: string;
    source: string;
    target: string;
    sourceHandle?: string;
    targetHandle?: string;
}

// ============================================================================
// AI CHAT INTERFACE
// ============================================================================

export interface AIChatMessage {
    id: string;
    role: 'user' | 'assistant' | 'system';
    content: string;
    timestamp: Date | string;
    workflow?: AIGeneratedWorkflow;
    isLoading?: boolean;
}

export interface AIChatSession {
    id: string;
    messages: AIChatMessage[];
    currentWorkflow?: AIGeneratedWorkflow;
    createdAt: Date | string;
    updatedAt: Date | string;
}

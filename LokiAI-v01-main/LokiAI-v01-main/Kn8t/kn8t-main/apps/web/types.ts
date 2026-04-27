/**
 * Web App Types
 * 
 * Types used across the frontend application.
 * Core workflow types are re-exported from the shared package.
 */

// ============================================================================
// VIEW STATE & UI
// ============================================================================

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
// WORKFLOW TYPES
// ============================================================================

export enum WorkflowStatus {
  ACTIVE = 'ACTIVE',
  INACTIVE = 'INACTIVE',
  DRAFT = 'DRAFT',
  ERROR = 'ERROR',
}

export enum Environment {
  DEV = 'Development',
  STAGING = 'Staging',
  PROD = 'Production',
}

export interface Workflow {
  id: string;
  name: string;
  description?: string;
  active: boolean;
  status: WorkflowStatus;
  lastRun?: string;
  lastEdited: string;
  createdAt?: string;
  updatedAt?: string;
  versions?: WorkflowVersion[];
  stats: {
    success: number;
    failure: number;
  };
  tags: string[];
}

export interface WorkflowVersion {
  id: string;
  version: number;
  definition: WorkflowDefinition;
  isActive: boolean;
  createdAt: string;
}

export interface WorkflowDefinition {
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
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
  status?: 'idle' | 'running' | 'success' | 'error';
  errorMessage?: string;
  config: Record<string, any>;
}

export interface WorkflowEdge {
  id: string;
  source: string;
  target: string;
  sourceHandle?: string;
  targetHandle?: string;
}

// ============================================================================
// EXECUTION TYPES
// ============================================================================

export interface ExecutionLog {
  id: string;
  workflowId: string;
  startTime: string;
  duration: number; // ms
  status: 'SUCCESS' | 'FAILURE' | 'RUNNING';
  trigger: string;
}

export interface ExecutionStep {
  id: string;
  nodeId: string;
  nodeType: string;
  status: string;
  output?: any;
  error?: string;
  startTime: string;
  endTime?: string;
  duration?: number;
}

// ============================================================================
// AI TYPES
// ============================================================================

export interface AIWorkflowResponse {
  success: boolean;
  workflow?: {
    nodes: WorkflowNode[];
    edges: WorkflowEdge[];
    explanation: string;
  };
  error?: string;
  reasoning?: string;
  suggestedName?: string;
  suggestedDescription?: string;
}

export interface AIChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  workflow?: any;
  isLoading?: boolean;
  error?: string;
}
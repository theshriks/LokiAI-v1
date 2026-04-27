/**
 * CANONICAL NODE TYPES
 * Single source of truth for node execution interface
 * Used by: Backend Engine, Worker, AI Agent
 */

// ============================================================================
// NODE EXECUTION INTERFACE
// ============================================================================

export interface NodeInput {
    input: unknown; // Data from previous node
    triggerData?: unknown; // Data from the trigger (if applicable)
    config: Record<string, unknown>; // User configuration for this node
    credentials?: Record<string, unknown>; // Decrypted credentials
    executionContext: ExecutionContext;
}

export interface ExecutionContext {
    executionId: string;
    workflowId: string;
    workflowVersionId: string;
    nodeId: string;
    depth: number; // Current execution depth
    startTime: Date;
    timeout: number; // Timeout in ms
    retryCount: number;
    maxRetries: number;
}

export interface NodeOutput {
    status: 'success' | 'failed' | 'skipped';
    data?: unknown;
    error?: string;
    errorCode?: string;
    next?: string[]; // IDs of next nodes to execute (for branching)
    metadata?: NodeOutputMetadata;
}

export interface NodeOutputMetadata {
    executionTimeMs: number;
    bytesProcessed?: number;
    retryCount?: number;
}

export interface INode {
    type: string;
    version: string;
    label: string;
    description?: string;
    category: NodeCategory;
    configSchema: NodeConfigSchema;
    execute(context: NodeInput): Promise<NodeOutput>;
}

export type NodeCategory =
    | 'trigger'
    | 'action'
    | 'logic'
    | 'data'
    | 'communication'
    | 'integration'
    | 'utility';

// ============================================================================
// NODE CONFIGURATION SCHEMA (for dynamic UI generation)
// ============================================================================

export interface NodeConfigSchema {
    properties: Record<string, NodeConfigProperty>;
    required?: string[];
}

export interface NodeConfigProperty {
    type: 'string' | 'number' | 'boolean' | 'object' | 'array' | 'select' | 'code' | 'json' | 'credentials';
    label: string;
    description?: string;
    placeholder?: string;
    default?: unknown;
    validation?: PropertyValidation;
    options?: SelectOption[]; // For 'select' type
    credentialType?: string; // For 'credentials' type
}

export interface PropertyValidation {
    required?: boolean;
    min?: number;
    max?: number;
    minLength?: number;
    maxLength?: number;
    pattern?: string;
    patternMessage?: string;
}

export interface SelectOption {
    value: string;
    label: string;
}

// ============================================================================
// NODE TYPE DEFINITIONS (Registry)
// ============================================================================

export interface NodeTypeDefinition {
    type: string;
    label: string;
    description: string;
    category: NodeCategory;
    icon: string; // Icon name from lucide-react
    version: string;
    configSchema: NodeConfigSchema;
    inputs: PortDefinition[];
    outputs: PortDefinition[];
}

export interface PortDefinition {
    id: string;
    label: string;
    type: 'default' | 'success' | 'error' | 'true' | 'false';
}

// ============================================================================
// PREDEFINED NODE TYPES
// ============================================================================

export const NODE_TYPE_DEFINITIONS: NodeTypeDefinition[] = [
    // Triggers
    {
        type: 'trigger.webhook',
        label: 'Webhook',
        description: 'Trigger workflow on HTTP webhook request',
        category: 'trigger',
        icon: 'Webhook',
        version: '1.0.0',
        configSchema: {
            properties: {
                path: { type: 'string', label: 'Webhook Path', placeholder: '/my-webhook' },
                method: {
                    type: 'select',
                    label: 'HTTP Method',
                    options: [
                        { value: 'GET', label: 'GET' },
                        { value: 'POST', label: 'POST' },
                        { value: 'PUT', label: 'PUT' },
                        { value: 'DELETE', label: 'DELETE' },
                    ],
                    default: 'POST'
                },
                authentication: { type: 'boolean', label: 'Require Authentication', default: false },
            },
        },
        inputs: [],
        outputs: [{ id: 'default', label: 'Output', type: 'default' }],
    },
    {
        type: 'trigger.cron',
        label: 'Schedule',
        description: 'Trigger workflow on a schedule',
        category: 'trigger',
        icon: 'Clock',
        version: '1.0.0',
        configSchema: {
            properties: {
                expression: { type: 'string', label: 'Cron Expression', placeholder: '0 0 * * *' },
                timezone: { type: 'string', label: 'Timezone', default: 'UTC' },
            },
            required: ['expression'],
        },
        inputs: [],
        outputs: [{ id: 'default', label: 'Output', type: 'default' }],
    },
    // Actions
    {
        type: 'n.http',
        label: 'HTTP Request',
        description: 'Make HTTP requests to external APIs',
        category: 'action',
        icon: 'ArrowRightCircle',
        version: '1.0.0',
        configSchema: {
            properties: {
                url: { type: 'string', label: 'URL', placeholder: 'https://api.example.com', validation: { required: true } },
                method: {
                    type: 'select',
                    label: 'Method',
                    options: [
                        { value: 'GET', label: 'GET' },
                        { value: 'POST', label: 'POST' },
                        { value: 'PUT', label: 'PUT' },
                        { value: 'PATCH', label: 'PATCH' },
                        { value: 'DELETE', label: 'DELETE' },
                    ],
                    default: 'GET'
                },
                headers: { type: 'json', label: 'Headers', default: {} },
                body: { type: 'json', label: 'Request Body' },
                timeout: { type: 'number', label: 'Timeout (ms)', default: 30000 },
            },
            required: ['url'],
        },
        inputs: [{ id: 'input', label: 'Input', type: 'default' }],
        outputs: [{ id: 'default', label: 'Output', type: 'default' }],
    },
    {
        type: 'n.code',
        label: 'Code',
        description: 'Execute custom JavaScript code',
        category: 'logic',
        icon: 'Code',
        version: '1.0.0',
        configSchema: {
            properties: {
                code: {
                    type: 'code',
                    label: 'JavaScript Code',
                    default: '// Access input data via `input`\n// Return your output\nreturn { result: input };',
                },
            },
            required: ['code'],
        },
        inputs: [{ id: 'input', label: 'Input', type: 'default' }],
        outputs: [{ id: 'default', label: 'Output', type: 'default' }],
    },
    {
        type: 'n.if',
        label: 'If / Else',
        description: 'Branch workflow based on condition',
        category: 'logic',
        icon: 'Split',
        version: '1.0.0',
        configSchema: {
            properties: {
                field: { type: 'string', label: 'Field Path', placeholder: 'data.status' },
                operator: {
                    type: 'select',
                    label: 'Operator',
                    options: [
                        { value: 'equals', label: 'Equals' },
                        { value: 'not_equals', label: 'Not Equals' },
                        { value: 'contains', label: 'Contains' },
                        { value: 'gt', label: 'Greater Than' },
                        { value: 'lt', label: 'Less Than' },
                        { value: 'gte', label: 'Greater Than or Equal' },
                        { value: 'lte', label: 'Less Than or Equal' },
                        { value: 'exists', label: 'Exists' },
                        { value: 'not_exists', label: 'Not Exists' },
                    ],
                },
                value: { type: 'string', label: 'Value' },
            },
            required: ['field', 'operator'],
        },
        inputs: [{ id: 'input', label: 'Input', type: 'default' }],
        outputs: [
            { id: 'true', label: 'True', type: 'true' },
            { id: 'false', label: 'False', type: 'false' },
        ],
    },
    // Communication
    {
        type: 'n.slack',
        label: 'Slack',
        description: 'Send messages to Slack channels',
        category: 'communication',
        icon: 'MessageSquare',
        version: '1.0.0',
        configSchema: {
            properties: {
                channel: { type: 'string', label: 'Channel', placeholder: '#general' },
                message: { type: 'string', label: 'Message' },
                credentials: { type: 'credentials', label: 'Slack Credentials', credentialType: 'slack' },
            },
            required: ['channel', 'message'],
        },
        inputs: [{ id: 'input', label: 'Input', type: 'default' }],
        outputs: [{ id: 'default', label: 'Output', type: 'default' }],
    },
    {
        type: 'n.email',
        label: 'Send Email',
        description: 'Send email messages',
        category: 'communication',
        icon: 'Mail',
        version: '1.0.0',
        configSchema: {
            properties: {
                to: { type: 'string', label: 'To', placeholder: 'recipient@example.com' },
                subject: { type: 'string', label: 'Subject' },
                body: { type: 'string', label: 'Body' },
                credentials: { type: 'credentials', label: 'SMTP Credentials', credentialType: 'smtp' },
            },
            required: ['to', 'subject', 'body'],
        },
        inputs: [{ id: 'input', label: 'Input', type: 'default' }],
        outputs: [{ id: 'default', label: 'Output', type: 'default' }],
    },
    // Data
    {
        type: 'n.postgres',
        label: 'Postgres',
        description: 'Query PostgreSQL database',
        category: 'data',
        icon: 'Database',
        version: '1.0.0',
        configSchema: {
            properties: {
                query: { type: 'code', label: 'SQL Query' },
                credentials: { type: 'credentials', label: 'Database Credentials', credentialType: 'postgres' },
            },
            required: ['query'],
        },
        inputs: [{ id: 'input', label: 'Input', type: 'default' }],
        outputs: [{ id: 'default', label: 'Output', type: 'default' }],
    },
];

// Helper to get node type definition
export function getNodeTypeDefinition(type: string): NodeTypeDefinition | undefined {
    return NODE_TYPE_DEFINITIONS.find(n => n.type === type);
}

// Get all node types by category
export function getNodeTypesByCategory(): Map<NodeCategory, NodeTypeDefinition[]> {
    const map = new Map<NodeCategory, NodeTypeDefinition[]>();
    for (const def of NODE_TYPE_DEFINITIONS) {
        const list = map.get(def.category) || [];
        list.push(def);
        map.set(def.category, list);
    }
    return map;
}

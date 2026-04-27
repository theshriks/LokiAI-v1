import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

/**
 * AI Workflow Request
 */
export interface AIWorkflowRequest {
    prompt: string;
    context?: {
        existingWorkflow?: { nodes: any[]; edges: any[] };
        availableNodeTypes?: string[];
    };
}

/**
 * AI Workflow Response
 */
export interface AIWorkflowResponse {
    success: boolean;
    workflow?: AIGeneratedWorkflow;
    error?: string;
    reasoning?: string;
    suggestedName?: string;
    suggestedDescription?: string;
}

/**
 * Generated Workflow Structure
 */
export interface AIGeneratedWorkflow {
    nodes: AIGeneratedNode[];
    edges: AIGeneratedEdge[];
    explanation: string;
}

interface AIGeneratedNode {
    id: string;
    type: string;
    position: { x: number; y: number };
    data: {
        label: string;
        type: string;
        config: Record<string, any>;
    };
}

interface AIGeneratedEdge {
    id: string;
    source: string;
    target: string;
    sourceHandle?: string;
    targetHandle?: string;
}

/**
 * Available node types for AI to use
 */
const AVAILABLE_NODE_TYPES = [
    {
        type: 'trigger.webhook',
        label: 'Webhook Trigger',
        description: 'Starts workflow when HTTP request received',
        configSchema: { path: 'string', method: 'GET|POST|PUT|DELETE' },
    },
    {
        type: 'trigger.cron',
        label: 'Schedule Trigger',
        description: 'Starts workflow on schedule',
        configSchema: { expression: 'cron expression', timezone: 'string' },
    },
    {
        type: 'n.http',
        label: 'HTTP Request',
        description: 'Makes HTTP requests to external APIs',
        configSchema: { url: 'string (required)', method: 'GET|POST|PUT|DELETE', headers: 'object', body: 'object' },
    },
    {
        type: 'n.code',
        label: 'Code',
        description: 'Executes custom JavaScript code',
        configSchema: { code: 'JavaScript code (use input variable, return result)' },
    },
    {
        type: 'n.if',
        label: 'If/Else',
        description: 'Branches workflow based on condition',
        configSchema: { field: 'path to field', operator: 'equals|not_equals|contains|gt|lt|exists', value: 'string' },
    },
    {
        type: 'n.slack',
        label: 'Slack',
        description: 'Sends Slack messages',
        configSchema: { channel: '#channel-name', message: 'string' },
    },
    {
        type: 'n.email',
        label: 'Email',
        description: 'Sends emails',
        configSchema: { to: 'email', subject: 'string', body: 'string' },
    },
    {
        type: 'n.postgres',
        label: 'Postgres',
        description: 'Queries PostgreSQL database',
        configSchema: { query: 'SQL query' },
    },
    {
        type: 'n.whatsapp',
        label: 'WhatsApp',
        description: 'Sends WhatsApp messages via Twilio',
        configSchema: { to: 'phone number with country code (e.g. +1234567890)', message: 'string' },
    },
];

/**
 * AI Agent Service
 * 
 * Converts natural language descriptions into valid workflow JSON.
 * The AI acts as a COMPILER of intent - it never executes workflows directly.
 * 
 * Key principles:
 * 1. Uses ONLY predefined node types
 * 2. Generates valid, editable workflow JSON
 * 3. Respects node schemas and versions
 * 4. Always produces deterministic output
 */
@Injectable()
export class AIAgentService {
    private readonly logger = new Logger('AIAgentService');
    private readonly apiKey: string | undefined;

    constructor(private configService: ConfigService) {
        this.apiKey = this.configService.get<string>('OPENAI_API_KEY');
        if (!this.apiKey) {
            this.logger.warn('OPENAI_API_KEY not configured - AI agent will use mock responses');
        }
    }

    /**
     * Generate a workflow from natural language
     */
    async generateWorkflow(request: AIWorkflowRequest): Promise<AIWorkflowResponse> {
        this.logger.log(`Generating workflow for: "${request.prompt}"`);

        try {
            if (this.apiKey) {
                return await this.callOpenAI(request);
            } else {
                return this.generateMockWorkflow(request);
            }
        } catch (error: any) {
            this.logger.error(`AI generation failed: ${error.message}`);
            return {
                success: false,
                error: error.message,
            };
        }
    }

    /**
     * Call OpenAI API to generate workflow
     */
    private async callOpenAI(request: AIWorkflowRequest): Promise<AIWorkflowResponse> {
        const systemPrompt = this.buildSystemPrompt();
        const userPrompt = this.buildUserPrompt(request);

        const response = await fetch('https://api.openai.com/v1/chat/completions', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${this.apiKey}`,
            },
            body: JSON.stringify({
                model: 'gpt-4o',
                messages: [
                    { role: 'system', content: systemPrompt },
                    { role: 'user', content: userPrompt },
                ],
                temperature: 0.2, // Low temperature for deterministic output
                response_format: { type: 'json_object' },
            }),
        });

        if (!response.ok) {
            const error = await response.text();
            throw new Error(`OpenAI API error: ${error}`);
        }

        const result = await response.json();
        const content = result.choices[0]?.message?.content;

        if (!content) {
            throw new Error('No response from OpenAI');
        }

        const parsed = JSON.parse(content);

        // Validate the generated workflow
        const validation = this.validateGeneratedWorkflow(parsed.workflow);
        if (!validation.valid) {
            return {
                success: false,
                error: `Invalid workflow generated: ${validation.errors.join(', ')}`,
            };
        }

        return {
            success: true,
            workflow: parsed.workflow,
            reasoning: parsed.reasoning,
            suggestedName: parsed.suggestedName,
            suggestedDescription: parsed.suggestedDescription,
        };
    }

    /**
     * Generate a mock workflow for demo purposes
     */
    private generateMockWorkflow(request: AIWorkflowRequest): AIWorkflowResponse {
        const prompt = request.prompt.toLowerCase();

        // Parse intent and generate appropriate workflow
        let workflow: AIGeneratedWorkflow;
        let name: string;
        let description: string;

        if (prompt.includes('slack') && (prompt.includes('webhook') || prompt.includes('notify'))) {
            workflow = this.createSlackNotificationWorkflow(prompt);
            name = 'Slack Notification Workflow';
            description = 'Receives webhook and sends Slack notification';
        } else if (prompt.includes('email') && prompt.includes('schedule')) {
            workflow = this.createScheduledEmailWorkflow(prompt);
            name = 'Scheduled Email Workflow';
            description = 'Sends emails on a schedule';
        } else if (prompt.includes('api') || prompt.includes('fetch') || prompt.includes('http')) {
            workflow = this.createApiIntegrationWorkflow(prompt);
            name = 'API Integration Workflow';
            description = 'Fetches data from API and processes it';
        } else if (prompt.includes('if') || prompt.includes('condition') || prompt.includes('branch')) {
            workflow = this.createConditionalWorkflow(prompt);
            name = 'Conditional Workflow';
            description = 'Workflow with conditional branching';
        } else {
            workflow = this.createDefaultWorkflow(prompt);
            name = 'Custom Workflow';
            description = 'AI-generated workflow based on your description';
        }

        return {
            success: true,
            workflow,
            reasoning: `I created a workflow based on your description: "${request.prompt}". The workflow uses ${workflow.nodes.length} nodes connected in sequence.`,
            suggestedName: name,
            suggestedDescription: description,
        };
    }

    /**
     * Create a Slack notification workflow
     */
    private createSlackNotificationWorkflow(prompt: string): AIGeneratedWorkflow {
        return {
            nodes: [
                {
                    id: 'node_1',
                    type: 'trigger.webhook',
                    position: { x: 100, y: 150 },
                    data: {
                        label: 'Webhook Trigger',
                        type: 'trigger.webhook',
                        config: { path: '/notify', method: 'POST' },
                    },
                },
                {
                    id: 'node_2',
                    type: 'n.code',
                    position: { x: 350, y: 150 },
                    data: {
                        label: 'Format Message',
                        type: 'n.code',
                        config: {
                            code: `const message = \`New notification: \${input.data?.message || 'No message'}\`;
return { formattedMessage: message };`,
                        },
                    },
                },
                {
                    id: 'node_3',
                    type: 'n.slack',
                    position: { x: 600, y: 150 },
                    data: {
                        label: 'Send to Slack',
                        type: 'n.slack',
                        config: {
                            channel: '#notifications',
                            message: '{{formattedMessage}}',
                        },
                    },
                },
            ],
            edges: [
                { id: 'edge_1_2', source: 'node_1', target: 'node_2' },
                { id: 'edge_2_3', source: 'node_2', target: 'node_3' },
            ],
            explanation: 'This workflow receives a webhook, formats the message, and sends it to Slack.',
        };
    }

    /**
     * Create a scheduled email workflow
     */
    private createScheduledEmailWorkflow(prompt: string): AIGeneratedWorkflow {
        return {
            nodes: [
                {
                    id: 'node_1',
                    type: 'trigger.cron',
                    position: { x: 100, y: 150 },
                    data: {
                        label: 'Daily Schedule',
                        type: 'trigger.cron',
                        config: { expression: '0 9 * * *', timezone: 'UTC' },
                    },
                },
                {
                    id: 'node_2',
                    type: 'n.http',
                    position: { x: 350, y: 150 },
                    data: {
                        label: 'Fetch Data',
                        type: 'n.http',
                        config: {
                            url: 'https://api.example.com/daily-report',
                            method: 'GET',
                        },
                    },
                },
                {
                    id: 'node_3',
                    type: 'n.email',
                    position: { x: 600, y: 150 },
                    data: {
                        label: 'Send Report',
                        type: 'n.email',
                        config: {
                            to: 'team@company.com',
                            subject: 'Daily Report',
                            body: '{{data}}',
                        },
                    },
                },
            ],
            edges: [
                { id: 'edge_1_2', source: 'node_1', target: 'node_2' },
                { id: 'edge_2_3', source: 'node_2', target: 'node_3' },
            ],
            explanation: 'This workflow runs daily at 9 AM, fetches data from an API, and emails the results.',
        };
    }

    /**
     * Create an API integration workflow
     */
    private createApiIntegrationWorkflow(prompt: string): AIGeneratedWorkflow {
        return {
            nodes: [
                {
                    id: 'node_1',
                    type: 'trigger.webhook',
                    position: { x: 100, y: 150 },
                    data: {
                        label: 'Start',
                        type: 'trigger.webhook',
                        config: { path: '/api-trigger', method: 'POST' },
                    },
                },
                {
                    id: 'node_2',
                    type: 'n.http',
                    position: { x: 350, y: 150 },
                    data: {
                        label: 'Fetch API Data',
                        type: 'n.http',
                        config: {
                            url: 'https://api.example.com/data',
                            method: 'GET',
                            headers: { 'Accept': 'application/json' },
                        },
                    },
                },
                {
                    id: 'node_3',
                    type: 'n.code',
                    position: { x: 600, y: 150 },
                    data: {
                        label: 'Process Response',
                        type: 'n.code',
                        config: {
                            code: `const data = input.data;
return { processed: true, count: Array.isArray(data) ? data.length : 1 };`,
                        },
                    },
                },
            ],
            edges: [
                { id: 'edge_1_2', source: 'node_1', target: 'node_2' },
                { id: 'edge_2_3', source: 'node_2', target: 'node_3' },
            ],
            explanation: 'This workflow calls an external API and processes the response.',
        };
    }

    /**
     * Create a conditional workflow
     */
    private createConditionalWorkflow(prompt: string): AIGeneratedWorkflow {
        return {
            nodes: [
                {
                    id: 'node_1',
                    type: 'trigger.webhook',
                    position: { x: 100, y: 200 },
                    data: {
                        label: 'Start',
                        type: 'trigger.webhook',
                        config: { path: '/process', method: 'POST' },
                    },
                },
                {
                    id: 'node_2',
                    type: 'n.if',
                    position: { x: 350, y: 200 },
                    data: {
                        label: 'Check Condition',
                        type: 'n.if',
                        config: {
                            field: 'data.status',
                            operator: 'equals',
                            value: 'success',
                        },
                    },
                },
                {
                    id: 'node_3',
                    type: 'n.slack',
                    position: { x: 600, y: 100 },
                    data: {
                        label: 'Success Path',
                        type: 'n.slack',
                        config: {
                            channel: '#success',
                            message: 'Operation completed successfully!',
                        },
                    },
                },
                {
                    id: 'node_4',
                    type: 'n.email',
                    position: { x: 600, y: 300 },
                    data: {
                        label: 'Failure Path',
                        type: 'n.email',
                        config: {
                            to: 'alerts@company.com',
                            subject: 'Operation Failed',
                            body: 'Please check the system.',
                        },
                    },
                },
            ],
            edges: [
                { id: 'edge_1_2', source: 'node_1', target: 'node_2' },
                { id: 'edge_2_3', source: 'node_2', target: 'node_3', sourceHandle: 'true' },
                { id: 'edge_2_4', source: 'node_2', target: 'node_4', sourceHandle: 'false' },
            ],
            explanation: 'This workflow checks a condition and routes to different paths based on the result.',
        };
    }

    /**
     * Create a default workflow
     */
    private createDefaultWorkflow(prompt: string): AIGeneratedWorkflow {
        return {
            nodes: [
                {
                    id: 'node_1',
                    type: 'trigger.webhook',
                    position: { x: 100, y: 150 },
                    data: {
                        label: 'Trigger',
                        type: 'trigger.webhook',
                        config: { path: '/start', method: 'POST' },
                    },
                },
                {
                    id: 'node_2',
                    type: 'n.code',
                    position: { x: 350, y: 150 },
                    data: {
                        label: 'Process',
                        type: 'n.code',
                        config: {
                            code: `// Process input data
const result = { processed: true, timestamp: new Date().toISOString() };
return result;`,
                        },
                    },
                },
            ],
            edges: [
                { id: 'edge_1_2', source: 'node_1', target: 'node_2' },
            ],
            explanation: 'A basic workflow that receives data and processes it. Customize the nodes to match your needs.',
        };
    }

    /**
     * Build system prompt for OpenAI
     */
    private buildSystemPrompt(): string {
        return `You are a workflow automation expert. Your task is to convert natural language descriptions into valid workflow JSON.

AVAILABLE NODE TYPES:
${JSON.stringify(AVAILABLE_NODE_TYPES, null, 2)}

RULES:
1. Only use the node types listed above - no custom types
2. Generate valid JSON that can be directly used
3. Nodes must have unique IDs (node_1, node_2, etc.)
4. Edges must connect existing nodes
5. Position nodes in a readable layout (x increases left-to-right, y varies for branches)
6. Include realistic configurations for each node
7. For If/Else nodes, use sourceHandle "true" and "false" for the two branches

OUTPUT FORMAT:
{
  "workflow": {
    "nodes": [...],
    "edges": [...],
    "explanation": "Brief explanation of what the workflow does"
  },
  "reasoning": "Why you designed it this way",
  "suggestedName": "Short workflow name",
  "suggestedDescription": "One line description"
}`;
    }

    /**
     * Build user prompt
     */
    private buildUserPrompt(request: AIWorkflowRequest): string {
        let prompt = `Create a workflow for: "${request.prompt}"`;

        if (request.context?.existingWorkflow) {
            prompt += `\n\nExisting workflow context:\n${JSON.stringify(request.context.existingWorkflow, null, 2)}`;
        }

        return prompt;
    }

    /**
     * Validate generated workflow
     */
    private validateGeneratedWorkflow(workflow: AIGeneratedWorkflow): { valid: boolean; errors: string[] } {
        const errors: string[] = [];

        if (!workflow || !workflow.nodes || !workflow.edges) {
            errors.push('Missing nodes or edges');
            return { valid: false, errors };
        }

        // Check node types
        const validTypes = AVAILABLE_NODE_TYPES.map(n => n.type);
        for (const node of workflow.nodes) {
            if (!validTypes.includes(node.type)) {
                errors.push(`Invalid node type: ${node.type}`);
            }
        }

        // Check edge references
        const nodeIds = new Set(workflow.nodes.map(n => n.id));
        for (const edge of workflow.edges) {
            if (!nodeIds.has(edge.source)) {
                errors.push(`Edge references non-existent source: ${edge.source}`);
            }
            if (!nodeIds.has(edge.target)) {
                errors.push(`Edge references non-existent target: ${edge.target}`);
            }
        }

        return { valid: errors.length === 0, errors };
    }

    /**
     * Get available node types
     */
    getAvailableNodeTypes() {
        return AVAILABLE_NODE_TYPES;
    }
}

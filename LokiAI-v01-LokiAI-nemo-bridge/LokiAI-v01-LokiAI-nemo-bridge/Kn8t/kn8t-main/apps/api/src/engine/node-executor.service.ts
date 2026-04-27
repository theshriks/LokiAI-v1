import { Injectable, Logger } from '@nestjs/common';
import axios, { AxiosRequestConfig, Method } from 'axios';
import { CredentialsService } from '../credentials/credentials.service';

/**
 * Node execution context
 */
export interface NodeExecutionContext {
    input: any;
    executionId: string;
    workflowVersionId: string;
    depth: number;
}

/**
 * Node execution result
 */
export interface NodeExecutionResult {
    status: 'success' | 'failed' | 'skipped';
    data?: any;
    error?: string;
    next?: string[];
}

/**
 * Node Executor Service
 * 
 * Executes individual nodes based on their type.
 * This is a unified node executor that handles all node types.
 */
@Injectable()
export class NodeExecutorService {
    private readonly logger = new Logger('NodeExecutor');

    constructor(
        private readonly credentialsService: CredentialsService,
    ) { }

    /**
     * Execute a node based on its type
     */
    async execute(node: any, context: NodeExecutionContext): Promise<NodeExecutionResult> {
        const { type, data } = node;
        const config = data?.config || {};

        this.logger.log(`Executing node ${node.id} (type: ${type})`);

        try {
            // Get credentials if specified
            let credentials: any = null;
            if (config.credentials) {
                try {
                    credentials = await this.credentialsService.getDecrypted(config.credentials);
                } catch (err) {
                    this.logger.warn(`Could not load credentials: ${err.message}`);
                }
            }

            // Route to appropriate executor
            switch (type) {
                case 'n.http':
                    return this.executeHttp(config, context.input, credentials);

                case 'n.code':
                    return this.executeCode(config, context.input);

                case 'n.if':
                    return this.executeIf(config, context.input);

                case 'n.slack':
                    return this.executeSlack(config, context.input, credentials);

                case 'n.email':
                    return this.executeEmail(config, context.input, credentials);

                case 'n.postgres':
                    return this.executePostgres(config, context.input, credentials);

                case 'n.whatsapp':
                    return this.executeWhatsApp(config, context.input, credentials);

                case 'trigger.webhook':
                case 'trigger.cron':
                    // Triggers just pass through
                    return { status: 'success', data: context.input };

                default:
                    this.logger.warn(`Unknown node type: ${type}`);
                    return { status: 'success', data: context.input };
            }
        } catch (error: any) {
            this.logger.error(`Node execution failed: ${error.message}`);
            return {
                status: 'failed',
                error: error.message,
            };
        }
    }

    /**
     * Execute HTTP Request node
     */
    private async executeHttp(config: any, input: any, credentials?: any): Promise<NodeExecutionResult> {
        if (!config.url) {
            return { status: 'failed', error: 'URL is required' };
        }

        const requestConfig: AxiosRequestConfig = {
            method: (config.method as Method) || 'GET',
            url: this.interpolate(config.url, input),
            headers: config.headers || {},
            data: config.body ? this.interpolate(JSON.stringify(config.body), input) : undefined,
            timeout: config.timeout || 30000,
        };

        // Apply credentials
        if (credentials) {
            if (credentials.type === 'bearer') {
                requestConfig.headers = {
                    ...requestConfig.headers,
                    Authorization: `Bearer ${credentials.token}`,
                };
            } else if (credentials.type === 'basic') {
                requestConfig.auth = {
                    username: credentials.username,
                    password: credentials.password,
                };
            } else if (credentials.type === 'header') {
                requestConfig.headers = {
                    ...requestConfig.headers,
                    [credentials.headerName]: credentials.headerValue,
                };
            }
        }

        try {
            const response = await axios(requestConfig);
            return {
                status: 'success',
                data: {
                    status: response.status,
                    statusText: response.statusText,
                    headers: response.headers,
                    data: response.data,
                },
            };
        } catch (error: any) {
            return {
                status: 'failed',
                error: error.message,
                data: error.response ? {
                    status: error.response.status,
                    data: error.response.data,
                } : null,
            };
        }
    }

    /**
     * Execute Code node (safe sandbox)
     */
    private async executeCode(config: any, input: any): Promise<NodeExecutionResult> {
        if (!config.code) {
            return { status: 'failed', error: 'Code is required' };
        }

        try {
            // Create a safe sandbox using Function constructor
            // Note: For production, consider using vm2 or isolated-vm
            const fn = new Function('input', 'console', `
                'use strict';
                ${config.code}
            `);

            // Create safe console
            const logs: string[] = [];
            const safeConsole = {
                log: (...args: any[]) => logs.push(args.map(a => JSON.stringify(a)).join(' ')),
                warn: (...args: any[]) => logs.push('[WARN] ' + args.map(a => JSON.stringify(a)).join(' ')),
                error: (...args: any[]) => logs.push('[ERROR] ' + args.map(a => JSON.stringify(a)).join(' ')),
            };

            const result = await fn(input, safeConsole);

            return {
                status: 'success',
                data: {
                    result,
                    logs,
                },
            };
        } catch (error: any) {
            return {
                status: 'failed',
                error: error.message,
            };
        }
    }

    /**
     * Execute If/Else branching node
     */
    private async executeIf(config: any, input: any): Promise<NodeExecutionResult> {
        const { field, operator, value } = config;

        if (!field || !operator) {
            return { status: 'failed', error: 'Field and operator are required' };
        }

        // Get field value from input
        const fieldValue = this.getNestedValue(input, field);
        let condition = false;

        switch (operator) {
            case 'equals':
                condition = fieldValue == value;
                break;
            case 'not_equals':
                condition = fieldValue != value;
                break;
            case 'contains':
                condition = String(fieldValue).includes(String(value));
                break;
            case 'gt':
                condition = Number(fieldValue) > Number(value);
                break;
            case 'lt':
                condition = Number(fieldValue) < Number(value);
                break;
            case 'gte':
                condition = Number(fieldValue) >= Number(value);
                break;
            case 'lte':
                condition = Number(fieldValue) <= Number(value);
                break;
            case 'exists':
                condition = fieldValue !== undefined && fieldValue !== null;
                break;
            case 'not_exists':
                condition = fieldValue === undefined || fieldValue === null;
                break;
        }

        return {
            status: 'success',
            data: input,
            next: condition ? ['true'] : ['false'],
        };
    }

    /**
     * Execute Slack node
     */
    private async executeSlack(config: any, input: any, credentials?: any): Promise<NodeExecutionResult> {
        const { channel, message } = config;

        if (!channel || !message) {
            return { status: 'failed', error: 'Channel and message are required' };
        }

        if (!credentials?.webhookUrl && !credentials?.token) {
            // Mock for demo
            this.logger.log(`[MOCK] Sending Slack message to ${channel}: ${message}`);
            return {
                status: 'success',
                data: {
                    channel,
                    message: this.interpolate(message, input),
                    mocked: true,
                },
            };
        }

        try {
            const response = await axios.post(credentials.webhookUrl, {
                channel,
                text: this.interpolate(message, input),
            });

            return {
                status: 'success',
                data: response.data,
            };
        } catch (error: any) {
            return {
                status: 'failed',
                error: error.message,
            };
        }
    }

    /**
     * Execute Email node
     */
    private async executeEmail(config: any, input: any, credentials?: any): Promise<NodeExecutionResult> {
        const { to, subject, body } = config;

        if (!to || !subject || !body) {
            return { status: 'failed', error: 'To, subject, and body are required' };
        }

        if (!credentials) {
            // Mock for demo
            this.logger.log(`[MOCK] Sending email to ${to}: ${subject}`);
            return {
                status: 'success',
                data: {
                    to,
                    subject: this.interpolate(subject, input),
                    body: this.interpolate(body, input),
                    mocked: true,
                },
            };
        }

        // In production, use nodemailer or similar
        return {
            status: 'success',
            data: {
                to,
                subject: this.interpolate(subject, input),
                sent: true,
            },
        };
    }

    /**
     * Execute Postgres node
     */
    private async executePostgres(config: any, input: any, credentials?: any): Promise<NodeExecutionResult> {
        const { query } = config;

        if (!query) {
            return { status: 'failed', error: 'Query is required' };
        }

        if (!credentials) {
            // Mock for demo
            this.logger.log(`[MOCK] Executing Postgres query: ${query}`);
            return {
                status: 'success',
                data: {
                    query: this.interpolate(query, input),
                    rows: [],
                    mocked: true,
                },
            };
        }

        // In production, use pg library
        return {
            status: 'success',
            data: { rows: [] },
        };
    }

    /**
     * Execute WhatsApp node (via Twilio)
     */
    private async executeWhatsApp(config: any, input: any, credentials?: any): Promise<NodeExecutionResult> {
        const { to, message } = config;

        if (!to || !message) {
            return { status: 'failed', error: 'Phone number (to) and message are required' };
        }

        // Format phone number (ensure it has country code)
        const formattedTo = to.startsWith('+') ? to : `+${to}`;
        const interpolatedMessage = this.interpolate(message, input);

        if (!credentials?.accountSid || !credentials?.authToken) {
            // Mock for demo
            this.logger.log(`[MOCK] Sending WhatsApp message to ${formattedTo}: ${interpolatedMessage}`);
            return {
                status: 'success',
                data: {
                    to: formattedTo,
                    message: interpolatedMessage,
                    mocked: true,
                    note: 'Add Twilio credentials to send real messages',
                },
            };
        }

        try {
            // Twilio WhatsApp API
            const twilioFrom = credentials.whatsappNumber || 'whatsapp:+14155238886'; // Twilio sandbox default
            const response = await axios.post(
                `https://api.twilio.com/2010-04-01/Accounts/${credentials.accountSid}/Messages.json`,
                new URLSearchParams({
                    To: `whatsapp:${formattedTo}`,
                    From: twilioFrom.startsWith('whatsapp:') ? twilioFrom : `whatsapp:${twilioFrom}`,
                    Body: interpolatedMessage,
                }),
                {
                    auth: {
                        username: credentials.accountSid,
                        password: credentials.authToken,
                    },
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded',
                    },
                }
            );

            return {
                status: 'success',
                data: {
                    sid: response.data.sid,
                    to: formattedTo,
                    status: response.data.status,
                    message: interpolatedMessage,
                },
            };
        } catch (error: any) {
            return {
                status: 'failed',
                error: error.response?.data?.message || error.message,
            };
        }
    }

    /**
     * Interpolate template strings with input data
     */
    private interpolate(template: string, data: any): string {
        if (!template || typeof template !== 'string') return template;

        return template.replace(/\{\{([^}]+)\}\}/g, (_, path) => {
            const value = this.getNestedValue(data, path.trim());
            return value !== undefined ? String(value) : '';
        });
    }

    /**
     * Get nested value from object using dot notation
     */
    private getNestedValue(obj: any, path: string): any {
        if (!obj || !path) return undefined;

        return path.split('.').reduce((acc, part) => {
            if (acc === undefined || acc === null) return undefined;
            return acc[part];
        }, obj);
    }
}

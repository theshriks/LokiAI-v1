import { INode, NodeInput, NodeOutput } from '../types';
import axios, { AxiosRequestConfig, Method } from 'axios';

export class HttpNode implements INode {
    type = 'n.http';
    version = '1.0.0';
    label = 'HTTP Request';
    description = 'Make an HTTP request to an external API';

    async execute(context: NodeInput): Promise<NodeOutput> {
        const { config, credentials } = context;

        try {
            if (!config.url) throw new Error('URL is required');

            // Resolve dynamic values from input (simple template replacement for now)
            // handling Prod level variable substitution would require a proper template engine like Handlebars or Mustache
            // For now, implementing basic string interpolation support if needed, but keeping raw for clarity.

            const requestConfig: AxiosRequestConfig = {
                method: (config.method as Method) || 'GET',
                url: config.url,
                headers: config.headers || {},
                data: config.body,
                timeout: 30000, // 30s timeout
            };

            // Apply Credentials if Present
            if (credentials && requestConfig.headers) {
                if (credentials.type === 'bearer') {
                    (requestConfig.headers as Record<string, string>)['Authorization'] = `Bearer ${credentials.token}`;
                } else if (credentials.type === 'basic') {
                    requestConfig.auth = {
                        username: credentials.username,
                        password: credentials.password
                    };
                } else if (credentials.type === 'header') {
                    (requestConfig.headers as Record<string, string>)[credentials.headerName] = credentials.headerValue;
                }
            }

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
        } catch (error) {
            return {
                status: 'failed',
                error: error.message,
                data: error.response ? {
                    status: error.response.status,
                    data: error.response.data
                } : null
            };
        }
    }
}

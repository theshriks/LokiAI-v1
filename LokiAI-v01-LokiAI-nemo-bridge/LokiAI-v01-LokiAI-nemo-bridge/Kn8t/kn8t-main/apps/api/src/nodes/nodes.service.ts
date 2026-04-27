import { Injectable } from '@nestjs/common';

@Injectable()
export class NodesService {
    private nodes = [
        {
            type: 'trigger.cron',
            name: 'Cron Trigger',
            category: 'Trigger',
            icon: 'clock',
            description: 'Trigger workflow on a schedule',
            inputs: [],
            outputs: ['main'],
            parameters: [
                { name: 'cron', type: 'string', default: '0 * * * *', description: 'Cron expression' }
            ]
        },
        {
            type: 'n.http',
            name: 'HTTP Request',
            category: 'Network',
            icon: 'globe',
            description: 'Make an HTTP request',
            inputs: ['main'],
            outputs: ['main', 'error'],
            parameters: [
                { name: 'url', type: 'string', description: 'URL to request' },
                { name: 'method', type: 'select', options: ['GET', 'POST', 'PUT', 'DELETE'], default: 'GET' }
            ]
        },
        {
            type: 'n.code',
            name: 'Run Code',
            category: 'Logic',
            icon: 'code',
            description: 'Run JavaScript code',
            inputs: ['main'],
            outputs: ['main'],
            parameters: [
                { name: 'code', type: 'code', language: 'javascript', default: 'return items;' }
            ]
        }
    ];

    findAll() {
        return this.nodes;
    }
}

import { INode, NodeInput, NodeOutput } from '../types';
import axios from 'axios';

export class SlackNode implements INode {
    type = 'n.slack';
    version = '1.0.0';
    label = 'Slack';
    description = 'Send a message to a Slack channel via Webhook';

    async execute(context: NodeInput): Promise<NodeOutput> {
        const { config, input } = context;

        if (!config.webhookUrl) {
            return { status: 'failed', error: 'Webhook URL is required' };
        }

        if (!config.message) {
            return { status: 'failed', error: 'Message is required' };
        }

        try {
            // Simple text replacement for dynamic values
            // e.g. "Hello {{name}}" -> "Hello World"
            let message = config.message;
            if (input) {
                Object.keys(input).forEach(key => {
                    message = message.replace(`{{${key}}}`, input[key]);
                });
            }

            await axios.post(config.webhookUrl, {
                text: message
            });

            return {
                status: 'success',
                data: { sent: true }
            };
        } catch (error) {
            return {
                status: 'failed',
                error: error.message,
                data: error.response?.data
            };
        }
    }
}

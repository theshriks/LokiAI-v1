import { INode, NodeInput, NodeOutput } from '../types';
import { VM } from 'vm2';

export class CodeNode implements INode {
    type = 'n.code';
    version = '1.0.0';
    label = 'Run Code';
    description = 'Execute custom JavaScript code securely';

    async execute(context: NodeInput): Promise<NodeOutput> {
        const { config, input } = context; // 'input' is the data from the previous node

        if (!config.code) {
            return { status: 'failed', error: 'Code is empty' };
        }

        // Production security: VM2 sandbox
        const vm = new VM({
            timeout: 1000, // 1s max execution time
            sandbox: {
                input,
                console: { log: (...args) => { } }, // helper, could capture logs if needed
                // Whitelist safe modules if needed
            }
        });

        try {
            // The user code should return the new data
            // Example code: "return { ...input, newItem: 'value' };"
            // We wrap it in a function
            const wrappedCode = `
        (function() {
            ${config.code}
        })()
      `;

            const result = vm.run(wrappedCode);

            return {
                status: 'success',
                data: result
            };
        } catch (error) {
            return {
                status: 'failed',
                error: `Code Execution Error: ${error.message}`
            };
        }
    }
}

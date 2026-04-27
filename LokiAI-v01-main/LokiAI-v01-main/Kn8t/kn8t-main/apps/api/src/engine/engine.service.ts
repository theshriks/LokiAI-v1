import { Injectable, Logger } from '@nestjs/common';
import { WorkflowsService } from '../workflows/workflows.service';
import { ExecutionsService } from '../executions/executions.service';
import { QueueService } from '../common/queue.service';
import { detectCycles, getStartNodes, calculateMaxDepth, WORKFLOW_LIMITS } from './graph.util';

/**
 * Engine Service
 * 
 * Orchestrates workflow execution by:
 * 1. Validating workflow structure
 * 2. Creating execution records
 * 3. Dispatching start nodes to the queue
 */
@Injectable()
export class EngineService {
    private readonly logger = new Logger(EngineService.name);

    constructor(
        private queueService: QueueService,
        private workflowsService: WorkflowsService,
        private executionsService: ExecutionsService,
    ) { }

    /**
     * Execute a workflow
     */
    async executeWorkflow(workflowId: string, triggerData: any = {}, options?: ExecuteOptions) {
        this.logger.log(`Starting execution for workflow ${workflowId}`);

        // 1. Get Workflow & Version
        const workflow = await this.workflowsService.findOne(workflowId);
        if (!workflow) {
            throw new Error('Workflow not found');
        }

        const activeVersion = workflow.versions?.find(v => v.isActive) || workflow.versions?.[0];

        if (!activeVersion) {
            throw new Error('No active version found for workflow');
        }

        const { nodes, edges } = activeVersion.definition;

        // 2. Validate workflow structure
        await this.validateWorkflow(nodes, edges);

        // 3. Create Execution Record
        const execution = await this.executionsService.createExecution(
            workflow.id,
            activeVersion.id,
            triggerData
        );

        // 4. Resolve Start Nodes
        const startNodes = getStartNodes(nodes, edges);

        if (startNodes.length === 0) {
            this.logger.warn('No start nodes found');
            await this.executionsService.updateExecution(execution.id, {
                status: 'COMPLETED',
            });
            return execution;
        }

        // 5. Dispatch Jobs to Queue
        for (const node of startNodes) {
            await this.queueService.add('execute-node', {
                executionId: execution.id,
                workflowId: workflow.id,
                workflowVersionId: activeVersion.id,
                nodeId: node.id,
                input: triggerData,
                depth: 0,
                retryCount: 0,
            }, {
                jobId: `${execution.id}:${node.id}`,
                attempts: options?.maxRetries ?? 3,
                timeout: options?.timeout ?? 30000,
            });
        }

        this.logger.log(`Dispatched ${startNodes.length} start jobs for execution ${execution.id}`);

        return execution;
    }

    /**
     * Validate workflow structure
     */
    private async validateWorkflow(nodes: any[], edges: any[]): Promise<void> {
        // Check node limit
        if (nodes.length > WORKFLOW_LIMITS.MAX_NODES) {
            throw new Error(`Workflow exceeds maximum node count (${WORKFLOW_LIMITS.MAX_NODES})`);
        }

        // Check edge limit
        if (edges.length > WORKFLOW_LIMITS.MAX_EDGES) {
            throw new Error(`Workflow exceeds maximum edge count (${WORKFLOW_LIMITS.MAX_EDGES})`);
        }

        // Check for cycles
        const cycleResult = detectCycles(nodes, edges);
        if (cycleResult.hasCycle) {
            throw new Error(`Workflow contains a cycle: ${cycleResult.cyclePath?.join(' → ')}`);
        }

        // Check depth
        const depth = calculateMaxDepth(nodes, edges);
        if (depth > WORKFLOW_LIMITS.MAX_DEPTH) {
            throw new Error(`Workflow depth (${depth}) exceeds maximum (${WORKFLOW_LIMITS.MAX_DEPTH})`);
        }
    }

    /**
     * Get execution status
     */
    async getExecutionStatus(executionId: string) {
        return this.executionsService.findOne(executionId);
    }

    /**
     * Get queue stats
     */
    getQueueStats() {
        return this.queueService.getStats();
    }
}

/**
 * Execution options
 */
interface ExecuteOptions {
    maxRetries?: number;
    timeout?: number;
    idempotencyKey?: string;
}

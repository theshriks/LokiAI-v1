import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { QueueService, Job } from '../common/queue.service';
import { ExecutionsService } from '../executions/executions.service';
import { WorkflowsService } from '../workflows/workflows.service';
import { NodeExecutorService } from './node-executor.service';
import { GraphUtil } from './graph.util';
import { StepStatus } from '../executions/entities/execution-state.entity';

/**
 * Node Job Data
 */
export interface NodeJobData {
    executionId: string;
    workflowId: string;
    workflowVersionId: string;
    nodeId: string;
    input: any;
    depth: number;
    retryCount: number;
}

/**
 * Workflow Processor Service
 * 
 * Registers job processors and orchestrates workflow execution.
 * This is the bridge between the queue and the node executor.
 */
@Injectable()
export class WorkflowProcessorService implements OnModuleInit {
    private readonly logger = new Logger('WorkflowProcessor');
    private readonly MAX_DEPTH = 50;

    constructor(
        private readonly queueService: QueueService,
        private readonly executionsService: ExecutionsService,
        private readonly workflowsService: WorkflowsService,
        private readonly nodeExecutor: NodeExecutorService,
    ) { }

    onModuleInit() {
        this.registerProcessors();
        this.logger.log('Workflow Processor initialized and processors registered');
    }

    /**
     * Register job processors
     */
    private registerProcessors() {
        // Main node execution processor
        this.queueService.process<NodeJobData>('execute-node', async (job) => {
            return this.processNode(job);
        });

        // Listen for job events
        this.queueService.on('job:completed', (job: Job<NodeJobData>, result: any) => {
            this.logger.debug(`Node job completed: ${job.data.nodeId}`);
        });

        this.queueService.on('job:failed', (job: Job<NodeJobData>, error: Error) => {
            this.logger.error(`Node job failed: ${job.data.nodeId} - ${error.message}`);
        });
    }

    /**
     * Process a single node
     */
    private async processNode(job: Job<NodeJobData>): Promise<any> {
        const { executionId, workflowVersionId, nodeId, input, depth } = job.data;

        this.logger.log(`Processing node ${nodeId} (depth: ${depth})`);

        // Check depth limit
        if (depth > this.MAX_DEPTH) {
            throw new Error(`Maximum execution depth (${this.MAX_DEPTH}) exceeded. Possible infinite loop detected.`);
        }

        // Get workflow version with definition
        const workflow = await this.workflowsService.findOne(job.data.workflowId);
        const version = workflow.versions?.find(v => v.id === workflowVersionId);

        if (!version) {
            throw new Error(`Workflow version ${workflowVersionId} not found`);
        }

        const { nodes, edges } = version.definition;
        const nodeConfig = nodes.find((n: any) => n.id === nodeId);

        if (!nodeConfig) {
            throw new Error(`Node ${nodeId} not found in workflow definition`);
        }

        // Create execution step
        const step = await this.executionsService.createStep(executionId, nodeId, nodeConfig.type);

        try {
            // Execute the node
            const result = await this.nodeExecutor.execute(nodeConfig, {
                input,
                executionId,
                workflowVersionId,
                depth,
            });

            // Update step as completed
            await this.executionsService.updateStep(step.id, {
                status: StepStatus.COMPLETED,
                output: result.data,
            });

            // If successful, queue next nodes
            if (result.status === 'success') {
                const nextNodes = GraphUtil.getNextNodes(nodeId, nodes, edges);

                for (const nextNode of nextNodes) {
                    await this.queueService.add('execute-node', {
                        executionId,
                        workflowId: job.data.workflowId,
                        workflowVersionId,
                        nodeId: nextNode.id,
                        input: result.data,
                        depth: depth + 1,
                        retryCount: 0,
                    });
                }

                // If no more nodes, check if execution is complete
                if (nextNodes.length === 0) {
                    await this.checkExecutionComplete(executionId);
                }
            }

            return result;
        } catch (error: any) {
            // Update step as failed
            await this.executionsService.updateStep(step.id, {
                status: StepStatus.FAILED,
                error: error.message,
            });

            // Mark execution as failed
            await this.executionsService.updateExecution(executionId, {
                status: 'FAILED',
                error: error.message,
            });

            throw error;
        }
    }

    /**
     * Check if execution is complete (all steps done)
     */
    private async checkExecutionComplete(executionId: string): Promise<void> {
        const execution = await this.executionsService.findOne(executionId);

        if (!execution.steps) return;

        const pendingSteps = execution.steps.filter(
            (s: any) => s.status === StepStatus.PENDING || s.status === StepStatus.RUNNING
        );

        if (pendingSteps.length === 0) {
            const failedSteps = execution.steps.filter((s: any) => s.status === StepStatus.FAILED);

            if (failedSteps.length > 0) {
                await this.executionsService.updateExecution(executionId, {
                    status: 'FAILED',
                });
            } else {
                await this.executionsService.updateExecution(executionId, {
                    status: 'COMPLETED',
                });
            }

            this.logger.log(`Execution ${executionId} completed`);
        }
    }
}

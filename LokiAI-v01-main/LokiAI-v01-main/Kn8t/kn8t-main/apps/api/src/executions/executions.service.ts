import { Injectable, NotFoundException, Logger } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { Execution, ExecutionStatus } from './entities/execution.entity';
import { ExecutionState, StepStatus } from './entities/execution-state.entity';

/**
 * Execution update DTO
 */
export interface UpdateExecutionDto {
    status?: string;
    error?: string;
    result?: any;
}

/**
 * Step update DTO
 */
export interface UpdateStepDto {
    status?: StepStatus;
    output?: any;
    error?: string;
    retryCount?: number;
}

@Injectable()
export class ExecutionsService {
    private readonly logger = new Logger('ExecutionsService');

    constructor(
        @InjectRepository(Execution)
        private executionsRepository: Repository<Execution>,
        @InjectRepository(ExecutionState)
        private executionStateRepository: Repository<ExecutionState>,
    ) { }

    /**
     * Find all executions (most recent first)
     */
    async findAll(limit: number = 50): Promise<Execution[]> {
        return this.executionsRepository.find({
            order: { startTime: 'DESC' },
            take: limit,
        });
    }

    /**
     * Find execution by ID with steps
     */
    async findOne(id: string): Promise<Execution & { steps: ExecutionState[] }> {
        const execution = await this.executionsRepository.findOne({
            where: { id },
        });
        if (!execution) throw new NotFoundException('Execution not found');

        const steps = await this.executionStateRepository.find({
            where: { executionId: id },
            order: { startTime: 'ASC' },
        });

        return { ...execution, steps };
    }

    /**
     * Create a new execution
     */
    async createExecution(workflowId: string, versionId: string, triggerData: any): Promise<Execution> {
        const execution = this.executionsRepository.create({
            workflowId,
            workflowVersionId: versionId,
            triggerData,
            status: ExecutionStatus.RUNNING,
        });
        const saved = await this.executionsRepository.save(execution);
        this.logger.log(`Created execution ${saved.id} for workflow ${workflowId}`);
        return saved;
    }

    /**
     * Update execution status
     */
    async updateExecution(id: string, update: UpdateExecutionDto): Promise<Execution> {
        const execution = await this.executionsRepository.findOne({ where: { id } });
        if (!execution) throw new NotFoundException('Execution not found');

        if (update.status) {
            execution.status = update.status;
        }
        if (update.status === 'COMPLETED' || update.status === 'FAILED') {
            execution.endTime = new Date();
        }

        const saved = await this.executionsRepository.save(execution);
        this.logger.log(`Updated execution ${id} status to ${update.status}`);
        return saved;
    }

    /**
     * Create a new execution step
     */
    async createStep(executionId: string, nodeId: string, nodeType: string): Promise<ExecutionState> {
        const step = this.executionStateRepository.create({
            executionId,
            nodeId,
            nodeType,
            status: StepStatus.RUNNING,
            retryCount: 0,
        });
        const saved = await this.executionStateRepository.save(step);
        this.logger.log(`Created step ${saved.id} for node ${nodeId}`);
        return saved;
    }

    /**
     * Update step status and output
     */
    async updateStep(id: string, update: UpdateStepDto): Promise<ExecutionState> {
        const step = await this.executionStateRepository.findOne({ where: { id } });
        if (!step) throw new NotFoundException('Step not found');

        if (update.status) {
            step.status = update.status;
        }
        if (update.output !== undefined) {
            step.output = update.output;
        }
        if (update.error) {
            step.error = update.error;
        }
        if (update.retryCount !== undefined) {
            step.retryCount = update.retryCount;
        }

        // Calculate duration
        if (update.status === StepStatus.COMPLETED || update.status === StepStatus.FAILED) {
            step.duration = Date.now() - step.startTime.getTime();
        }

        const saved = await this.executionStateRepository.save(step);
        this.logger.log(`Updated step ${id} status to ${update.status}`);
        return saved;
    }

    /**
     * Get execution stats
     */
    async getStats(): Promise<{ total: number; success: number; failure: number; running: number }> {
        const [results, total] = await this.executionsRepository.findAndCount();

        const stats = {
            total,
            success: results.filter(e => e.status === ExecutionStatus.COMPLETED).length,
            failure: results.filter(e => e.status === ExecutionStatus.FAILED).length,
            running: results.filter(e => e.status === ExecutionStatus.RUNNING).length,
        };

        return stats;
    }

    /**
     * Get executions by workflow ID
     */
    async findByWorkflow(workflowId: string, limit: number = 20): Promise<Execution[]> {
        return this.executionsRepository.find({
            where: { workflowId },
            order: { startTime: 'DESC' },
            take: limit,
        });
    }

    /**
     * Delete old executions (cleanup)
     */
    async cleanupOld(daysOld: number = 30): Promise<number> {
        const cutoff = new Date();
        cutoff.setDate(cutoff.getDate() - daysOld);

        const result = await this.executionsRepository
            .createQueryBuilder()
            .delete()
            .where('startTime < :cutoff', { cutoff })
            .execute();

        this.logger.log(`Cleaned up ${result.affected} old executions`);
        return result.affected || 0;
    }
}

import { Controller, Post, Get, Param, Body, Logger } from '@nestjs/common';
import { EngineService } from './engine.service';

@Controller('engine')
export class EngineController {
    private readonly logger = new Logger('EngineController');

    constructor(private readonly engineService: EngineService) { }

    /**
     * Execute a workflow
     */
    @Post('execute/:workflowId')
    async execute(
        @Param('workflowId') workflowId: string,
        @Body() body: any
    ) {
        this.logger.log(`Execute request for workflow: ${workflowId}`);
        return this.engineService.executeWorkflow(workflowId, body);
    }

    /**
     * Get execution status
     */
    @Get('execution/:executionId')
    async getExecution(@Param('executionId') executionId: string) {
        return this.engineService.getExecutionStatus(executionId);
    }

    /**
     * Get queue stats
     */
    @Get('stats')
    async getStats() {
        return this.engineService.getQueueStats();
    }
}

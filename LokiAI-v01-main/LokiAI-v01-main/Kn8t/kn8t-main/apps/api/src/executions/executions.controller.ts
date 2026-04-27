import { Controller, Get, Param, Query, ParseUUIDPipe, Logger } from '@nestjs/common';
import { ExecutionsService } from './executions.service';

@Controller('executions')
export class ExecutionsController {
    private readonly logger = new Logger('ExecutionsController');

    constructor(private readonly executionsService: ExecutionsService) { }

    /**
     * Get all executions (paginated)
     */
    @Get()
    async findAll(@Query('limit') limit?: string) {
        const limitNum = limit ? parseInt(limit, 10) : 50;
        return this.executionsService.findAll(limitNum);
    }

    /**
     * Get execution by ID with steps
     */
    @Get(':id')
    async findOne(@Param('id', ParseUUIDPipe) id: string) {
        return this.executionsService.findOne(id);
    }

    /**
     * Get executions by workflow ID
     */
    @Get('workflow/:workflowId')
    async findByWorkflow(
        @Param('workflowId', ParseUUIDPipe) workflowId: string,
        @Query('limit') limit?: string
    ) {
        const limitNum = limit ? parseInt(limit, 10) : 20;
        return this.executionsService.findByWorkflow(workflowId, limitNum);
    }

    /**
     * Get execution statistics
     */
    @Get('stats/summary')
    async getStats() {
        return this.executionsService.getStats();
    }
}

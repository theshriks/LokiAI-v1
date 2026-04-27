import { Controller, Post, Body, Get, Logger } from '@nestjs/common';
import { AIAgentService, AIWorkflowRequest } from './ai-agent.service';

@Controller('ai')
export class AIController {
    private readonly logger = new Logger('AIController');

    constructor(private readonly aiAgentService: AIAgentService) { }

    /**
     * Generate workflow from natural language
     */
    @Post('generate')
    async generateWorkflow(@Body() request: AIWorkflowRequest) {
        this.logger.log(`Generate workflow request: "${request.prompt}"`);
        return this.aiAgentService.generateWorkflow(request);
    }

    /**
     * Get available node types for AI
     */
    @Get('node-types')
    getNodeTypes() {
        return this.aiAgentService.getAvailableNodeTypes();
    }
}

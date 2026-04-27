import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { NodeRegistry } from './nodes/node.registry';

// Simplified Worker for in-memory demo - no BullMQ/Redis
@Injectable()
export class FlowProcessor implements OnModuleInit {
    private readonly logger = new Logger(FlowProcessor.name);

    onModuleInit() {
        this.logger.log('Initializing Worker Node Registry...');
        NodeRegistry.registerDefaults();
        this.logger.log('Worker ready (in-memory mode - no queue processing)');
    }

    // In a real implementation, this would process jobs from a queue
    // For in-memory demo, the API handles execution synchronously
}

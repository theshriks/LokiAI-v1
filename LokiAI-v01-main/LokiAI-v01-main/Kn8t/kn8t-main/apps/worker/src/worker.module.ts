import { Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { FlowProcessor } from './worker.processor';
import { NodeRegistry } from './nodes/node.registry';

/**
 * Worker Module
 * 
 * Standalone worker for distributed execution.
 * 
 * For in-memory mode (development):
 *   - Worker is embedded in API via WorkflowProcessorService
 *   - This module is not needed
 * 
 * For distributed mode (production):
 *   - Run this worker separately: `npm run start` in apps/worker
 *   - Configure REDIS_URL in environment
 *   - Multiple workers can run for horizontal scaling
 */
@Module({
    imports: [
        ConfigModule.forRoot({
            isGlobal: true,
        }),
    ],
    controllers: [],
    providers: [
        FlowProcessor,
        {
            provide: 'NODE_REGISTRY',
            useFactory: () => {
                NodeRegistry.registerDefaults();
                return NodeRegistry;
            },
        },
    ],
})
export class WorkerModule { }

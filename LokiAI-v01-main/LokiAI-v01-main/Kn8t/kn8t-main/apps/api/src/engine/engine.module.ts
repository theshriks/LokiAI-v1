import { Module, forwardRef } from '@nestjs/common';
import { EngineController } from './engine.controller';
import { EngineService } from './engine.service';
import { WorkflowsModule } from '../workflows/workflows.module';
import { ExecutionsModule } from '../executions/executions.module';
import { CredentialsModule } from '../credentials/credentials.module';
import { QueueService } from '../common/queue.service';
import { NodeExecutorService } from './node-executor.service';
import { WorkflowProcessorService } from './workflow-processor.service';

@Module({
    imports: [
        forwardRef(() => WorkflowsModule),
        forwardRef(() => ExecutionsModule),
        forwardRef(() => CredentialsModule),
    ],
    controllers: [EngineController],
    providers: [
        QueueService,
        EngineService,
        NodeExecutorService,
        WorkflowProcessorService,
    ],
    exports: [EngineService, QueueService],
})
export class EngineModule { }

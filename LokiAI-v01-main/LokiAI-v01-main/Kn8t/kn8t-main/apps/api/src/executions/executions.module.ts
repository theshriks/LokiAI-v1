import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ExecutionsService } from './executions.service';
import { ExecutionsController } from './executions.controller';
import { Execution } from './entities/execution.entity';
import { ExecutionState } from './entities/execution-state.entity';

@Module({
    imports: [TypeOrmModule.forFeature([Execution, ExecutionState])],
    controllers: [ExecutionsController],
    providers: [ExecutionsService],
    exports: [ExecutionsService],
})
export class ExecutionsModule { }

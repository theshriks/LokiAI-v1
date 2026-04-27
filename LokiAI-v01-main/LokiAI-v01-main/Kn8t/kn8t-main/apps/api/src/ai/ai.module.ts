import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { AIController } from './ai.controller';
import { AIAgentService } from './ai-agent.service';

@Module({
    imports: [ConfigModule],
    controllers: [AIController],
    providers: [AIAgentService],
    exports: [AIAgentService],
})
export class AIModule { }

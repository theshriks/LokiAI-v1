import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { AuthModule } from './auth/auth.module';
import { NodesModule } from './nodes/nodes.module';
import { EngineModule } from './engine/engine.module';
import { ExecutionsModule } from './executions/executions.module';
import { CredentialsModule } from './credentials/credentials.module';
import { WorkflowsModule } from './workflows/workflows.module';
import { AIModule } from './ai/ai.module';

@Module({
    imports: [
        ConfigModule.forRoot({
            isGlobal: true, // Make config available everywhere
        }),
        // SQLite in-memory database - no external dependencies!
        // For production, switch to PostgreSQL
        TypeOrmModule.forRootAsync({
            imports: [ConfigModule],
            inject: [ConfigService],
            useFactory: (configService: ConfigService) => {
                const isProd = configService.get('NODE_ENV') === 'production';
                const dbType = configService.get('DB_TYPE') || 'better-sqlite3';

                if (dbType === 'postgres') {
                    return {
                        type: 'postgres',
                        url: configService.get('DATABASE_URL'),
                        autoLoadEntities: true,
                        synchronize: !isProd,
                        ssl: isProd ? { rejectUnauthorized: false } : false,
                    };
                }

                return {
                    type: 'better-sqlite3',
                    database: configService.get('DATABASE_NAME') || 'data/flowengine.db',
                    autoLoadEntities: true,
                    synchronize: !isProd,
                };
            },
        }),
        WorkflowsModule,
        NodesModule,
        CredentialsModule,
        AuthModule,
        EngineModule,
        ExecutionsModule,
        AIModule,
    ],
    controllers: [],
    providers: [],
})
export class AppModule { }

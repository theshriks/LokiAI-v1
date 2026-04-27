import { NestFactory } from '@nestjs/core';
import { AppModule } from './app.module';
import { ValidationPipe, Logger } from '@nestjs/common';
import { LoggingInterceptor } from './common/logging.interceptor';
import { ConfigService } from '@nestjs/config';
import { AllExceptionsFilter } from './common/all-exceptions.filter';
import * as fs from 'fs';
import * as path from 'path';

async function bootstrap() {
    const logger = new Logger('Bootstrap');
    const app = await NestFactory.create(AppModule);
    const configService = app.get(ConfigService);

    // Ensure database directory exists
    const dbType = configService.get('DB_TYPE') || 'better-sqlite3';
    if (dbType === 'better-sqlite3') {
        const dbPath = configService.get('DATABASE_NAME') || 'data/flowengine.db';
        if (dbPath !== ':memory:') {
            const dbDir = path.dirname(dbPath);
            if (!fs.existsSync(dbDir)) {
                fs.mkdirSync(dbDir, { recursive: true });
                logger.log(`Created database directory: ${dbDir}`);
            }
        }
    }

    // Global exception filter
    app.useGlobalFilters(new AllExceptionsFilter());

    // CORS Configuration
    app.enableCors({
        origin: configService.get('CORS_ORIGIN') || [
            'http://localhost:5173',
            'http://localhost:5174',
            'http://localhost:3001',
            'http://localhost:8080',
            'http://localhost:8081',
            'http://localhost:8082'
        ],
        methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],
        credentials: true,
    });

    // Global validation pipe
    app.useGlobalPipes(new ValidationPipe({
        transform: true,
        whitelist: false, // Changed from true to false for flexibility
        forbidNonWhitelisted: false, // Changed from true to false
    }));

    // Global logging interceptor
    app.useGlobalInterceptors(new LoggingInterceptor());

    // Start server
    const port = configService.get('PORT') || 3000;
    await app.listen(port);

    logger.log(`🚀 FlowEngine API running on http://localhost:${port}`);
    logger.log(`📖 Environment: ${configService.get('NODE_ENV') || 'development'}`);
}

bootstrap();

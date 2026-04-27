import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ConfigModule } from '@nestjs/config';
import { CredentialsService } from './credentials.service';
import { CredentialsController } from './credentials.controller';
import { Credential } from './entities/credential.entity';
import { EncryptionService } from '../common/encryption.service';

@Module({
    imports: [TypeOrmModule.forFeature([Credential]), ConfigModule],
    controllers: [CredentialsController],
    providers: [CredentialsService, EncryptionService],
    exports: [CredentialsService],
})
export class CredentialsModule { }

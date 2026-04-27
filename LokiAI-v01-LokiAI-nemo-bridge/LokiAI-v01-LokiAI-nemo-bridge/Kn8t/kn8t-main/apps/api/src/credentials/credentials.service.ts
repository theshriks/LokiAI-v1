import { Injectable, NotFoundException, Logger } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { Credential } from './entities/credential.entity';
import { CreateCredentialDto } from './dto/create-credential.dto';
import { EncryptionService } from '../common/encryption.service';

@Injectable()
export class CredentialsService {
    private readonly logger = new Logger('CredentialsService');

    constructor(
        @InjectRepository(Credential)
        private credentialsRepository: Repository<Credential>,
        private encryptionService: EncryptionService,
    ) { }

    /**
     * Create a new credential
     */
    async create(createCredentialDto: CreateCredentialDto) {
        const { iv, content } = this.encryptionService.encrypt(createCredentialDto.value);
        const credential = this.credentialsRepository.create({
            name: createCredentialDto.name,
            type: createCredentialDto.type,
            encryptedValue: content,
            iv: iv,
        });
        const saved = await this.credentialsRepository.save(credential);
        this.logger.log(`Created credential: ${saved.name} (${saved.type})`);
        return { id: saved.id, name: saved.name, type: saved.type };
    }

    /**
     * Find all credentials (without sensitive data)
     */
    async findAll() {
        return this.credentialsRepository.find({
            select: ['id', 'name', 'type', 'createdAt'],
        });
    }

    /**
     * Find one by ID (without sensitive data)
     */
    async findOne(id: string) {
        const cred = await this.credentialsRepository.findOne({
            where: { id },
            select: ['id', 'name', 'type', 'createdAt'],
        });
        if (!cred) {
            throw new NotFoundException(`Credential ${id} not found`);
        }
        return cred;
    }

    /**
     * Delete a credential
     */
    async remove(id: string): Promise<void> {
        const cred = await this.credentialsRepository.findOne({ where: { id } });
        if (!cred) {
            throw new NotFoundException(`Credential ${id} not found`);
        }
        await this.credentialsRepository.remove(cred);
        this.logger.log(`Deleted credential: ${id}`);
    }

    /**
     * Get decrypted credential value (raw string)
     * Internal use only - to be called by Execution Engine
     */
    async getDecryptedValue(id: string): Promise<string> {
        const cred = await this.credentialsRepository.findOne({ where: { id } });
        if (!cred) {
            throw new NotFoundException(`Credential ${id} not found`);
        }
        return this.encryptionService.decrypt({ iv: cred.iv, content: cred.encryptedValue });
    }

    /**
     * Get decrypted credential as parsed object
     * Used by node executor for credential injection
     */
    async getDecrypted(id: string): Promise<Record<string, any>> {
        const cred = await this.credentialsRepository.findOne({ where: { id } });
        if (!cred) {
            throw new NotFoundException(`Credential ${id} not found`);
        }

        const decrypted = this.encryptionService.decrypt({ iv: cred.iv, content: cred.encryptedValue });

        try {
            // Try to parse as JSON
            return JSON.parse(decrypted);
        } catch {
            // If not JSON, return as simple object with value
            return { type: cred.type, value: decrypted };
        }
    }

    /**
     * Test credential connection (for validation)
     */
    async testCredential(id: string): Promise<{ success: boolean; message: string }> {
        try {
            const cred = await this.getDecrypted(id);
            // For now, just verify we can decrypt it
            return { success: true, message: 'Credential is valid' };
        } catch (error: any) {
            return { success: false, message: error.message };
        }
    }
}

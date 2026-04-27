import { Injectable, Logger } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import * as crypto from 'crypto';

/**
 * Encryption Service
 * 
 * Handles encryption/decryption of sensitive data (credentials).
 * 
 * SECURITY NOTES:
 * - In production, ENCRYPTION_KEY MUST be set via environment variable
 * - Key should be a 32-character string (256-bit for AES-256)
 * - Never commit the key to version control
 */
@Injectable()
export class EncryptionService {
    private readonly logger = new Logger('EncryptionService');
    private readonly algorithm = 'aes-256-cbc';
    private readonly key: Buffer;
    private readonly isDevMode: boolean;

    constructor(private configService: ConfigService) {
        const secret = this.configService.get<string>('ENCRYPTION_KEY');

        if (!secret) {
            // Development mode: Generate a random key per session
            // WARNING: This means encrypted data won't persist across restarts!
            this.isDevMode = true;
            const devKey = crypto.randomBytes(32).toString('hex').slice(0, 32);
            this.key = Buffer.from(devKey, 'utf-8');
            this.logger.warn(
                '⚠️ ENCRYPTION_KEY not set! Using random session key. ' +
                'Encrypted credentials will NOT persist across restarts. ' +
                'Set ENCRYPTION_KEY in production!'
            );
        } else {
            this.isDevMode = false;
            // Validate key length
            if (secret.length !== 32) {
                throw new Error(
                    `ENCRYPTION_KEY must be exactly 32 characters (got ${secret.length}). ` +
                    'Generate one with: node -e "console.log(require(\'crypto\').randomBytes(16).toString(\'hex\'))"'
                );
            }
            this.key = Buffer.from(secret, 'utf-8');
            this.logger.log('Encryption service initialized with configured key');
        }
    }

    /**
     * Check if running in development mode
     */
    isDevelopmentMode(): boolean {
        return this.isDevMode;
    }

    /**
     * Encrypt a string value
     */
    encrypt(text: string): { iv: string; content: string } {
        const iv = crypto.randomBytes(16);
        const cipher = crypto.createCipheriv(this.algorithm, this.key, iv);
        let encrypted = cipher.update(text, 'utf-8', 'hex');
        encrypted += cipher.final('hex');
        return {
            iv: iv.toString('hex'),
            content: encrypted,
        };
    }

    /**
     * Decrypt an encrypted value
     */
    decrypt(hash: { iv: string; content: string }): string {
        try {
            const iv = Buffer.from(hash.iv, 'hex');
            const decipher = crypto.createDecipheriv(this.algorithm, this.key, iv);
            let decrypted = decipher.update(hash.content, 'hex', 'utf-8');
            decrypted += decipher.final('utf-8');
            return decrypted;
        } catch (error: any) {
            this.logger.error(`Decryption failed: ${error.message}`);
            throw new Error('Failed to decrypt value. The encryption key may have changed.');
        }
    }

    /**
     * Encrypt an object (JSON)
     */
    encryptObject(obj: object): { iv: string; content: string } {
        return this.encrypt(JSON.stringify(obj));
    }

    /**
     * Decrypt to an object
     */
    decryptObject<T = any>(hash: { iv: string; content: string }): T {
        const decrypted = this.decrypt(hash);
        return JSON.parse(decrypted);
    }

    /**
     * Generate a new encryption key (for CLI/setup tools)
     */
    static generateKey(): string {
        return crypto.randomBytes(16).toString('hex');
    }
}

import * as crypto from 'crypto';

/**
 * Password utility for secure hashing and verification
 * Uses PBKDF2 with scrypt-like security parameters
 */
export class PasswordUtil {
    private static readonly SALT_LENGTH = 16;
    private static readonly KEY_LENGTH = 64;
    private static readonly ITERATIONS = 10000;
    private static readonly DIGEST = 'sha512';

    /**
     * Hash a password using PBKDF2
     */
    static async hash(password: string): Promise<string> {
        return new Promise((resolve, reject) => {
            const salt = crypto.randomBytes(this.SALT_LENGTH).toString('hex');
            crypto.pbkdf2(
                password,
                salt,
                this.ITERATIONS,
                this.KEY_LENGTH,
                this.DIGEST,
                (err, derivedKey) => {
                    if (err) reject(err);
                    resolve(`${salt}:${this.ITERATIONS}:${derivedKey.toString('hex')}`);
                }
            );
        });
    }

    /**
     * Verify a password against a stored hash
     */
    static async verify(password: string, storedHash: string): Promise<boolean> {
        return new Promise((resolve, reject) => {
            const [salt, iterations, key] = storedHash.split(':');
            const iterationsNum = parseInt(iterations, 10);

            crypto.pbkdf2(
                password,
                salt,
                iterationsNum,
                this.KEY_LENGTH,
                this.DIGEST,
                (err, derivedKey) => {
                    if (err) reject(err);
                    resolve(derivedKey.toString('hex') === key);
                }
            );
        });
    }
}

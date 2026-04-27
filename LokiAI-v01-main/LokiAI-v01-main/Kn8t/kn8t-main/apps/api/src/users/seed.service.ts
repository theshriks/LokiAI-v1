import { Injectable, OnModuleInit, Logger } from '@nestjs/common';
import { UsersService } from './users.service';

@Injectable()
export class SeedService implements OnModuleInit {
    private readonly logger = new Logger('SeedService');

    constructor(private usersService: UsersService) { }

    async onModuleInit() {
        const adminEmail = 'admin@enterprise.com';
        const existing = await this.usersService.findOne(adminEmail);

        if (!existing) {
            this.logger.log(`Seeding default admin user: ${adminEmail}`);
            await this.usersService.create({
                email: adminEmail,
                passwordHash: 'admin123', // Will be hashed by UsersService.create
                role: 'admin',
            });
            this.logger.log('Default admin user created successfully.');
        } else {
            this.logger.debug('Admin user already exists, skipping seed.');
        }
    }
}

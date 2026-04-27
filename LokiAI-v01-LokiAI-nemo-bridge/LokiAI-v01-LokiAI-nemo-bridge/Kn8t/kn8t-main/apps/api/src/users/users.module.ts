import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { UsersService } from './users.service';
import { User } from './entities/user.entity';

import { SeedService } from './seed.service';

@Module({
    imports: [TypeOrmModule.forFeature([User])],
    providers: [UsersService, SeedService],
    exports: [UsersService],
})
export class UsersModule { }

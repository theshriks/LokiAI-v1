import { Controller, Post, Body, Get, Param, Delete } from '@nestjs/common';
import { CredentialsService } from './credentials.service';
import { CreateCredentialDto } from './dto/create-credential.dto';

@Controller('credentials')
export class CredentialsController {
    constructor(private readonly credentialsService: CredentialsService) { }

    @Post()
    create(@Body() createCredentialDto: CreateCredentialDto) {
        return this.credentialsService.create(createCredentialDto);
    }

    @Get()
    findAll() {
        return this.credentialsService.findAll();
    }

    @Post(':id/test')
    test(@Param('id') id: string) {
        return this.credentialsService.testCredential(id);
    }

    @Delete(':id')
    remove(@Param('id') id: string) {
        return this.credentialsService.remove(id);
    }
}

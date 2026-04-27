import { IsString, IsNotEmpty } from 'class-validator';

export class CreateCredentialDto {
    @IsString()
    @IsNotEmpty()
    name: string;

    @IsString()
    @IsNotEmpty()
    type: string;

    @IsString()
    @IsNotEmpty()
    value: string; // Plain text, will be encrypted
}

import { IsString, IsOptional, IsBoolean, ValidateNested } from 'class-validator';
import { Type } from 'class-transformer';

class WorkflowDefinition {
    nodes?: any[];
    edges?: any[];
}

export class UpdateWorkflowDto {
    @IsOptional()
    @IsString()
    name?: string;

    @IsOptional()
    @IsString()
    description?: string;

    @IsOptional()
    @IsBoolean()
    active?: boolean;

    @IsOptional()
    definition?: { nodes: any[]; edges: any[] };
}

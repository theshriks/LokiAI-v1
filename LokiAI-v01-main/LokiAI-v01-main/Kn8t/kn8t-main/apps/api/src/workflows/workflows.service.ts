import { Injectable, NotFoundException, Logger } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { Workflow } from './entities/workflow.entity';
import { CreateWorkflowDto } from './dto/create-workflow.dto';
import { UpdateWorkflowDto } from './dto/update-workflow.dto';
import { WorkflowVersion } from './entities/workflow-version.entity';

@Injectable()
export class WorkflowsService {
    private readonly logger = new Logger('WorkflowsService');

    constructor(
        @InjectRepository(Workflow)
        private workflowsRepository: Repository<Workflow>,
        @InjectRepository(WorkflowVersion)
        private workflowVersionsRepository: Repository<WorkflowVersion>,
    ) { }

    /**
     * Create a new workflow with initial version
     */
    async create(createWorkflowDto: CreateWorkflowDto): Promise<Workflow> {
        const { definition, ...workflowData } = createWorkflowDto;
        const workflow = this.workflowsRepository.create(workflowData);
        const savedWorkflow = await this.workflowsRepository.save(workflow);

        // Create initial version with definition if provided
        const version = this.workflowVersionsRepository.create({
            version: 1,
            definition: definition || { nodes: [], edges: [] },
            workflow: savedWorkflow,
            isActive: true,
        });
        await this.workflowVersionsRepository.save(version);

        this.logger.log(`Created workflow: ${savedWorkflow.id} (${savedWorkflow.name})`);
        return this.findOne(savedWorkflow.id);
    }

    /**
     * Find all workflows
     */
    async findAll(): Promise<Workflow[]> {
        return this.workflowsRepository.find({
            order: { updatedAt: 'DESC' },
        });
    }

    /**
     * Find one workflow with versions
     */
    async findOne(id: string): Promise<Workflow> {
        const workflow = await this.workflowsRepository.findOne({
            where: { id },
            relations: ['versions'],
        });
        if (!workflow) {
            throw new NotFoundException(`Workflow with ID ${id} not found`);
        }
        // Sort versions by version number descending
        if (workflow.versions) {
            workflow.versions.sort((a, b) => b.version - a.version);
        }
        return workflow;
    }

    /**
     * Update workflow metadata and/or create new version
     */
    async update(id: string, updateWorkflowDto: UpdateWorkflowDto): Promise<Workflow> {
        const workflow = await this.findOne(id);

        // Update workflow metadata
        if (updateWorkflowDto.name !== undefined) {
            workflow.name = updateWorkflowDto.name;
        }
        if (updateWorkflowDto.description !== undefined) {
            workflow.description = updateWorkflowDto.description;
        }
        if (updateWorkflowDto.active !== undefined) {
            workflow.active = updateWorkflowDto.active;
        }

        await this.workflowsRepository.save(workflow);

        // If definition is provided, create or update version
        if (updateWorkflowDto.definition) {
            await this.updateVersion(workflow.id, updateWorkflowDto.definition);
        }

        this.logger.log(`Updated workflow: ${workflow.id}`);
        return this.findOne(id);
    }

    /**
     * Update the active version's definition
     */
    async updateVersion(workflowId: string, definition: any): Promise<WorkflowVersion> {
        const workflow = await this.findOne(workflowId);

        // Find or create active version
        let activeVersion = workflow.versions?.find(v => v.isActive);

        if (!activeVersion) {
            // Create new version
            activeVersion = this.workflowVersionsRepository.create({
                version: 1,
                definition,
                workflow: workflow,
                isActive: true,
            });
        } else {
            // Update existing version
            activeVersion.definition = definition;
        }

        const saved = await this.workflowVersionsRepository.save(activeVersion);
        this.logger.log(`Updated version ${saved.version} for workflow ${workflowId}`);
        return saved;
    }

    /**
     * Create a new version (for version history)
     */
    async createNewVersion(workflowId: string, definition: any, changelog?: string): Promise<WorkflowVersion> {
        const workflow = await this.findOne(workflowId);

        // Deactivate current versions
        await this.workflowVersionsRepository.update(
            { workflowId },
            { isActive: false }
        );

        // Get next version number
        const maxVersion = Math.max(...(workflow.versions?.map(v => v.version) || [0]));

        // Create new version
        const version = this.workflowVersionsRepository.create({
            version: maxVersion + 1,
            definition,
            workflow: workflow,
            isActive: true,
        });

        const saved = await this.workflowVersionsRepository.save(version);
        this.logger.log(`Created version ${saved.version} for workflow ${workflowId}`);
        return saved;
    }

    /**
     * Delete a workflow
     */
    async remove(id: string): Promise<void> {
        const workflow = await this.findOne(id);
        await this.workflowsRepository.remove(workflow);
        this.logger.log(`Deleted workflow: ${id}`);
    }

    /**
     * Toggle workflow active state
     */
    async toggleActive(id: string): Promise<Workflow> {
        const workflow = await this.findOne(id);
        workflow.active = !workflow.active;
        await this.workflowsRepository.save(workflow);
        this.logger.log(`Workflow ${id} active: ${workflow.active}`);
        return workflow;
    }

    /**
     * Duplicate a workflow
     */
    async duplicate(id: string): Promise<Workflow> {
        const original = await this.findOne(id);

        // Create new workflow
        const newWorkflow = await this.create({
            name: `${original.name} (Copy)`,
            description: original.description,
        });

        // Copy the active version's definition
        const activeVersion = original.versions?.find(v => v.isActive);
        if (activeVersion) {
            await this.updateVersion(newWorkflow.id, activeVersion.definition);
        }

        this.logger.log(`Duplicated workflow ${id} as ${newWorkflow.id}`);
        return this.findOne(newWorkflow.id);
    }
}

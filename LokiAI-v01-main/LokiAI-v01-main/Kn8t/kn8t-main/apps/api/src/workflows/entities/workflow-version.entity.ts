import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, ManyToOne, JoinColumn } from 'typeorm';
import { Workflow } from './workflow.entity';

@Entity('workflow_versions')
export class WorkflowVersion {
    @PrimaryGeneratedColumn('uuid')
    id: string;

    @Column()
    version: number;

    @Column('simple-json')
    definition: any; // simple-json works with SQLite

    @Column({ default: false })
    isActive: boolean;

    @CreateDateColumn()
    createdAt: Date;

    @Column()
    workflowId: string;

    @ManyToOne(() => Workflow, (workflow) => workflow.versions, { onDelete: 'CASCADE' })
    @JoinColumn({ name: 'workflowId' })
    workflow: Workflow;
}

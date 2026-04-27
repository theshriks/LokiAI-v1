import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn, ManyToOne } from 'typeorm';
import { Workflow } from '../../workflows/entities/workflow.entity';
import { WorkflowVersion } from '../../workflows/entities/workflow-version.entity';

export enum ExecutionStatus {
    PENDING = 'PENDING',
    RUNNING = 'RUNNING',
    COMPLETED = 'COMPLETED',
    FAILED = 'FAILED',
}

@Entity('executions')
export class Execution {
    @PrimaryGeneratedColumn('uuid')
    id: string;

    @Column({ default: 'PENDING' })
    status: string; // Using string instead of enum for SQLite compatibility

    @Column({ type: 'simple-json', nullable: true })
    triggerData: any;

    @CreateDateColumn()
    startTime: Date;

    @Column({ nullable: true })
    endTime: Date;

    @ManyToOne(() => Workflow)
    workflow: Workflow;

    @Column()
    workflowId: string;

    @ManyToOne(() => WorkflowVersion)
    workflowVersion: WorkflowVersion;

    @Column()
    workflowVersionId: string;
}

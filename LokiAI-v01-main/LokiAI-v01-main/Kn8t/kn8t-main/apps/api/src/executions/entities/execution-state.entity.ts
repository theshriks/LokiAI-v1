import { Entity, Column, PrimaryGeneratedColumn, ManyToOne, CreateDateColumn, UpdateDateColumn } from 'typeorm';
import { Execution } from './execution.entity';

export enum StepStatus {
    PENDING = 'PENDING',
    RUNNING = 'RUNNING',
    COMPLETED = 'COMPLETED',
    FAILED = 'FAILED',
    SKIPPED = 'SKIPPED',
    WAITING = 'WAITING',
}

@Entity('execution_state')
export class ExecutionState {
    @PrimaryGeneratedColumn('uuid')
    id: string;

    @ManyToOne(() => Execution, { onDelete: 'CASCADE' })
    execution: Execution;

    @Column()
    executionId: string;

    @Column()
    nodeId: string;

    @Column({ nullable: true })
    nodeType: string;

    @Column({ default: 'PENDING' })
    status: string;

    @Column({ type: 'simple-json', nullable: true })
    input: any;

    @Column({ type: 'simple-json', nullable: true })
    output: any;

    @Column({ type: 'text', nullable: true })
    error: string;

    @Column({ default: 0 })
    retryCount: number;

    @CreateDateColumn()
    startTime: Date;

    @UpdateDateColumn()
    endTime: Date;

    @Column({ nullable: true })
    duration: number; // milliseconds
}

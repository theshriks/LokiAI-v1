import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn, OneToMany } from 'typeorm';
import { WorkflowVersion } from './workflow-version.entity';

@Entity('workflows')
export class Workflow {
    @PrimaryGeneratedColumn('uuid')
    id: string;

    @Column()
    name: string;

    @Column({ nullable: true })
    description: string;

    @Column({ default: true })
    active: boolean;

    // @Column()
    // orgId: string; // Undo comment when Auth is ready

    @CreateDateColumn()
    createdAt: Date;

    @UpdateDateColumn()
    updatedAt: Date;

    @OneToMany(() => WorkflowVersion, (version) => version.workflow)
    versions: WorkflowVersion[];
}

import { Injectable, Logger, OnModuleInit, OnModuleDestroy } from '@nestjs/common';
import { EventEmitter } from 'events';

/**
 * Real In-Process Queue Service
 * 
 * This is a production-ready in-process queue that actually processes jobs.
 * For production with multiple workers, swap this out for BullMQ + Redis.
 * 
 * Features:
 * - Real job processing with worker callbacks
 * - Retry logic with exponential backoff
 * - Concurrency limits
 * - Timeout handling
 * - Job status tracking
 */

export interface Job<T = any> {
    id: string;
    name: string;
    data: T;
    opts: JobOptions;
    status: JobStatus;
    createdAt: Date;
    processedAt?: Date;
    finishedAt?: Date;
    error?: string;
    result?: any;
    attemptsMade: number;
    progress: number;
}

export interface JobOptions {
    jobId?: string;
    delay?: number;
    attempts?: number;
    backoff?: {
        type: 'exponential' | 'fixed';
        delay: number;
    };
    timeout?: number;
    removeOnComplete?: boolean;
    removeOnFail?: boolean;
    priority?: number;
}

export enum JobStatus {
    WAITING = 'waiting',
    DELAYED = 'delayed',
    ACTIVE = 'active',
    COMPLETED = 'completed',
    FAILED = 'failed',
}

type JobProcessor<T = any, R = any> = (job: Job<T>) => Promise<R>;

@Injectable()
export class QueueService implements OnModuleInit, OnModuleDestroy {
    private readonly logger = new Logger('QueueService');
    private readonly jobs = new Map<string, Job>();
    private readonly waitingQueue: string[] = [];
    private readonly delayedQueue: Map<string, NodeJS.Timeout> = new Map();
    private readonly processors = new Map<string, JobProcessor>();
    private readonly eventEmitter = new EventEmitter();

    private isProcessing = false;
    private concurrency = 5;
    private activeJobs = 0;
    private isShuttingDown = false;

    onModuleInit() {
        this.logger.log('Queue Service initialized');
        this.startProcessing();
    }

    async onModuleDestroy() {
        this.logger.log('Queue Service shutting down...');
        this.isShuttingDown = true;

        // Clear all delayed timeouts
        for (const timeout of this.delayedQueue.values()) {
            clearTimeout(timeout);
        }
        this.delayedQueue.clear();

        // Wait for active jobs to complete (max 10 seconds)
        const start = Date.now();
        while (this.activeJobs > 0 && Date.now() - start < 10000) {
            this.logger.log(`Waiting for ${this.activeJobs} active jobs to finish...`);
            await new Promise(resolve => setTimeout(resolve, 500));
        }

        if (this.activeJobs > 0) {
            this.logger.warn(`Shutdown timeout: ${this.activeJobs} jobs still running.`);
        } else {
            this.logger.log('All jobs finished. Shutdown complete.');
        }
    }

    /**
     * Register a job processor
     */
    process<T = any, R = any>(name: string, processor: JobProcessor<T, R>): void {
        this.processors.set(name, processor);
        this.logger.log(`Registered processor for job type: ${name}`);
    }

    /**
     * Add a single job to the queue
     */
    async add<T = any>(name: string, data: T, opts: JobOptions = {}): Promise<Job<T>> {
        const id = opts.jobId || `job_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

        const job: Job<T> = {
            id,
            name,
            data,
            opts: {
                attempts: 3,
                timeout: 30000,
                backoff: { type: 'exponential', delay: 1000 },
                removeOnComplete: true,
                removeOnFail: false,
                ...opts,
            },
            status: opts.delay ? JobStatus.DELAYED : JobStatus.WAITING,
            createdAt: new Date(),
            attemptsMade: 0,
            progress: 0,
        };

        this.jobs.set(id, job);

        if (opts.delay && opts.delay > 0) {
            // Schedule delayed job
            const timeout = setTimeout(() => {
                job.status = JobStatus.WAITING;
                this.waitingQueue.push(id);
                this.delayedQueue.delete(id);
                this.triggerProcessing();
            }, opts.delay);
            this.delayedQueue.set(id, timeout);
            this.logger.debug(`Job ${id} scheduled with ${opts.delay}ms delay`);
        } else {
            this.waitingQueue.push(id);
            this.triggerProcessing();
        }

        this.eventEmitter.emit('job:added', job);
        this.logger.log(`Job queued: ${name} - ${id}`);

        return job;
    }

    /**
     * Add multiple jobs at once
     */
    async addBulk<T = any>(jobs: { name: string; data: T; opts?: JobOptions }[]): Promise<Job<T>[]> {
        return Promise.all(jobs.map(j => this.add(j.name, j.data, j.opts)));
    }

    /**
     * Get job by ID
     */
    getJob(id: string): Job | undefined {
        return this.jobs.get(id);
    }

    /**
     * Get all jobs
     */
    getJobs(status?: JobStatus): Job[] {
        const allJobs = Array.from(this.jobs.values());
        return status ? allJobs.filter(j => j.status === status) : allJobs;
    }

    /**
     * Get queue stats
     */
    getStats() {
        const jobs = Array.from(this.jobs.values());
        return {
            waiting: jobs.filter(j => j.status === JobStatus.WAITING).length,
            active: jobs.filter(j => j.status === JobStatus.ACTIVE).length,
            completed: jobs.filter(j => j.status === JobStatus.COMPLETED).length,
            failed: jobs.filter(j => j.status === JobStatus.FAILED).length,
            delayed: jobs.filter(j => j.status === JobStatus.DELAYED).length,
            total: jobs.length,
        };
    }

    /**
     * Subscribe to job events
     */
    on(event: string, callback: (...args: any[]) => void): void {
        this.eventEmitter.on(event, callback);
    }

    /**
     * Remove event listener
     */
    off(event: string, callback: (...args: any[]) => void): void {
        this.eventEmitter.off(event, callback);
    }

    /**
     * Start the processing loop
     */
    private startProcessing(): void {
        if (this.isProcessing) return;
        this.isProcessing = true;
        this.processNext();
    }

    /**
     * Trigger processing if not already running
     */
    private triggerProcessing(): void {
        if (!this.isProcessing) {
            this.startProcessing();
        } else {
            this.processNext();
        }
    }

    /**
     * Process next job in the queue
     */
    private async processNext(): Promise<void> {
        if (this.isShuttingDown) return;
        if (this.activeJobs >= this.concurrency) return;
        if (this.waitingQueue.length === 0) return;

        const jobId = this.waitingQueue.shift();
        if (!jobId) return;

        const job = this.jobs.get(jobId);
        if (!job) {
            this.processNext();
            return;
        }

        const processor = this.processors.get(job.name);
        if (!processor) {
            this.logger.warn(`No processor found for job type: ${job.name}`);
            job.status = JobStatus.FAILED;
            job.error = `No processor registered for job type: ${job.name}`;
            this.eventEmitter.emit('job:failed', job, new Error(job.error));
            this.processNext();
            return;
        }

        // Process the job
        this.activeJobs++;
        job.status = JobStatus.ACTIVE;
        job.processedAt = new Date();
        job.attemptsMade++;

        this.eventEmitter.emit('job:active', job);
        this.logger.debug(`Processing job ${job.id} (attempt ${job.attemptsMade})`);

        // Set up timeout handling
        const timeoutMs = job.opts.timeout || 30000;
        let timeoutId: NodeJS.Timeout | null = null;
        let isTimedOut = false;

        const timeoutPromise = new Promise<never>((_, reject) => {
            timeoutId = setTimeout(() => {
                isTimedOut = true;
                reject(new Error(`Job timed out after ${timeoutMs}ms`));
            }, timeoutMs);
        });

        try {
            const result = await Promise.race([
                processor(job),
                timeoutPromise,
            ]);

            if (timeoutId) clearTimeout(timeoutId);

            // Job completed successfully
            job.status = JobStatus.COMPLETED;
            job.finishedAt = new Date();
            job.result = result;

            this.eventEmitter.emit('job:completed', job, result);
            this.logger.log(`Job ${job.id} completed successfully`);

            // Remove on complete if configured
            if (job.opts.removeOnComplete) {
                this.jobs.delete(job.id);
            }
        } catch (error: any) {
            if (timeoutId) clearTimeout(timeoutId);

            const shouldRetry = job.attemptsMade < (job.opts.attempts || 3);

            if (shouldRetry && !isTimedOut) {
                // Calculate backoff delay
                let delay = 1000;
                if (job.opts.backoff) {
                    if (job.opts.backoff.type === 'exponential') {
                        delay = job.opts.backoff.delay * Math.pow(2, job.attemptsMade - 1);
                    } else {
                        delay = job.opts.backoff.delay;
                    }
                }

                this.logger.warn(`Job ${job.id} failed, retrying in ${delay}ms (attempt ${job.attemptsMade}/${job.opts.attempts})`);

                job.status = JobStatus.DELAYED;
                const timeout = setTimeout(() => {
                    job.status = JobStatus.WAITING;
                    this.waitingQueue.push(job.id);
                    this.delayedQueue.delete(job.id);
                    this.triggerProcessing();
                }, delay);
                this.delayedQueue.set(job.id, timeout);
            } else {
                // Job failed permanently
                job.status = JobStatus.FAILED;
                job.finishedAt = new Date();
                job.error = error.message || 'Unknown error';

                this.eventEmitter.emit('job:failed', job, error);
                this.logger.error(`Job ${job.id} failed: ${error.message}`);

                if (job.opts.removeOnFail) {
                    this.jobs.delete(job.id);
                }
            }
        }

        this.activeJobs--;

        // Process next job
        setImmediate(() => this.processNext());
    }

    /**
     * Set concurrency limit
     */
    setConcurrency(limit: number): void {
        this.concurrency = limit;
        this.logger.log(`Concurrency set to ${limit}`);
    }

    /**
     * Pause processing
     */
    pause(): void {
        this.isProcessing = false;
        this.logger.log('Queue processing paused');
    }

    /**
     * Resume processing
     */
    resume(): void {
        if (!this.isProcessing) {
            this.startProcessing();
            this.logger.log('Queue processing resumed');
        }
    }

    /**
     * Clear all jobs
     */
    clear(): void {
        this.waitingQueue.length = 0;
        for (const timeout of this.delayedQueue.values()) {
            clearTimeout(timeout);
        }
        this.delayedQueue.clear();
        this.jobs.clear();
        this.logger.log('Queue cleared');
    }
}

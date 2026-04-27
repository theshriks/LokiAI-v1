import { Injectable, Logger } from '@nestjs/common';

// In-memory mock queue - no Redis needed!
@Injectable()
export class MockQueueService {
    private readonly logger = new Logger('MockQueue');
    private jobs: any[] = [];

    async add(name: string, data: any, opts?: any) {
        const job = { id: `job_${Date.now()}`, name, data, opts };
        this.jobs.push(job);
        this.logger.log(`Job queued: ${name} - ${job.id}`);
        // In a real implementation, this would be processed by a worker
        // For demo purposes, we just log it
        return job;
    }

    async addBulk(jobs: { name: string; data: any; opts?: any }[]) {
        const results = jobs.map(j => this.add(j.name, j.data, j.opts));
        return Promise.all(results);
    }

    getJobs() {
        return this.jobs;
    }
}

export const MOCK_QUEUE_TOKEN = 'MOCK_QUEUE';

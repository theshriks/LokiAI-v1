import React, { useState, useEffect } from 'react';
import {
    CheckCircle2,
    XCircle,
    Clock,
    ChevronRight,
    RefreshCw,
    AlertTriangle,
    Terminal,
    Webhook,
    ArrowRight,
    History,
    Search
} from 'lucide-react';
import Badge from '../ui/Badge';
import Button from '../ui/Button';
import { executionApi } from '../../src/api';

// Shared execution types matching API
interface ExecutionStep {
    id: string;
    nodeId: string;
    nodeType: string;
    status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'SKIPPED';
    message?: string;
    output?: any;
    error?: string;
    startTime: string;
    endTime?: string;
    duration?: number;
}

interface Execution {
    id: string;
    workflowId: string;
    workflowName?: string;
    status: 'RUNNING' | 'COMPLETED' | 'FAILED' | 'QUEUED';
    triggerData: any;
    startTime: string;
    endTime?: string;
    duration?: number;
    steps?: ExecutionStep[];
    error?: string;
}

const ExecutionHistory: React.FC = () => {
    const [executions, setExecutions] = useState<Execution[]>([]);
    const [selectedExecution, setSelectedExecution] = useState<Execution | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [filter, setFilter] = useState<'all' | 'COMPLETED' | 'FAILED'>('all');
    const [searchTerm, setSearchTerm] = useState('');

    const fetchExecutions = async () => {
        setIsLoading(true);
        try {
            const data = await executionApi.getAll(50);
            setExecutions(data);
            if (data.length > 0 && !selectedExecution) {
                // Fetch full details for the first one
                const detail = await executionApi.getOne(data[0].id);
                setSelectedExecution(detail);
            }
        } catch (err) {
            console.error('Failed to fetch executions:', err);
        } finally {
            setIsLoading(false);
        }
    };

    useEffect(() => {
        fetchExecutions();
    }, []);

    const handleSelectExecution = async (exec: Execution) => {
        setIsLoading(true);
        try {
            const detail = await executionApi.getOne(exec.id);
            setSelectedExecution(detail);
        } catch (err) {
            console.error('Failed to fetch execution details:', err);
            setSelectedExecution(exec); // Fallback to shallow data
        } finally {
            setIsLoading(false);
        }
    };

    const getStatusIcon = (status: string) => {
        switch (status) {
            case 'COMPLETED':
                return <CheckCircle2 size={16} className="text-green-500" />;
            case 'FAILED':
                return <XCircle size={16} className="text-red-500" />;
            case 'RUNNING':
                return <RefreshCw size={16} className="text-blue-500 animate-spin" />;
            default:
                return <Clock size={16} className="text-slate-500" />;
        }
    };

    const getStepIcon = (status: string) => {
        switch (status) {
            case 'COMPLETED':
                return <CheckCircle2 size={14} className="text-green-500 flex-shrink-0" />;
            case 'FAILED':
                return <XCircle size={14} className="text-red-500 flex-shrink-0" />;
            case 'RUNNING':
                return <RefreshCw size={14} className="text-blue-500 flex-shrink-0 animate-spin" />;
            default:
                return <ArrowRight size={14} className="text-slate-500 flex-shrink-0" />;
        }
    };

    const formatTime = (dateStr: string) => {
        if (!dateStr) return 'N/A';
        return new Date(dateStr).toLocaleTimeString('en-US', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: true
        });
    };

    const formatDate = (dateStr: string) => {
        if (!dateStr) return 'N/A';
        return new Date(dateStr).toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric'
        });
    };

    const filteredExecutions = executions.filter(exec => {
        const matchesFilter = filter === 'all' || exec.status === filter;
        const matchesSearch = !searchTerm || exec.id.toLowerCase().includes(searchTerm.toLowerCase()) ||
            exec.workflowId.toLowerCase().includes(searchTerm.toLowerCase());
        return matchesFilter && matchesSearch;
    });

    const failureCount = executions.filter(e => e.status === 'FAILED').length;

    return (
        <div className="flex-1 flex flex-col h-full overflow-hidden bg-background">
            {/* Header */}
            <div className="px-8 py-6 border-b border-border">
                <div className="flex items-center justify-between">
                    <div>
                        <h1 className="text-2xl font-bold text-slate-100 flex items-center gap-2">
                            <History className="text-primary" />
                            Execution History
                        </h1>
                        <p className="text-slate-400 text-sm mt-1">Debug and monitor your workflow performance in real-time.</p>
                    </div>
                    <div className="flex items-center gap-3">
                        <Button
                            variant="secondary"
                            size="sm"
                            icon={<RefreshCw size={14} className={isLoading ? 'animate-spin' : ''} />}
                            onClick={fetchExecutions}
                            disabled={isLoading}
                        >
                            Refresh
                        </Button>
                    </div>
                </div>

                {/* Search and Quick Filters */}
                <div className="flex items-center justify-between mt-6">
                    <div className="flex items-center gap-6">
                        <div className="flex items-center gap-2">
                            <div className={`w-2 h-2 rounded-full ${failureCount > 0 ? 'bg-error animate-pulse' : 'bg-success'}`} />
                            <span className="text-sm text-slate-300">
                                <span className={failureCount > 0 ? 'font-semibold text-error' : 'font-semibold text-success'}>
                                    {failureCount} Failure{failureCount !== 1 ? 's' : ''}
                                </span>
                            </span>
                        </div>
                        <div className="h-4 w-px bg-border" />
                        <div className="flex items-center gap-2 text-sm text-slate-400 font-mono">
                            <Terminal size={14} />
                            <span>{executions.length} Total Runs</span>
                        </div>
                    </div>

                    <div className="flex items-center gap-3">
                        <div className="relative">
                            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
                            <input
                                type="text"
                                placeholder="Search ID..."
                                value={searchTerm}
                                onChange={(e) => setSearchTerm(e.target.value)}
                                className="pl-9 pr-4 py-1.5 rounded-lg bg-surface border border-border text-xs text-slate-200 focus:outline-none focus:border-primary/50"
                            />
                        </div>
                    </div>
                </div>
            </div>

            {/* Main Content */}
            <div className="flex-1 flex overflow-hidden">
                {/* Execution List Panel */}
                <div className="w-96 border-r border-border flex flex-col bg-surface/30">
                    {/* Filter Tabs */}
                    <div className="p-4 border-b border-border bg-[#0f1117]/50">
                        <div className="flex items-center gap-1 p-1 bg-background rounded-lg">
                            {(['all', 'COMPLETED', 'FAILED'] as const).map((f) => (
                                <button
                                    key={f}
                                    onClick={() => setFilter(f)}
                                    className={`flex-1 px-3 py-1.5 rounded-md text-[10px] font-bold uppercase tracking-wider transition-all ${filter === f
                                        ? 'bg-primary text-white shadow-lg'
                                        : 'text-slate-500 hover:text-slate-300'
                                        }`}
                                >
                                    {f === 'all' ? 'All' : f === 'COMPLETED' ? 'Success' : 'Failed'}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Execution List */}
                    <div className="flex-1 overflow-y-auto">
                        {filteredExecutions.length === 0 ? (
                            <div className="p-8 text-center text-slate-500 text-sm italic">
                                No executions matched your filters.
                            </div>
                        ) : (
                            filteredExecutions.map((exec) => (
                                <div
                                    key={exec.id}
                                    onClick={() => handleSelectExecution(exec)}
                                    className={`p-4 border-b border-border cursor-pointer transition-all ${selectedExecution?.id === exec.id
                                        ? 'bg-primary/5 border-l-4 border-l-primary'
                                        : 'hover:bg-surface border-l-4 border-l-transparent'
                                        }`}
                                >
                                    <div className="flex items-start justify-between gap-3">
                                        <div className="flex items-center gap-3 flex-1 min-w-0">
                                            {getStatusIcon(exec.status)}
                                            <div className="min-w-0 flex-1">
                                                <div className="flex items-center gap-2">
                                                    <span className="text-xs font-mono text-slate-100">{exec.id.split('-')[0]}...</span>
                                                    <span className="text-[10px] text-slate-500">{formatTime(exec.startTime)}</span>
                                                </div>
                                                <p className="text-sm text-slate-300 mt-1 flex items-center gap-1.5 truncate">
                                                    <Webhook size={12} className="text-primary/50" />
                                                    {exec.workflowId.split('-')[0]} (Workflow)
                                                </p>
                                                <div className="mt-2 flex items-center gap-2">
                                                    <Badge variant={exec.status === 'COMPLETED' ? 'success' : exec.status === 'FAILED' ? 'error' : 'default'} className="text-[10px]">
                                                        {exec.status}
                                                    </Badge>
                                                    {exec.duration && <span className="text-[10px] text-slate-600 font-mono">{exec.duration}ms</span>}
                                                </div>
                                            </div>
                                        </div>
                                        <ChevronRight
                                            size={16}
                                            className={`text-slate-600 flex-shrink-0 transition-transform ${selectedExecution?.id === exec.id ? 'rotate-90 text-primary' : ''
                                                }`}
                                        />
                                    </div>
                                </div>
                            ))
                        )}
                    </div>
                </div>

                {/* Log Details Panel */}
                <div className="flex-1 flex flex-col overflow-hidden bg-[#0d0f14]">
                    {selectedExecution ? (
                        <>
                            {/* Execution Header */}
                            <div className="p-6 border-b border-border bg-gradient-to-r from-[#0f1117] to-transparent">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <div className="flex items-center gap-3">
                                            {getStatusIcon(selectedExecution.status)}
                                            <h2 className="text-lg font-bold text-slate-100 font-mono">
                                                ID: {selectedExecution.id}
                                            </h2>
                                        </div>
                                        <p className="text-sm text-slate-500 mt-1 flex items-center gap-2">
                                            <Clock size={12} />
                                            Started at {formatDate(selectedExecution.startTime)} {formatTime(selectedExecution.startTime)}
                                            {selectedExecution.duration && (
                                                <>
                                                    <span className="text-slate-700">•</span>
                                                    <span>Completed in {selectedExecution.duration}ms</span>
                                                </>
                                            )}
                                        </p>
                                    </div>
                                    <div className="flex items-center gap-2">
                                        <Button variant="secondary" size="sm">Debug Workflow</Button>
                                        <Button variant="primary" size="sm">Resume Execution</Button>
                                    </div>
                                </div>

                                {/* Error Banner */}
                                {selectedExecution.status === 'FAILED' && selectedExecution.error && (
                                    <div className="mt-4 p-4 rounded-xl bg-red-900/20 border border-red-900/40 flex items-start gap-3 shadow-2xl">
                                        <AlertTriangle size={18} className="text-red-500 flex-shrink-0 mt-0.5" />
                                        <div>
                                            <p className="text-sm font-bold text-red-100">Execution Runtime Error</p>
                                            <p className="text-xs text-red-400 font-mono mt-1 leading-relaxed">{selectedExecution.error}</p>
                                        </div>
                                    </div>
                                )}
                            </div>

                            {/* Logs Output */}
                            <div className="flex-1 overflow-y-auto p-8 font-mono">
                                <div className="space-y-4">
                                    <div className="flex items-start gap-4 pb-4 border-b border-white/5">
                                        <div className="w-1 h-full bg-slate-800 absolute top-0 left-[35px]" />
                                        <History size={14} className="text-slate-600 mt-1 z-10" />
                                        <div className="flex-1">
                                            <p className="text-xs text-slate-500 uppercase tracking-widest font-bold">Execution Initialization</p>
                                            <p className="text-xs text-slate-400 mt-1">Worker initialized. Loading workflow definition and secrets...</p>
                                        </div>
                                    </div>

                                    {selectedExecution.steps && selectedExecution.steps.length > 0 ? (
                                        selectedExecution.steps.map((step, index) => (
                                            <div key={step.id} className="relative group">
                                                <div className="flex items-start gap-4">
                                                    {getStepIcon(step.status)}
                                                    <div className="flex-1">
                                                        <div className="flex items-center justify-between">
                                                            <div className="flex items-center gap-2">
                                                                <span className="text-[10px] text-slate-600">[{formatTime(step.startTime)}]</span>
                                                                <span className="text-xs font-bold text-slate-300">NODE: {step.nodeType}</span>
                                                                <code className="text-[10px] bg-slate-900 px-1.5 py-0.5 rounded text-slate-500 border border-slate-800">ID: {step.nodeId}</code>
                                                            </div>
                                                            <div className="flex items-center gap-2">
                                                                <Badge variant={step.status === 'COMPLETED' ? 'success' : step.status === 'FAILED' ? 'error' : 'default'} className="text-[9px] py-0">
                                                                    {step.status}
                                                                </Badge>
                                                                {step.duration && <span className="text-[10px] text-slate-700">{step.duration}ms</span>}
                                                            </div>
                                                        </div>

                                                        {step.output && (
                                                            <div className="mt-2 p-4 rounded-lg bg-black/40 border border-white/5 group-hover:border-primary/20 transition-colors">
                                                                <div className="flex items-center justify-between mb-2">
                                                                    <span className="text-[10px] text-slate-500 uppercase font-bold tracking-tighter">Output Data</span>
                                                                </div>
                                                                <pre className="text-xs text-blue-300/90 overflow-x-auto selection:bg-blue-500/20">
                                                                    {JSON.stringify(step.output, null, 2)}
                                                                </pre>
                                                            </div>
                                                        )}

                                                        {step.error && (
                                                            <div className="mt-2 p-4 rounded-lg bg-red-900/10 border border-red-900/30">
                                                                <p className="text-[10px] text-red-500 uppercase font-bold mb-1">Error Message</p>
                                                                <p className="text-xs text-red-400">{step.error}</p>
                                                            </div>
                                                        )}
                                                    </div>
                                                </div>
                                            </div>
                                        ))
                                    ) : (
                                        <div className="py-12 text-center">
                                            <Loader2 size={24} className="animate-spin text-slate-700 mx-auto mb-3" />
                                            <p className="text-sm text-slate-600">Waiting for execution logs...</p>
                                        </div>
                                    )}

                                    {selectedExecution.status === 'COMPLETED' && (
                                        <div className="flex items-center gap-4 pt-6 opacity-60 transition-opacity hover:opacity-100">
                                            <CheckCircle2 size={14} className="text-green-500" />
                                            <p className="text-xs text-green-500/80 font-bold uppercase tracking-widest">Workflow lifecycle completed successfully</p>
                                        </div>
                                    )}
                                </div>
                            </div>
                        </>
                    ) : (
                        <div className="flex-1 flex items-center justify-center text-slate-600">
                            <div className="text-center max-w-sm">
                                <div className="w-24 h-24 bg-surface rounded-full flex items-center justify-center mx-auto mb-6 border border-border">
                                    <Terminal size={40} className="text-slate-700" />
                                </div>
                                <h3 className="text-lg font-bold text-slate-300 mb-2">Detailed Runtime Visibility</h3>
                                <p className="text-sm">Select an execution from the left panel to inspect step-by-step logic, input/output data, and performance metrics.</p>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default ExecutionHistory;

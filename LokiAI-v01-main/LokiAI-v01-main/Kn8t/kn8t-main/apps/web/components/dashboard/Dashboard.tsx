import React, { useState, useEffect } from 'react';
import { Activity, CheckCircle, XCircle, Zap, ArrowUpRight, Loader2, RefreshCw } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import Badge from '../ui/Badge';
import { executionApi, workflowApi } from '../../src/api';

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState({
    total: 0,
    success: 0,
    failure: 0,
    running: 0,
    activeWorkflows: 0
  });
  const [recentExecutions, setRecentExecutions] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const [executionsStats, workflows, executions] = await Promise.all([
        executionApi.getStats(),
        workflowApi.getAll(),
        executionApi.getAll(10)
      ]);

      setStats({
        ...executionsStats,
        activeWorkflows: workflows.filter((w: any) => w.active).length
      });
      setRecentExecutions(executions);
    } catch (err) {
      console.error('Failed to fetch dashboard data:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    // Poll for updates every 30 seconds
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  const chartData = [
    { name: 'Total', success: stats.success, failure: stats.failure },
  ];

  const successRate = stats.total > 0 ? ((stats.success / stats.total) * 100).toFixed(1) : '0.0';

  const StatCard = ({ title, value, change, icon, color, loading }: any) => (
    <div className="bg-surface border border-border rounded-xl p-5 hover:border-primary/50 transition-all duration-300 group">
      <div className="flex items-start justify-between mb-4">
        <div>
          <p className="text-slate-500 text-xs font-bold uppercase tracking-widest">{title}</p>
          {loading ? (
            <div className="h-8 w-24 bg-slate-800 animate-pulse rounded mt-1" />
          ) : (
            <h3 className="text-2xl font-bold text-slate-100 mt-1">{value}</h3>
          )}
        </div>
        <div className={`p-2.5 rounded-xl bg-${color}-500/10 text-${color}-500 group-hover:scale-110 transition-transform`}>
          {icon}
        </div>
      </div>
      <div className="flex items-center text-[10px] font-bold uppercase tracking-tight">
        <span className="text-green-500 flex items-center">
          <ArrowUpRight size={10} className="mr-1" /> {change}
        </span>
        <span className="text-slate-600 ml-2">vs last session</span>
      </div>
    </div>
  );

  return (
    <div className="flex-1 overflow-y-auto p-8 bg-background custom-scrollbar">
      <div className="max-w-7xl mx-auto space-y-10">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-slate-100 tracking-tight">System Reliability</h1>
            <p className="text-slate-500 text-sm mt-1">Global execution metrics and health diagnostics.</p>
          </div>
          <button
            onClick={fetchData}
            className="p-2 rounded-lg bg-surface border border-border text-slate-400 hover:text-primary transition-colors"
          >
            <RefreshCw size={18} className={isLoading ? 'animate-spin' : ''} />
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <StatCard title="Total Executions" value={stats.total.toLocaleString()} change="+4.2%" icon={<Zap size={20} />} color="blue" loading={isLoading} />
          <StatCard title="Success Rate" value={`${successRate}%`} change="+0.1%" icon={<CheckCircle size={20} />} color="green" loading={isLoading} />
          <StatCard title="Total Failures" value={stats.failure.toLocaleString()} change="-12%" icon={<XCircle size={20} />} color="red" loading={isLoading} />
          <StatCard title="Active Workflows" value={stats.activeWorkflows} change="+1" icon={<Activity size={20} />} color="purple" loading={isLoading} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-10">
          <div className="lg:col-span-2 bg-surface border border-border rounded-2xl p-8 relative overflow-hidden">
            <div className="absolute top-0 right-0 p-8 opacity-5">
              <Activity size={120} />
            </div>
            <h3 className="text-sm font-bold text-slate-200 mb-8 uppercase tracking-widest flex items-center gap-2">
              <Zap size={14} className="text-primary" />
              Reliability Distribution
            </h3>
            <div className="h-72 w-full min-h-[300px]">
              {isLoading ? (
                <div className="w-full h-full flex items-center justify-center">
                  <Loader2 className="animate-spin text-primary" size={40} />
                </div>
              ) : (
                <ResponsiveContainer width="99%" height="100%">
                  <BarChart data={chartData} layout="vertical" margin={{ left: -20, right: 20, top: 20, bottom: 20 }}>
                    <XAxis type="number" hide />
                    <YAxis dataKey="name" type="category" hide />
                    <Tooltip
                      cursor={{ fill: 'transparent' }}
                      contentStyle={{ backgroundColor: '#0f1117', border: '1px solid #1e293b', borderRadius: '12px' }}
                    />
                    <Bar dataKey="success" fill="#3b82f6" radius={[0, 4, 4, 0]} barSize={40} />
                    <Bar dataKey="failure" fill="#ef4444" radius={[0, 4, 4, 0]} barSize={40} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
            <div className="mt-6 flex gap-6">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-blue-500" />
                <span className="text-xs text-slate-400 font-bold uppercase tracking-tighter">Completed Runs</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-red-500" />
                <span className="text-xs text-slate-400 font-bold uppercase tracking-tighter">System Failures</span>
              </div>
            </div>
          </div>

          <div className="bg-surface border border-border rounded-2xl p-8 flex flex-col shadow-xl">
            <h3 className="text-sm font-bold text-slate-200 mb-6 uppercase tracking-widest">Recent Activity</h3>
            <div className="flex-1 overflow-y-auto space-y-4 pr-2 custom-scrollbar">
              {isLoading ? (
                Array.from({ length: 5 }).map((_, i) => (
                  <div key={i} className="h-14 w-full bg-slate-800 animate-pulse rounded-xl" />
                ))
              ) : recentExecutions.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full text-slate-500 italic text-sm">
                  <Zap size={30} className="mb-2 opacity-20" />
                  No activity recorded.
                </div>
              ) : (
                recentExecutions.map((exec) => (
                  <div key={exec.id} className="flex items-center justify-between p-4 rounded-xl border border-border bg-[#0a0c10] hover:border-primary/30 transition-all duration-200 group">
                    <div className="flex items-center gap-4">
                      <div className={`w-2 h-2 rounded-full shadow-[0_0_8px] ${exec.status === 'COMPLETED' ? 'bg-green-500 shadow-green-500/50' :
                        exec.status === 'FAILED' ? 'bg-red-500 shadow-red-500/50' :
                          'bg-blue-500 shadow-blue-500/50'
                        }`} />
                      <div>
                        <p className="text-xs font-bold text-slate-200 group-hover:text-primary transition-colors font-mono">{exec.id.split('-')[0]}</p>
                        <p className="text-[10px] text-slate-500 mt-0.5">{new Date(exec.startTime).toLocaleTimeString()}</p>
                      </div>
                    </div>
                    <Badge variant={exec.status === 'COMPLETED' ? 'success' : exec.status === 'FAILED' ? 'error' : 'default'} className="text-[9px]">
                      {exec.duration ? `${exec.duration}ms` : exec.status}
                    </Badge>
                  </div>
                ))
              )}
            </div>
            <button className="mt-8 w-full py-3 text-xs font-bold text-slate-500 hover:text-primary transition-colors border-t border-border flex items-center justify-center gap-2 uppercase tracking-widest">
              Audit Performance
              <ArrowUpRight size={14} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
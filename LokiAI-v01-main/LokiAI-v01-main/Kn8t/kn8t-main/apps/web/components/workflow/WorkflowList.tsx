import React from 'react'; // Fixed import
import { useQuery } from '@tanstack/react-query';
import { workflowApi } from '../../src/api';
import { Plus, Search, MoreVertical, Play, Edit3, Trash2 } from 'lucide-react';
import { Workflow, WorkflowStatus } from '../../types';

interface WorkflowListProps {
  onSelectWorkflow: (id: string) => void;
  onCreateWorkflow: () => void;
}

const WorkflowList: React.FC<WorkflowListProps> = ({ onSelectWorkflow, onCreateWorkflow }) => {
  const { data: workflows, isLoading, error } = useQuery({
    queryKey: ['workflows'],
    queryFn: workflowApi.getAll,
  });

  if (isLoading) return <div className="p-8 text-center text-slate-400">Loading workflows...</div>;
  if (error) return <div className="p-8 text-center text-red-400">Error loading workflows</div>;

  return (
    <div className="flex flex-col h-full w-full bg-slate-900">
      {/* Header */}
      <div className="flex items-center justify-between px-8 py-6 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-semibold text-slate-100">Workflows</h1>
          <p className="text-slate-400 mt-1">Manage and monitor your automation pipelines</p>
        </div>
        <button
          onClick={onCreateWorkflow}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-lg transition-colors font-medium"
        >
          <Plus size={20} />
          New Workflow
        </button>
      </div>

      {/* List */}
      <div className="flex-1 overflow-y-auto p-8">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {workflows?.map((workflow: Workflow) => (
            <div
              key={workflow.id}
              onClick={() => onSelectWorkflow(workflow.id)}
              className="group bg-slate-800 border border-slate-700 rounded-xl p-5 hover:border-blue-500/50 hover:shadow-lg hover:shadow-blue-500/10 transition-all cursor-pointer"
            >
              <div className="flex justify-between items-start mb-4">
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${workflow.active ? 'bg-green-500/10 text-green-500' : 'bg-slate-700 text-slate-400'}`}>
                    <Play size={20} />
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-100 group-hover:text-blue-400 transition-colors">{workflow.name}</h3>
                    <span className="text-xs text-slate-500">Last run: {workflow.updatedAt}</span>
                  </div>
                </div>
                <button className="text-slate-500 hover:text-slate-300 p-1 opacity-0 group-hover:opacity-100 transition-opacity">
                  <MoreVertical size={18} />
                </button>
              </div>

              <div className="flex items-center gap-2 mt-4 text-sm text-slate-400">
                <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${workflow.active ? 'bg-green-500/10 text-green-400' : 'bg-slate-700 text-slate-400'}`}>
                  {workflow.active ? 'Active' : 'Inactive'}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default WorkflowList;
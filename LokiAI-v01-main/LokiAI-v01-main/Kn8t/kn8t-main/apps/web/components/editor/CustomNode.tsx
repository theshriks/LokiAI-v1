import React, { memo } from 'react';
import { Handle, Position, NodeProps } from 'reactflow';
import { MoreHorizontal, AlertCircle, Loader2, CheckCircle } from 'lucide-react';
import { NODE_TYPES_LIST } from '../../constants';

// Define a type for your custom node data
type CustomNodeData = {
  label: string;
  type: string;
  status?: 'idle' | 'running' | 'success' | 'error';
  errorMessage?: string;
  config?: Record<string, any>;
  selected?: boolean;
};

const CustomNode = ({ data, selected }: NodeProps<CustomNodeData>) => {
  const nodeDef = NODE_TYPES_LIST.find(n => n.type === data.type) || NODE_TYPES_LIST[0];
  const isTrigger = data.type?.startsWith('trigger');
  const isIfNode = data.type === 'n.if';

  const getStatusColor = () => {
    switch (data.status) {
      case 'running': return 'border-blue-500 ring-1 ring-blue-500/50 animate-pulse';
      case 'success': return 'border-green-500';
      case 'error': return 'border-red-500 ring-1 ring-red-500/50';
      default: return selected ? 'border-primary ring-2 ring-primary/30' : 'border-border hover:border-slate-500';
    }
  };

  const getStatusIcon = () => {
    switch (data.status) {
      case 'running': return <Loader2 size={12} className="animate-spin text-blue-400" />;
      case 'success': return <CheckCircle size={12} className="text-green-400" />;
      case 'error': return <AlertCircle size={12} className="text-red-400" />;
      default: return null;
    }
  };

  const getNodePreview = () => {
    if (!data.config) return 'Click to configure';

    switch (data.type) {
      case 'trigger.webhook':
        return data.config.path ? `${data.config.method || 'POST'} ${data.config.path}` : 'Configure webhook...';
      case 'trigger.cron':
        return data.config.expression || 'Set schedule...';
      case 'n.http':
        return data.config.url ? `${data.config.method || 'GET'} ${data.config.url.slice(0, 30)}...` : 'Configure URL...';
      case 'n.slack':
        return data.config.channel || 'Set channel...';
      case 'n.whatsapp':
        return data.config.to || 'Set phone number...';
      case 'n.email':
        return data.config.to || 'Set recipient...';
      case 'n.if':
        return data.config.field ? `${data.config.field} ${data.config.operator} ${data.config.value}` : 'Set condition...';
      case 'n.code':
        return 'Custom JavaScript';
      default:
        return 'Click to configure';
    }
  };

  return (
    <div className={`relative min-w-[200px] bg-surface rounded-lg shadow-lg border transition-all duration-200 group ${getStatusColor()}`}>

      {/* Input Handle - not for triggers */}
      {!isTrigger && (
        <Handle
          type="target"
          position={Position.Left}
          className="!w-3 !h-3 !bg-slate-400 !border-2 !border-surface group-hover:!bg-primary transition-colors"
        />
      )}

      {/* Header */}
      <div className="px-3 py-2 border-b border-border bg-[#0f1117]/30 flex items-center justify-between rounded-t-lg">
        <div className="flex items-center gap-2">
          <div className={`p-1 rounded ${isTrigger ? 'bg-primary/20 text-primary' : 'bg-slate-800 text-slate-300'}`}>
            {nodeDef?.icon}
          </div>
          <span className="text-xs font-semibold text-slate-300 uppercase tracking-wide opacity-80">
            {nodeDef?.category || 'Node'}
          </span>
        </div>
        <div className="flex items-center gap-1">
          {getStatusIcon()}
          <button className="text-slate-500 hover:text-slate-200">
            <MoreHorizontal size={14} />
          </button>
        </div>
      </div>

      {/* Body */}
      <div className="p-3">
        <p className="text-sm font-medium text-slate-100">{data.label}</p>
        <p className="text-[10px] text-slate-500 mt-1 truncate font-mono">
          {getNodePreview()}
        </p>
      </div>

      {/* Output Handle(s) */}
      {isIfNode ? (
        <>
          {/* True path */}
          <Handle
            type="source"
            position={Position.Right}
            id="true"
            style={{ top: '30%' }}
            className="!w-3 !h-3 !bg-green-400 !border-2 !border-surface"
          />
          {/* False path */}
          <Handle
            type="source"
            position={Position.Right}
            id="false"
            style={{ top: '70%' }}
            className="!w-3 !h-3 !bg-red-400 !border-2 !border-surface"
          />
        </>
      ) : (
        <Handle
          type="source"
          position={Position.Right}
          className="!w-3 !h-3 !bg-slate-400 !border-2 !border-surface group-hover:!bg-primary transition-colors"
        />
      )}

      {/* Error Message Tooltip */}
      {data.status === 'error' && data.errorMessage && (
        <div className="absolute top-full left-0 mt-2 w-full bg-red-900/90 text-red-100 text-[10px] p-2 rounded border border-red-700 z-50">
          {data.errorMessage}
        </div>
      )}
    </div>
  );
};

export default memo(CustomNode);
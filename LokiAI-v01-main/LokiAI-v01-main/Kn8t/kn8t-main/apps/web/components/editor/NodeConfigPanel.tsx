import React, { useState, useEffect } from 'react';
import { X, Save, Trash2, ExternalLink, AlertCircle } from 'lucide-react';
import Button from '../ui/Button';
import { Node } from 'reactflow';

// Schema-driven node configuration
const NODE_SCHEMAS: Record<string, NodeSchema> = {
  'trigger.webhook': {
    label: 'Webhook Trigger',
    properties: [
      { key: 'path', label: 'Webhook Path', type: 'string', placeholder: '/my-webhook', required: true },
      { key: 'method', label: 'HTTP Method', type: 'select', options: ['GET', 'POST', 'PUT', 'DELETE'], default: 'POST' },
      { key: 'authentication', label: 'Require Authentication', type: 'boolean', default: false },
    ],
  },
  'trigger.cron': {
    label: 'Schedule Trigger',
    properties: [
      { key: 'expression', label: 'Cron Expression', type: 'string', placeholder: '0 0 * * *', required: true },
      { key: 'timezone', label: 'Timezone', type: 'string', default: 'UTC' },
    ],
  },
  'n.http': {
    label: 'HTTP Request',
    properties: [
      { key: 'url', label: 'URL', type: 'string', placeholder: 'https://api.example.com', required: true },
      { key: 'method', label: 'Method', type: 'select', options: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'], default: 'GET' },
      { key: 'headers', label: 'Headers', type: 'json', default: {} },
      { key: 'body', label: 'Request Body', type: 'json' },
      { key: 'timeout', label: 'Timeout (ms)', type: 'number', default: 30000 },
    ],
  },
  'n.code': {
    label: 'Code',
    properties: [
      { key: 'code', label: 'JavaScript Code', type: 'code', default: '// Access input data via `input`\nreturn { result: input };' },
    ],
  },
  'n.if': {
    label: 'If / Else',
    properties: [
      { key: 'field', label: 'Field Path', type: 'string', placeholder: 'data.status', required: true },
      { key: 'operator', label: 'Operator', type: 'select', options: ['equals', 'not_equals', 'contains', 'gt', 'lt', 'gte', 'lte', 'exists', 'not_exists'], required: true },
      { key: 'value', label: 'Value', type: 'string' },
    ],
  },
  'n.slack': {
    label: 'Slack',
    properties: [
      { key: 'channel', label: 'Channel', type: 'string', placeholder: '#general', required: true },
      { key: 'message', label: 'Message', type: 'string', required: true },
      { key: 'credentials', label: 'Slack Credentials', type: 'credentials' },
    ],
  },
  'n.email': {
    label: 'Send Email',
    properties: [
      { key: 'to', label: 'To', type: 'string', placeholder: 'recipient@example.com', required: true },
      { key: 'subject', label: 'Subject', type: 'string', required: true },
      { key: 'body', label: 'Body', type: 'string', required: true },
      { key: 'credentials', label: 'SMTP Credentials', type: 'credentials' },
    ],
  },
  'n.postgres': {
    label: 'Postgres',
    properties: [
      { key: 'query', label: 'SQL Query', type: 'code', required: true },
      { key: 'credentials', label: 'Database Credentials', type: 'credentials' },
    ],
  },
  'n.whatsapp': {
    label: 'WhatsApp',
    properties: [
      { key: 'to', label: 'Phone Number', type: 'string', placeholder: '+1234567890 (with country code)', required: true },
      { key: 'message', label: 'Message', type: 'string', placeholder: 'Hello! This is an automated message.', required: true },
      { key: 'credentials', label: 'Twilio Credentials', type: 'credentials' },
    ],
  },
};

interface PropertySchema {
  key: string;
  label: string;
  type: 'string' | 'number' | 'boolean' | 'select' | 'json' | 'code' | 'credentials';
  placeholder?: string;
  required?: boolean;
  default?: any;
  options?: string[];
}

interface NodeSchema {
  label: string;
  properties: PropertySchema[];
}

interface NodeConfigPanelProps {
  node: Node | null;
  onClose: () => void;
  onUpdate: (id: string, data: any) => void;
  onDelete?: (id: string) => void;
}

const NodeConfigPanel: React.FC<NodeConfigPanelProps> = ({ node, onClose, onUpdate, onDelete }) => {
  const [config, setConfig] = useState<Record<string, any>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    if (node) {
      setConfig(node.data.config || {});
      setErrors({});
    }
  }, [node]);

  if (!node) return null;

  const schema = NODE_SCHEMAS[node.data.type] || {
    label: 'Node',
    properties: [],
  };

  const handleChange = (key: string, value: any) => {
    const newConfig = { ...config, [key]: value };
    setConfig(newConfig);

    // Clear error for this field
    if (errors[key]) {
      setErrors({ ...errors, [key]: '' });
    }
  };

  const validate = (): boolean => {
    const newErrors: Record<string, string> = {};

    for (const prop of schema.properties) {
      if (prop.required && !config[prop.key]) {
        newErrors[prop.key] = `${prop.label} is required`;
      }
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSave = () => {
    if (validate()) {
      onUpdate(node.id, { config });
    }
  };

  const handleDelete = () => {
    if (onDelete && window.confirm('Delete this node?')) {
      onDelete(node.id);
      onClose();
    }
  };

  const renderField = (prop: PropertySchema) => {
    const value = config[prop.key] ?? prop.default ?? '';
    const hasError = !!errors[prop.key];

    switch (prop.type) {
      case 'select':
        return (
          <select
            value={value}
            onChange={(e) => handleChange(prop.key, e.target.value)}
            className={`w-full bg-[#0f1117] border ${hasError ? 'border-red-500' : 'border-border'} rounded-md px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-primary`}
          >
            {prop.options?.map((opt) => (
              <option key={opt} value={opt}>{opt}</option>
            ))}
          </select>
        );

      case 'boolean':
        return (
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={!!value}
              onChange={(e) => handleChange(prop.key, e.target.checked)}
              className="w-4 h-4 rounded border-border bg-[#0f1117] text-primary focus:ring-primary"
            />
            <span className="text-sm text-slate-300">Enabled</span>
          </label>
        );

      case 'number':
        return (
          <input
            type="number"
            value={value}
            onChange={(e) => handleChange(prop.key, parseInt(e.target.value) || 0)}
            placeholder={prop.placeholder}
            className={`w-full bg-[#0f1117] border ${hasError ? 'border-red-500' : 'border-border'} rounded-md px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-primary`}
          />
        );

      case 'json':
        return (
          <textarea
            value={typeof value === 'object' ? JSON.stringify(value, null, 2) : value}
            onChange={(e) => {
              try {
                const parsed = JSON.parse(e.target.value);
                handleChange(prop.key, parsed);
              } catch {
                handleChange(prop.key, e.target.value);
              }
            }}
            placeholder={prop.placeholder || '{}'}
            className={`w-full bg-[#0f1117] border ${hasError ? 'border-red-500' : 'border-border'} rounded-md px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-primary font-mono min-h-[80px]`}
          />
        );

      case 'code':
        return (
          <textarea
            value={value}
            onChange={(e) => handleChange(prop.key, e.target.value)}
            placeholder={prop.placeholder}
            className={`w-full bg-[#0f1117] border ${hasError ? 'border-red-500' : 'border-border'} rounded-md px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-primary font-mono min-h-[120px]`}
          />
        );

      case 'credentials':
        return (
          <div className="p-3 border border-border border-dashed rounded bg-slate-900/50 text-center">
            <p className="text-xs text-slate-500">No credentials selected</p>
            <button className="text-xs text-primary mt-1 hover:underline">Select Credential</button>
          </div>
        );

      default:
        return (
          <input
            type="text"
            value={value}
            onChange={(e) => handleChange(prop.key, e.target.value)}
            placeholder={prop.placeholder}
            className={`w-full bg-[#0f1117] border ${hasError ? 'border-red-500' : 'border-border'} rounded-md px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-primary ${prop.type === 'code' ? 'font-mono' : ''}`}
          />
        );
    }
  };

  return (
    <div className="w-96 bg-surface border-l border-border h-full flex flex-col shadow-xl z-20">
      {/* Header */}
      <div className="h-14 border-b border-border flex items-center justify-between px-4 bg-[#0f1117]">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-slate-200">Configuration</span>
          <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
            {schema.label}
          </span>
        </div>
        <button onClick={onClose} className="text-slate-500 hover:text-slate-200">
          <X size={18} />
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* Node Name */}
        <div className="space-y-2">
          <label className="text-xs font-semibold text-slate-400 uppercase tracking-wide">Node Name</label>
          <input
            type="text"
            value={node.data.label}
            onChange={(e) => onUpdate(node.id, { label: e.target.value })}
            className="w-full bg-[#0f1117] border border-border rounded-md px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary"
          />
        </div>

        {/* Dynamic Fields */}
        <div className="space-y-4 pt-4 border-t border-border">
          <div className="flex items-center justify-between">
            <label className="text-xs font-semibold text-slate-400 uppercase tracking-wide">Parameters</label>
            <button className="text-[10px] text-primary hover:underline flex items-center gap-1">
              Docs <ExternalLink size={10} />
            </button>
          </div>

          {schema.properties.length === 0 ? (
            <p className="text-sm text-slate-500 italic">No configuration required for this node.</p>
          ) : (
            schema.properties.map((prop) => (
              <div key={prop.key} className="space-y-2">
                <label className="text-xs text-slate-400 flex items-center gap-1">
                  {prop.label}
                  {prop.required && <span className="text-red-400">*</span>}
                </label>
                {renderField(prop)}
                {errors[prop.key] && (
                  <p className="text-xs text-red-400 flex items-center gap-1">
                    <AlertCircle size={10} />
                    {errors[prop.key]}
                  </p>
                )}
              </div>
            ))
          )}
        </div>

        {/* Notes */}
        <div className="space-y-2">
          <label className="text-xs font-semibold text-slate-400 uppercase tracking-wide">Notes</label>
          <textarea
            value={config.notes || ''}
            onChange={(e) => handleChange('notes', e.target.value)}
            className="w-full bg-[#0f1117] border border-border rounded-md px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-primary min-h-[80px]"
            placeholder="Add description for documentation..."
          />
        </div>
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-border bg-[#0f1117] flex justify-between items-center">
        <button
          onClick={handleDelete}
          className="text-red-400 hover:text-red-300 p-2 rounded hover:bg-red-900/20 transition-colors"
        >
          <Trash2 size={18} />
        </button>
        <Button size="sm" icon={<Save size={16} />} onClick={handleSave}>
          Save Changes
        </Button>
      </div>
    </div>
  );
};

export default NodeConfigPanel;
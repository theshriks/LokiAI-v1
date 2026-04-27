import React, { useState, useCallback, useEffect, useRef } from 'react';
import ReactFlow, {
  Background,
  Controls,
  Connection,
  Edge,
  addEdge,
  useNodesState,
  useEdgesState,
  Node,
  ReactFlowProvider,
  Panel,
  useReactFlow,
  ReactFlowInstance
} from 'reactflow';
import { Play, Save, Settings, Layers, Code, ChevronUp, History, Sparkles, Loader2 } from 'lucide-react';
import CustomNode from './CustomNode';
import NodeConfigPanel from './NodeConfigPanel';
import EditableJsonEditor from './JsonEditor';
import AIChatPanel from './AIChatPanel';
import Button from '../ui/Button';
import Badge from '../ui/Badge';
import { NODE_TYPES_LIST } from '../../constants';
import { EditorMode, Environment } from '../../types';
import { api } from '../../src/api';
import { indexedDBService, DraftWorkflow } from '../../src/indexeddb';

const nodeTypes = {
  custom: CustomNode,
};

interface WorkflowEditorProps {
  workflowId: string | null;
  onWorkflowIdChange?: (id: string) => void;
}

const WorkflowEditorInner: React.FC<WorkflowEditorProps> = ({ workflowId, onWorkflowIdChange }) => {
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const [mode, setMode] = useState<EditorMode>('VISUAL');
  const [environment, setEnvironment] = useState<Environment>(Environment.DEV);
  const [executionPanelOpen, setExecutionPanelOpen] = useState(false);
  const [workflowName, setWorkflowName] = useState('New Workflow');
  const [isSaving, setIsSaving] = useState(false);
  const [isExecuting, setIsExecuting] = useState(false);
  const [isDirty, setIsDirty] = useState(false);
  const [lastSaved, setLastSaved] = useState<Date | null>(null);
  const [reactFlowInstance, setReactFlowInstance] = useState<ReactFlowInstance | null>(null);
  const { screenToFlowPosition } = useReactFlow();

  // Generate unique ID
  const generateId = () => `node_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

  // Load workflow or draft
  useEffect(() => {
    const loadWorkflow = async () => {
      if (workflowId) {
        try {
          // First check for unsaved draft
          const draft = await indexedDBService.getDraft(workflowId);
          if (draft && draft.isDirty) {
            const useDraft = window.confirm('You have unsaved changes from a previous session. Restore them?');
            if (useDraft) {
              setNodes(draft.nodes as Node[]);
              setEdges(draft.edges as Edge[]);
              setWorkflowName(draft.name);
              setIsDirty(true);
              return;
            }
          }

          // Load from API
          const res = await api.get(`/workflows/${workflowId}`);
          const wf = res.data;
          setWorkflowName(wf.name);
          const version = wf.versions?.find((v: any) => v.isActive) || wf.versions?.[0];
          if (version && version.definition) {
            // Transform nodes for React Flow
            const transformedNodes = version.definition.nodes.map((n: any) => ({
              ...n,
              type: 'custom'
            }));
            setNodes(transformedNodes || []);
            setEdges(version.definition.edges || []);
          }
        } catch (err) {
          console.error('Failed to load workflow:', err);
        }
      } else {
        // New workflow - check for drafts
        const draft = await indexedDBService.getDraft('new');
        if (draft && draft.nodes.length > 0) {
          const useDraft = window.confirm('You have an unsaved new workflow. Restore it?');
          if (useDraft) {
            setNodes(draft.nodes as Node[]);
            setEdges(draft.edges as Edge[]);
            setWorkflowName(draft.name);
            setIsDirty(true);
          }
        }
      }
    };
    loadWorkflow();
  }, [workflowId, setNodes, setEdges]);

  // Auto-save draft to IndexedDB
  useEffect(() => {
    if (nodes.length > 0 || edges.length > 0) {
      const draft: DraftWorkflow = {
        id: workflowId || 'new',
        name: workflowName,
        nodes: nodes,
        edges: edges,
        lastModified: Date.now(),
        isDirty: isDirty,
        autoSave: true,
      };
      indexedDBService.saveDraft(draft).catch(console.error);
    }
  }, [nodes, edges, workflowName, workflowId, isDirty]);

  // Mark as dirty on changes
  useEffect(() => {
    if (lastSaved) {
      setIsDirty(true);
    }
  }, [nodes, edges]);

  const handleSave = async () => {
    setIsSaving(true);
    try {
      if (workflowId) {
        await api.patch(`/workflows/${workflowId}`, {
          name: workflowName,
          definition: { nodes, edges },
        });
      } else {
        const res = await api.post('/workflows', {
          name: workflowName,
          definition: { nodes, edges },
        });
        const newWorkflow = res.data;
        if (onWorkflowIdChange) {
          onWorkflowIdChange(newWorkflow.id);
        }
      }
      setLastSaved(new Date());
      setIsDirty(false);
      await indexedDBService.deleteDraft(workflowId || 'new');
    } catch (err) {
      console.error('Save failed:', err);
      alert('Failed to save workflow');
    } finally {
      setIsSaving(false);
    }
  };

  const handleExecute = async () => {
    if (!workflowId) {
      alert('Please save the workflow first.');
      return;
    }
    setIsExecuting(true);
    try {
      await api.post(`/engine/execute/${workflowId}`, {});
      setExecutionPanelOpen(true);
    } catch (err: any) {
      alert('Execution failed: ' + (err.message || 'Unknown error'));
    } finally {
      setIsExecuting(false);
    }
  };

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge({
      ...params,
      animated: false,
      style: { stroke: '#64748b', strokeWidth: 2 },
    }, eds)),
    [setEdges]
  );

  const onNodeClick = useCallback((_: React.MouseEvent, node: Node) => {
    setSelectedNode(node);
  }, []);

  const onPaneClick = useCallback(() => {
    setSelectedNode(null);
  }, []);

  // Drag and Drop Handler
  const onDragOver = useCallback((event: React.DragEvent) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
  }, []);

  const onDrop = useCallback(
    (event: React.DragEvent) => {
      event.preventDefault();

      const type = event.dataTransfer.getData('application/reactflow');
      if (!type || !reactFlowInstance) return;

      const position = screenToFlowPosition({
        x: event.clientX,
        y: event.clientY,
      });

      const nodeInfo = NODE_TYPES_LIST.find(n => n.type === type);
      const newNode: Node = {
        id: generateId(),
        type: 'custom',
        position,
        data: {
          label: nodeInfo?.label || type,
          type: type,
          status: 'idle',
          config: {},
        },
      };

      setNodes((nds) => nds.concat(newNode));
      setIsDirty(true);
    },
    [reactFlowInstance, screenToFlowPosition, setNodes]
  );

  // Handle JSON editor updates
  const handleJsonUpdate = useCallback((newNodes: any[], newEdges: any[]) => {
    // Transform nodes to ReactFlow format
    const transformedNodes = newNodes.map(node => ({
      ...node,
      type: 'custom', // Always use custom node type for rendering
    }));
    setNodes(transformedNodes);
    setEdges(newEdges);
    setIsDirty(true);
  }, [setNodes, setEdges]);

  // Handle AI-generated workflow
  const handleAIWorkflow = useCallback((workflow: { nodes: any[]; edges: any[] }) => {
    const transformedNodes = workflow.nodes.map(node => ({
      ...node,
      type: 'custom',
    }));
    setNodes(transformedNodes);
    setEdges(workflow.edges);
    setIsDirty(true);
    setMode('VISUAL'); // Switch back to visual after applying
  }, [setNodes, setEdges]);

  const onDragStart = (event: React.DragEvent, nodeType: string) => {
    event.dataTransfer.setData('application/reactflow', nodeType);
    event.dataTransfer.effectAllowed = 'move';
  };

  return (
    <div className="flex flex-col h-full bg-background">
      {/* Editor Header */}
      <div className="h-14 border-b border-border bg-[#0f1117] flex items-center justify-between px-4">
        <div className="flex items-center gap-4">
          <div>
            <input
              type="text"
              value={workflowName}
              onChange={(e) => { setWorkflowName(e.target.value); setIsDirty(true); }}
              className="text-sm font-bold text-slate-100 bg-transparent border-none focus:outline-none focus:bg-slate-800 px-1 py-0.5 rounded"
            />
            <p className="text-[10px] text-slate-400 flex items-center gap-1 px-1">
              {isDirty ? (
                <span className="text-yellow-400">● Unsaved changes</span>
              ) : lastSaved ? (
                <>
                  <span className="w-1.5 h-1.5 rounded-full bg-green-500" />
                  Saved {lastSaved.toLocaleTimeString()}
                </>
              ) : (
                <span className="text-slate-500">Not saved</span>
              )}
            </p>
          </div>
          <div className="h-6 w-px bg-border mx-2" />
          <div className="flex items-center bg-surface border border-border rounded-lg p-0.5">
            {[Environment.DEV, Environment.STAGING, Environment.PROD].map((env) => (
              <button
                key={env}
                onClick={() => setEnvironment(env)}
                className={`px-3 py-1 text-xs font-medium rounded-md transition-all ${environment === env
                  ? env === Environment.PROD
                    ? 'bg-blue-900/40 text-blue-200 shadow-sm'
                    : env === Environment.STAGING
                      ? 'bg-orange-900/40 text-orange-200 shadow-sm'
                      : 'bg-slate-700 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
                  }`}
              >
                {env === Environment.DEV ? 'Dev' : env === Environment.STAGING ? 'Stage' : 'Prod'}
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Mode Switcher */}
          <div className="flex items-center bg-surface border border-border rounded-lg p-0.5 mr-2">
            <button
              onClick={() => setMode('VISUAL')}
              className={`p-1.5 rounded transition-colors ${mode === 'VISUAL' ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-slate-200'}`}
              title="Visual Editor"
            >
              <Layers size={16} />
            </button>
            <button
              onClick={() => setMode('JSON')}
              className={`p-1.5 rounded transition-colors ${mode === 'JSON' ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-slate-200'}`}
              title="JSON Editor"
            >
              <Code size={16} />
            </button>
            <button
              onClick={() => setMode('AI')}
              className={`p-1.5 rounded transition-colors ${mode === 'AI' ? 'bg-primary/20 text-primary' : 'text-slate-400 hover:text-slate-200'}`}
              title="AI Assistant"
            >
              <Sparkles size={16} />
            </button>
          </div>

          <Button
            variant="secondary"
            size="sm"
            icon={isExecuting ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
            onClick={handleExecute}
            disabled={isExecuting}
          >
            {isExecuting ? 'Running...' : 'Test'}
          </Button>
          <Button
            variant="primary"
            size="sm"
            icon={isSaving ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />}
            onClick={handleSave}
            disabled={isSaving}
          >
            {isSaving ? 'Saving...' : 'Save'}
          </Button>
          <Button variant="ghost" size="icon">
            <Settings size={18} />
          </Button>
        </div>
      </div>

      <div className="flex-1 flex overflow-hidden relative">
        {/* Node Drawer (Left Panel) */}
        {mode === 'VISUAL' && (
          <div className="w-14 lg:w-48 bg-surface border-r border-border flex flex-col py-4 gap-4 z-10 flex-shrink-0">
            <div className="px-4 mb-2 hidden lg:block">
              <p className="text-xs font-semibold text-slate-400 uppercase">Nodes</p>
            </div>
            <div className="flex flex-col gap-1 px-2 overflow-y-auto">
              {NODE_TYPES_LIST.map((node) => (
                <div
                  key={node.type}
                  className="flex items-center gap-3 p-2 rounded hover:bg-slate-800 cursor-grab active:cursor-grabbing text-slate-300 transition-colors"
                  draggable
                  onDragStart={(e) => onDragStart(e, node.type)}
                >
                  <div className="p-1.5 bg-slate-900 rounded border border-border text-slate-400">
                    {node.icon}
                  </div>
                  <span className="text-xs font-medium hidden lg:block">{node.label}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Main Workspace */}
        <div className="flex-1 flex flex-col relative">
          {mode === 'VISUAL' ? (
            <div ref={reactFlowWrapper} className="flex-1 h-full w-full">
              <ReactFlow
                nodes={nodes}
                edges={edges}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onConnect={onConnect}
                onNodeClick={onNodeClick}
                onPaneClick={onPaneClick}
                onInit={setReactFlowInstance}
                onDragOver={onDragOver}
                onDrop={onDrop}
                nodeTypes={nodeTypes}
                proOptions={{ hideAttribution: true }}
                snapToGrid={true}
                snapGrid={[15, 15]}
                defaultEdgeOptions={{ type: 'smoothstep', animated: false, style: { stroke: '#64748b', strokeWidth: 2 } }}
                minZoom={0.5}
                maxZoom={2}
                fitView
              >
                <Background color="#2a2f3a" gap={15} size={1} />
                <Controls className="!bg-surface !border-border !fill-slate-400" />
                <Panel position="bottom-center" className="bg-surface border border-border rounded-full px-4 py-2 flex gap-4 shadow-xl mb-8">
                  <div className="flex items-center gap-2 text-xs text-slate-400">
                    <span className="w-2 h-2 rounded-full bg-primary" />
                    {nodes.length} nodes · {edges.length} connections
                  </div>
                </Panel>
              </ReactFlow>
            </div>
          ) : mode === 'JSON' ? (
            <EditableJsonEditor
              nodes={nodes}
              edges={edges}
              onUpdate={handleJsonUpdate}
            />
          ) : (
            <AIChatPanel
              onWorkflowGenerated={handleAIWorkflow}
              onClose={() => setMode('VISUAL')}
            />
          )}

          {/* Bottom Execution Panel */}
          <div className={`border-t border-border bg-[#0f1117] transition-all duration-300 flex flex-col ${executionPanelOpen ? 'h-64' : 'h-8'}`}>
            <div
              className="h-8 bg-surface flex items-center justify-between px-4 cursor-pointer hover:bg-slate-800"
              onClick={() => setExecutionPanelOpen(!executionPanelOpen)}
            >
              <div className="flex items-center gap-2">
                <History size={14} className="text-slate-400" />
                <span className="text-xs font-medium text-slate-300">Execution History & Logs</span>
              </div>
              <ChevronUp size={14} className={`text-slate-400 transition-transform ${executionPanelOpen ? 'rotate-180' : ''}`} />
            </div>

            {executionPanelOpen && (
              <div className="flex-1 flex overflow-hidden">
                <div className="w-1/3 border-r border-border overflow-y-auto">
                  <div className="p-3 text-center text-slate-500 text-xs">
                    No executions yet. Click "Test" to run the workflow.
                  </div>
                </div>
                <div className="flex-1 p-4 bg-[#0d1117] overflow-y-auto font-mono text-xs">
                  <div className="text-slate-500">
                    Execution logs will appear here...
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right Configuration Panel */}
        {selectedNode && mode === 'VISUAL' && (
          <NodeConfigPanel
            node={selectedNode}
            onClose={() => setSelectedNode(null)}
            onUpdate={(id, data) => {
              setNodes((nds) => nds.map((n) => n.id === id ? { ...n, data: { ...n.data, ...data } } : n));
              setIsDirty(true);
            }}
          />
        )}
      </div>
    </div>
  );
};

const WorkflowEditor: React.FC<WorkflowEditorProps> = (props) => {
  return (
    <ReactFlowProvider>
      <WorkflowEditorInner {...props} />
    </ReactFlowProvider>
  );
};

export default WorkflowEditor;
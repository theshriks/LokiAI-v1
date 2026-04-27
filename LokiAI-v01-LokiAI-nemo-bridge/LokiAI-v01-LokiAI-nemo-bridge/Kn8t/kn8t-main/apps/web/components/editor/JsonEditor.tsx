import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Copy, Check, AlertCircle, Save, Undo2 } from 'lucide-react';

interface EditableJsonEditorProps {
  nodes: any[];
  edges: any[];
  onUpdate: (nodes: any[], edges: any[]) => void;
}

interface ValidationError {
  line: number;
  message: string;
}

const EditableJsonEditor: React.FC<EditableJsonEditorProps> = ({ nodes, edges, onUpdate }) => {
  const [content, setContent] = useState('');
  const [originalContent, setOriginalContent] = useState('');
  const [copied, setCopied] = useState(false);
  const [errors, setErrors] = useState<ValidationError[]>([]);
  const [hasChanges, setHasChanges] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const lineNumbersRef = useRef<HTMLDivElement>(null);

  // Initialize content from props
  useEffect(() => {
    const json = JSON.stringify({ nodes, edges }, null, 2);
    setContent(json);
    setOriginalContent(json);
    setHasChanges(false);
    setErrors([]);
  }, [nodes, edges]);

  // Sync scroll between textarea and line numbers
  useEffect(() => {
    const textarea = textareaRef.current;
    const lineNumbers = lineNumbersRef.current;
    if (!textarea || !lineNumbers) return;

    const handleScroll = () => {
      lineNumbers.scrollTop = textarea.scrollTop;
    };

    textarea.addEventListener('scroll', handleScroll);
    return () => textarea.removeEventListener('scroll', handleScroll);
  }, []);

  const handleCopy = () => {
    navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const validateJson = useCallback((json: string): { valid: boolean; data?: { nodes: any[]; edges: any[] }; errors: ValidationError[] } => {
    const errors: ValidationError[] = [];

    try {
      const parsed = JSON.parse(json);

      // Validate structure
      if (!parsed.nodes || !Array.isArray(parsed.nodes)) {
        errors.push({ line: 1, message: 'Missing or invalid "nodes" array' });
      }
      if (!parsed.edges || !Array.isArray(parsed.edges)) {
        errors.push({ line: 1, message: 'Missing or invalid "edges" array' });
      }

      if (errors.length === 0) {
        // Validate nodes
        for (let i = 0; i < parsed.nodes.length; i++) {
          const node = parsed.nodes[i];
          if (!node.id) {
            errors.push({ line: 0, message: `Node ${i + 1} is missing "id"` });
          }
          if (!node.type) {
            errors.push({ line: 0, message: `Node ${i + 1} is missing "type"` });
          }
          if (!node.position || typeof node.position.x !== 'number' || typeof node.position.y !== 'number') {
            errors.push({ line: 0, message: `Node ${i + 1} has invalid "position"` });
          }
        }

        // Validate edges
        const nodeIds = new Set(parsed.nodes.map((n: any) => n.id));
        for (let i = 0; i < parsed.edges.length; i++) {
          const edge = parsed.edges[i];
          if (!edge.id) {
            errors.push({ line: 0, message: `Edge ${i + 1} is missing "id"` });
          }
          if (!edge.source || !nodeIds.has(edge.source)) {
            errors.push({ line: 0, message: `Edge ${i + 1} references invalid source: ${edge.source}` });
          }
          if (!edge.target || !nodeIds.has(edge.target)) {
            errors.push({ line: 0, message: `Edge ${i + 1} references invalid target: ${edge.target}` });
          }
        }
      }

      if (errors.length === 0) {
        return { valid: true, data: parsed, errors: [] };
      }
      return { valid: false, errors };

    } catch (e: any) {
      // Try to find the line number from the error
      const match = e.message.match(/position (\d+)/);
      let line = 1;
      if (match) {
        const position = parseInt(match[1], 10);
        line = json.substring(0, position).split('\n').length;
      }
      errors.push({ line, message: `JSON syntax error: ${e.message}` });
      return { valid: false, errors };
    }
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const newContent = e.target.value;
    setContent(newContent);
    setHasChanges(newContent !== originalContent);

    // Validate on change (debounced would be better for large files)
    const validation = validateJson(newContent);
    setErrors(validation.errors);
  };

  const handleApply = () => {
    const validation = validateJson(content);
    if (validation.valid && validation.data) {
      onUpdate(validation.data.nodes, validation.data.edges);
      setOriginalContent(content);
      setHasChanges(false);
    }
  };

  const handleRevert = () => {
    setContent(originalContent);
    setHasChanges(false);
    setErrors([]);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    // Handle Tab for indentation
    if (e.key === 'Tab') {
      e.preventDefault();
      const textarea = e.currentTarget;
      const start = textarea.selectionStart;
      const end = textarea.selectionEnd;

      const newContent = content.substring(0, start) + '  ' + content.substring(end);
      setContent(newContent);

      // Move cursor
      setTimeout(() => {
        textarea.selectionStart = textarea.selectionEnd = start + 2;
      }, 0);
    }

    // Ctrl+S to apply
    if ((e.ctrlKey || e.metaKey) && e.key === 's') {
      e.preventDefault();
      if (hasChanges && errors.length === 0) {
        handleApply();
      }
    }
  };

  const lineCount = content.split('\n').length;

  return (
    <div className="flex flex-col h-full bg-[#0d1117] text-slate-300 font-mono text-sm relative">
      {/* Toolbar */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-border bg-surface">
        <div className="flex items-center gap-2">
          {errors.length > 0 ? (
            <div className="flex items-center gap-2 text-red-400">
              <AlertCircle size={14} />
              <span className="text-xs">{errors.length} error{errors.length > 1 ? 's' : ''}</span>
            </div>
          ) : hasChanges ? (
            <span className="text-xs text-yellow-400">Unsaved changes</span>
          ) : (
            <span className="text-xs text-green-400">Valid JSON</span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {hasChanges && (
            <>
              <button
                onClick={handleRevert}
                className="flex items-center gap-1.5 px-2 py-1 rounded text-xs text-slate-400 hover:text-slate-200 border border-border hover:bg-slate-800 transition-colors"
              >
                <Undo2 size={12} />
                Revert
              </button>
              <button
                onClick={handleApply}
                disabled={errors.length > 0}
                className="flex items-center gap-1.5 px-2 py-1 rounded text-xs bg-primary text-white hover:bg-primary/80 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                <Save size={12} />
                Apply Changes
              </button>
            </>
          )}
          <button
            onClick={handleCopy}
            className="flex items-center gap-1.5 px-2 py-1 rounded text-xs text-slate-400 hover:text-slate-200 border border-border hover:bg-slate-800 transition-colors"
          >
            {copied ? <Check size={12} className="text-green-400" /> : <Copy size={12} />}
            {copied ? 'Copied' : 'Copy'}
          </button>
        </div>
      </div>

      {/* Error Panel */}
      {errors.length > 0 && (
        <div className="px-4 py-2 bg-red-900/20 border-b border-red-900/50">
          {errors.slice(0, 3).map((error, i) => (
            <div key={i} className="text-xs text-red-400 flex items-center gap-2">
              <AlertCircle size={10} />
              {error.line > 0 && <span className="text-red-500">Line {error.line}:</span>}
              {error.message}
            </div>
          ))}
          {errors.length > 3 && (
            <div className="text-xs text-red-500 mt-1">
              ...and {errors.length - 3} more errors
            </div>
          )}
        </div>
      )}

      {/* Editor */}
      <div className="flex-1 flex overflow-hidden">
        {/* Line Numbers */}
        <div
          ref={lineNumbersRef}
          className="flex-shrink-0 w-12 bg-[#0a0d12] text-slate-600 text-right pr-3 py-4 overflow-hidden select-none border-r border-border"
          style={{ fontFamily: 'inherit', fontSize: 'inherit', lineHeight: '1.5' }}
        >
          {Array.from({ length: lineCount }, (_, i) => (
            <div key={i} className={errors.some(e => e.line === i + 1) ? 'text-red-500' : ''}>
              {i + 1}
            </div>
          ))}
        </div>

        {/* Textarea */}
        <textarea
          ref={textareaRef}
          value={content}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          className="flex-1 bg-transparent text-slate-300 p-4 resize-none focus:outline-none overflow-auto"
          style={{
            fontFamily: 'JetBrains Mono, Fira Code, monospace',
            fontSize: '13px',
            lineHeight: '1.5',
            tabSize: 2,
          }}
          spellCheck={false}
        />
      </div>

      {/* Status Bar */}
      <div className="h-6 bg-surface border-t border-border flex items-center px-4 justify-between text-[10px] text-slate-500">
        <span>
          {hasChanges ? (
            <span className="text-yellow-400">● Modified</span>
          ) : (
            <span className="text-green-400">✓ Synced</span>
          )}
        </span>
        <span>
          Ln {lineCount} | JSON | Ctrl+S to apply
        </span>
      </div>
    </div>
  );
};

export default EditableJsonEditor;
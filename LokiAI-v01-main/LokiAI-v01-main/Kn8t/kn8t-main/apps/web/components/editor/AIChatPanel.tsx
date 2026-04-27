import React, { useState, useRef, useEffect } from 'react';
import { Send, Sparkles, Loader2, Check, AlertCircle, Bot, User } from 'lucide-react';
import Button from '../ui/Button';

interface AIChatMessage {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    timestamp: Date;
    workflow?: any;
    isLoading?: boolean;
    error?: string;
}

interface AIChatPanelProps {
    onWorkflowGenerated: (workflow: { nodes: any[]; edges: any[] }) => void;
    onClose?: () => void;
}

const AIChatPanel: React.FC<AIChatPanelProps> = ({ onWorkflowGenerated, onClose }) => {
    const [messages, setMessages] = useState<AIChatMessage[]>([
        {
            id: 'welcome',
            role: 'assistant',
            content: "Hi! I'm your AI workflow assistant. Describe what you want to automate, and I'll create a workflow for you.\n\nFor example:\n• \"Send a Slack message when I receive a webhook\"\n• \"Fetch data from an API daily and email the results\"\n• \"Check if a condition is true and branch accordingly\"",
            timestamp: new Date(),
        },
    ]);
    const [input, setInput] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim() || isLoading) return;

        const userMessage: AIChatMessage = {
            id: `msg_${Date.now()}`,
            role: 'user',
            content: input.trim(),
            timestamp: new Date(),
        };

        setMessages(prev => [...prev, userMessage]);
        setInput('');
        setIsLoading(true);

        // Add loading message
        const loadingId = `loading_${Date.now()}`;
        setMessages(prev => [...prev, {
            id: loadingId,
            role: 'assistant',
            content: 'Generating workflow...',
            timestamp: new Date(),
            isLoading: true,
        }]);

        try {
            const response = await fetch('http://localhost:3000/ai/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ prompt: userMessage.content }),
            });

            const result = await response.json();

            // Remove loading message and add response
            setMessages(prev => prev.filter(m => m.id !== loadingId));

            if (result.success && result.workflow) {
                const assistantMessage: AIChatMessage = {
                    id: `msg_${Date.now()}`,
                    role: 'assistant',
                    content: `✅ **${result.suggestedName}**\n\n${result.reasoning}\n\n${result.workflow.explanation}`,
                    timestamp: new Date(),
                    workflow: result.workflow,
                };
                setMessages(prev => [...prev, assistantMessage]);
            } else {
                const errorMessage: AIChatMessage = {
                    id: `msg_${Date.now()}`,
                    role: 'assistant',
                    content: `Sorry, I couldn't generate a workflow: ${result.error || 'Unknown error'}`,
                    timestamp: new Date(),
                    error: result.error,
                };
                setMessages(prev => [...prev, errorMessage]);
            }
        } catch (error: any) {
            setMessages(prev => prev.filter(m => m.id !== loadingId));
            setMessages(prev => [...prev, {
                id: `msg_${Date.now()}`,
                role: 'assistant',
                content: `Failed to connect to AI service: ${error.message}`,
                timestamp: new Date(),
                error: error.message,
            }]);
        } finally {
            setIsLoading(false);
        }
    };

    const handleApplyWorkflow = (workflow: any) => {
        if (workflow && workflow.nodes && workflow.edges) {
            onWorkflowGenerated(workflow);
        }
    };

    return (
        <div className="flex flex-col h-full bg-surface border-l border-border">
            {/* Header */}
            <div className="h-12 border-b border-border flex items-center justify-between px-4 bg-[#0f1117]">
                <div className="flex items-center gap-2">
                    <div className="p-1.5 rounded-lg bg-gradient-to-br from-primary/20 to-accent/20">
                        <Sparkles size={16} className="text-primary" />
                    </div>
                    <span className="text-sm font-semibold text-slate-200">AI Assistant</span>
                </div>
                {onClose && (
                    <button
                        onClick={onClose}
                        className="text-slate-400 hover:text-slate-200 transition-colors"
                    >
                        ×
                    </button>
                )}
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.map(message => (
                    <div
                        key={message.id}
                        className={`flex gap-3 ${message.role === 'user' ? 'flex-row-reverse' : ''}`}
                    >
                        {/* Avatar */}
                        <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${message.role === 'user'
                                ? 'bg-primary/20'
                                : 'bg-gradient-to-br from-primary/20 to-accent/20'
                            }`}>
                            {message.role === 'user' ? (
                                <User size={14} className="text-primary" />
                            ) : (
                                <Bot size={14} className="text-accent" />
                            )}
                        </div>

                        {/* Message Content */}
                        <div className={`flex flex-col max-w-[85%] ${message.role === 'user' ? 'items-end' : 'items-start'}`}>
                            <div className={`rounded-xl px-4 py-3 ${message.role === 'user'
                                    ? 'bg-primary text-white'
                                    : 'bg-slate-800 text-slate-200'
                                }`}>
                                {message.isLoading ? (
                                    <div className="flex items-center gap-2">
                                        <Loader2 size={14} className="animate-spin" />
                                        <span className="text-sm">{message.content}</span>
                                    </div>
                                ) : message.error ? (
                                    <div className="flex items-start gap-2">
                                        <AlertCircle size={14} className="text-red-400 mt-0.5 flex-shrink-0" />
                                        <span className="text-sm">{message.content}</span>
                                    </div>
                                ) : (
                                    <div className="text-sm whitespace-pre-wrap">{message.content}</div>
                                )}
                            </div>

                            {/* Apply Workflow Button */}
                            {message.workflow && (
                                <button
                                    onClick={() => handleApplyWorkflow(message.workflow)}
                                    className="mt-2 flex items-center gap-2 px-3 py-1.5 rounded-lg bg-primary/10 hover:bg-primary/20 text-primary text-xs font-medium transition-colors border border-primary/20"
                                >
                                    <Check size={12} />
                                    Apply to Canvas
                                </button>
                            )}

                            <span className="text-[10px] text-slate-500 mt-1">
                                {message.timestamp.toLocaleTimeString()}
                            </span>
                        </div>
                    </div>
                ))}
                <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <form onSubmit={handleSubmit} className="p-4 border-t border-border">
                <div className="flex gap-2">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Describe your workflow..."
                        className="flex-1 px-4 py-2.5 rounded-xl bg-slate-800 border border-border text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/20"
                        disabled={isLoading}
                    />
                    <Button
                        type="submit"
                        variant="primary"
                        size="sm"
                        disabled={!input.trim() || isLoading}
                        icon={isLoading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
                    >
                        {isLoading ? '' : 'Send'}
                    </Button>
                </div>
                <p className="text-[10px] text-slate-500 mt-2 text-center">
                    AI acts as a workflow compiler. You can edit the generated workflow before execution.
                </p>
            </form>
        </div>
    );
};

export default AIChatPanel;

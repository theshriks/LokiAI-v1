import React, { useState } from 'react';
import { Box, Loader2 } from 'lucide-react';
import Button from '../ui/Button';
import { authApi } from '../../src/api';

interface LoginProps {
    onLoginSuccess: () => void;
}

const Login: React.FC<LoginProps> = ({ onLoginSuccess }) => {
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState('');

    const handleDemoLogin = async () => {
        setIsLoading(true);
        setError('');

        try {
            // Use default demo credentials
            await authApi.login('admin@enterprise.com', 'admin123');
            onLoginSuccess();
        } catch (err: any) {
            setError(err.response?.data?.message || 'Demo login failed. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="min-h-screen w-full flex items-center justify-center bg-[#0d0f14] p-4">
            <div className="w-full max-w-md space-y-8">
                <div className="text-center">
                    <div className="flex justify-center mb-6">
                        <div className="p-4 bg-primary/10 rounded-2xl border border-primary/20 shadow-2xl shadow-primary/10">
                            <Box className="w-12 h-12 text-primary" />
                        </div>
                    </div>
                    <h1 className="text-3xl font-bold text-slate-100 tracking-tight">FlowEngine Enterprise</h1>
                    <p className="mt-2 text-slate-500 text-sm">Demo Platform - Click to explore automation workflows</p>
                </div>

                <div className="bg-surface/50 border border-border p-8 rounded-2xl shadow-2xl backdrop-blur-xl">
                    <div className="space-y-6">
                        {error && (
                            <div className="p-4 bg-error/10 border border-error/20 rounded-xl">
                                <p className="text-xs text-error font-medium">{error}</p>
                            </div>
                        )}

                        <div className="text-center space-y-4">
                            <div className="p-6 bg-primary/5 border border-primary/20 rounded-xl">
                                <h3 className="text-lg font-semibold text-slate-200 mb-2">Demo Mode</h3>
                                <p className="text-sm text-slate-400 mb-4">
                                    Click below to instantly access the FlowEngine Enterprise platform with demo credentials.
                                </p>
                                <div className="text-xs text-slate-500 space-y-1">
                                    <p><span className="font-medium">Email:</span> admin@enterprise.com</p>
                                    <p><span className="font-medium">Role:</span> Administrator</p>
                                </div>
                            </div>
                        </div>

                        <Button
                            onClick={handleDemoLogin}
                            variant="primary"
                            className="w-full py-4 rounded-xl shadow-lg shadow-primary/20 text-base font-semibold"
                            disabled={isLoading}
                        >
                            {isLoading ? (
                                <div className="flex items-center justify-center gap-2">
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                    <span>Connecting...</span>
                                </div>
                            ) : (
                                <div className="flex items-center justify-center gap-2">
                                    <Box className="w-5 h-5" />
                                    <span>Enter Demo Platform</span>
                                </div>
                            )}
                        </Button>
                    </div>

                    <div className="mt-8 pt-6 border-t border-border flex flex-col gap-4">
                        <div className="flex items-center justify-between text-[10px] font-medium uppercase tracking-tighter text-slate-600">
                            <span className="flex-1 h-px bg-border" />
                            <span className="px-3">Demo Environment</span>
                            <span className="flex-1 h-px bg-border" />
                        </div>
                        <p className="text-[10px] text-center text-slate-600 leading-relaxed">
                            This is a demonstration environment. All data is temporary and 
                            will be reset. Perfect for exploring FlowEngine Enterprise features.
                        </p>
                    </div>
                </div>

                <div className="flex justify-center gap-6 text-[10px] font-bold uppercase tracking-widest text-slate-700">
                    <a href="#" className="hover:text-slate-400 transition-colors">Demo Guide</a>
                    <a href="#" className="hover:text-slate-400 transition-colors">Features</a>
                    <a href="#" className="hover:text-slate-400 transition-colors">GitHub</a>
                </div>
            </div>
        </div>
    );
};

export default Login;

import React, { useState } from 'react';
import Sidebar from './components/Sidebar';
import Dashboard from './components/dashboard/Dashboard';
import WorkflowList from './components/workflow/WorkflowList';
import WorkflowEditor from './components/editor/WorkflowEditor';
import ExecutionHistory from './components/executions/ExecutionHistory';
import { ViewState } from './types';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

import Login from './components/auth/Login';

const queryClient = new QueryClient();

const App: React.FC = () => {
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(!!localStorage.getItem('token'));
  const [currentView, setCurrentView] = useState<ViewState>(ViewState.DASHBOARD);
  const [selectedWorkflowId, setSelectedWorkflowId] = useState<string | null>(null);

  if (!isAuthenticated) {
    return (
      <QueryClientProvider client={queryClient}>
        <Login onLoginSuccess={() => setIsAuthenticated(true)} />
      </QueryClientProvider>
    );
  }

  // Simple router simulation
  const renderView = () => {
    switch (currentView) {
      case ViewState.DASHBOARD:
        return <Dashboard />;
      case ViewState.WORKFLOWS:
        return <WorkflowList
          onSelectWorkflow={(id) => {
            setSelectedWorkflowId(id);
            setCurrentView(ViewState.EDITOR);
          }}
          onCreateWorkflow={() => {
            setSelectedWorkflowId(null);
            setCurrentView(ViewState.EDITOR);
          }}
        />;
      case ViewState.EDITOR:
        return <WorkflowEditor
          workflowId={selectedWorkflowId}
          onWorkflowIdChange={(id) => setSelectedWorkflowId(id)}
        />;
      case ViewState.EXECUTIONS:
        return <ExecutionHistory />;
      case ViewState.SETTINGS:
        return <div className="flex-1 flex items-center justify-center text-slate-500">Settings View Placeholder</div>;
      default:
        return <Dashboard />;
    }
  };

  return (
    <QueryClientProvider client={queryClient}>
      <div className="flex h-screen w-screen bg-background text-slate-200 font-sans overflow-hidden selection:bg-primary/30">
        <Sidebar currentView={currentView} onChangeView={setCurrentView} onLogout={() => setIsAuthenticated(false)} />
        <div className="flex-1 flex flex-col h-full overflow-hidden">
          {renderView()}
        </div>
      </div>
    </QueryClientProvider>
  );
};

export default App;
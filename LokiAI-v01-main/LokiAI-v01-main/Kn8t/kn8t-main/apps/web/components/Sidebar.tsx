import React from 'react';
import { LayoutDashboard, Workflow, Activity, Settings, Box, LogOut } from 'lucide-react';
import { authApi } from '../src/api';
import { ViewState } from '../types';

interface SidebarProps {
  currentView: ViewState;
  onChangeView: (view: ViewState) => void;
  onLogout: () => void;
}

const Sidebar: React.FC<SidebarProps> = ({ currentView, onChangeView, onLogout }) => {
  const handleLogout = () => {
    authApi.logout();
    onLogout();
  };

  const navItems = [
    { id: ViewState.DASHBOARD, label: 'Dashboard', icon: <LayoutDashboard size={20} /> },
    { id: ViewState.WORKFLOWS, label: 'Workflows', icon: <Workflow size={20} /> },
    { id: ViewState.EXECUTIONS, label: 'Executions', icon: <Activity size={20} /> },
    { id: ViewState.SETTINGS, label: 'Settings', icon: <Settings size={20} /> },
  ];

  return (
    <div className="w-16 lg:w-64 h-screen bg-[#0f1117] border-r border-border flex flex-col flex-shrink-0 transition-all duration-300">
      <div className="h-16 flex items-center justify-center lg:justify-start lg:px-6 border-b border-border">
        <Box className="text-primary w-8 h-8" />
        <span className="hidden lg:block ml-3 font-bold text-lg text-slate-100 tracking-tight">FlowEngine</span>
      </div>

      <nav className="flex-1 py-6 flex flex-col gap-2 px-3">
        {navItems.map((item) => (
          <button
            key={item.id}
            onClick={() => onChangeView(item.id)}
            className={`flex items-center w-full p-3 rounded-lg transition-all group ${currentView === item.id
              ? 'bg-primary/10 text-primary border border-primary/20'
              : 'text-slate-400 hover:text-slate-100 hover:bg-surface'
              }`}
          >
            <span className="">{item.icon}</span>
            <span className="hidden lg:block ml-3 font-medium text-sm">{item.label}</span>
            {currentView === item.id && (
              <div className="ml-auto w-1 h-1 rounded-full bg-primary hidden lg:block" />
            )}
          </button>
        ))}
      </nav>

      <div className="p-4 border-t border-border">
        <div className="group flex items-center justify-between p-2 rounded-xl bg-surface/30 border border-border hover:border-slate-700 transition-all cursor-pointer">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-primary to-accent flex items-center justify-center text-xs font-bold text-white shadow-lg">
              JD
            </div>
            <div className="hidden lg:block overflow-hidden">
              <p className="text-xs font-bold text-slate-200 truncate">John Doe</p>
              <p className="text-[10px] text-slate-500 truncate">john@enterprise.com</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="p-1.5 rounded-lg text-slate-600 hover:text-red-400 hover:bg-red-400/10 transition-colors"
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </div>
  );
};

export default Sidebar;
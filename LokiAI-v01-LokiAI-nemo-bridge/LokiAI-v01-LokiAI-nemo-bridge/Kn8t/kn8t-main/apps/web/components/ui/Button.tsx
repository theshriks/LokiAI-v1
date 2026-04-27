import React from 'react';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  size?: 'sm' | 'md' | 'lg' | 'icon';
  icon?: React.ReactNode;
}

const Button: React.FC<ButtonProps> = ({ 
  children, 
  variant = 'primary', 
  size = 'md', 
  icon, 
  className = '', 
  ...props 
}) => {
  const baseStyle = "inline-flex items-center justify-center rounded-md font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-[#0f1117] disabled:opacity-50 disabled:pointer-events-none";
  
  let variantStyle = "";
  switch (variant) {
    case 'primary':
      variantStyle = "bg-primary text-white hover:bg-blue-600 focus:ring-blue-500 border border-transparent";
      break;
    case 'secondary':
      variantStyle = "bg-surface text-slate-200 hover:bg-slate-700 border border-border";
      break;
    case 'ghost':
      variantStyle = "bg-transparent text-slate-400 hover:text-slate-100 hover:bg-slate-800";
      break;
    case 'danger':
      variantStyle = "bg-red-900/50 text-red-200 hover:bg-red-900 border border-red-800";
      break;
  }

  let sizeStyle = "";
  switch (size) {
    case 'sm': sizeStyle = "h-8 px-3 text-xs"; break;
    case 'md': sizeStyle = "h-10 px-4 text-sm"; break;
    case 'lg': sizeStyle = "h-12 px-6 text-base"; break;
    case 'icon': sizeStyle = "h-9 w-9 p-0"; break;
  }

  return (
    <button className={`${baseStyle} ${variantStyle} ${sizeStyle} ${className}`} {...props}>
      {icon && <span className={children ? "mr-2" : ""}>{icon}</span>}
      {children}
    </button>
  );
};

export default Button;
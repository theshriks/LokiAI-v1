import React from 'react';

interface BadgeProps {
  children: React.ReactNode;
  variant?: 'default' | 'success' | 'warning' | 'error' | 'outline';
  className?: string;
}

const Badge: React.FC<BadgeProps> = ({ children, variant = 'default', className = '' }) => {
  const baseStyle = "px-2 py-0.5 rounded text-xs font-medium border";
  let variantStyle = "";

  switch (variant) {
    case 'success':
      variantStyle = "bg-green-900/30 text-green-400 border-green-800";
      break;
    case 'warning':
      variantStyle = "bg-yellow-900/30 text-yellow-400 border-yellow-800";
      break;
    case 'error':
      variantStyle = "bg-red-900/30 text-red-400 border-red-800";
      break;
    case 'outline':
      variantStyle = "bg-transparent text-slate-400 border-slate-700";
      break;
    default:
      variantStyle = "bg-blue-900/30 text-blue-400 border-blue-800";
  }

  return (
    <span className={`${baseStyle} ${variantStyle} ${className}`}>
      {children}
    </span>
  );
};

export default Badge;
import React from 'react';

type BadgeProps = {
  children: React.ReactNode;
  variant?: 'HIGH' | 'MEDIUM' | 'LOW' | 'DEFAULT';
};

export function Badge({ children, variant = 'DEFAULT' }: BadgeProps) {
  const baseClasses = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium';
  
  let colorClasses = 'bg-gray-100 text-gray-800';
  if (variant === 'HIGH') colorClasses = 'bg-red-100 text-red-800';
  else if (variant === 'MEDIUM') colorClasses = 'bg-yellow-100 text-yellow-800';
  else if (variant === 'LOW') colorClasses = 'bg-green-100 text-green-800';

  return (
    <span className={`${baseClasses} ${colorClasses}`}>
      {children}
    </span>
  );
}

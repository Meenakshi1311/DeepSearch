import React from 'react';
import { Badge } from './ui/badge';
import { CheckCircle, Clock, AlertCircle, Loader2 } from 'lucide-react';

interface StatusIndicatorProps {
  status: 'pending' | 'processing' | 'completed' | 'failed';
  showIcon?: boolean;
  className?: string;
}

const StatusIndicator: React.FC<StatusIndicatorProps> = ({ 
  status, 
  showIcon = true, 
  className = '' 
}) => {
  const getStatusConfig = () => {
    switch (status) {
      case 'pending':
        return {
          color: 'bg-yellow-100 text-yellow-800',
          icon: Clock,
          text: 'Pending'
        };
      case 'processing':
        return {
          color: 'bg-blue-100 text-blue-800',
          icon: Loader2,
          text: 'Processing'
        };
      case 'completed':
        return {
          color: 'bg-green-100 text-green-800',
          icon: CheckCircle,
          text: 'Completed'
        };
      case 'failed':
        return {
          color: 'bg-red-100 text-red-800',
          icon: AlertCircle,
          text: 'Failed'
        };
      default:
        return {
          color: 'bg-gray-100 text-gray-800',
          icon: Clock,
          text: 'Unknown'
        };
    }
  };

  const config = getStatusConfig();
  const Icon = config.icon;

  return (
    <Badge className={`${config.color} ${className}`}>
      {showIcon && (
        <Icon 
          className={`h-3 w-3 mr-1 ${status === 'processing' ? 'animate-spin' : ''}`} 
        />
      )}
      {config.text}
    </Badge>
  );
};

export default StatusIndicator;

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Progress } from './ui/progress';
import { CheckCircle, Clock, FileText, BarChart3, AlertCircle } from 'lucide-react';
import StatusIndicator from './StatusIndicator';

interface ProgressStep {
  id: string;
  title: string;
  description: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  icon: React.ComponentType<any>;
}

interface ProgressTrackerProps {
  currentStep: number;
  steps: ProgressStep[];
  overallStatus: 'pending' | 'processing' | 'completed' | 'failed';
  progress?: number;
  error?: string;
}

const ProgressTracker: React.FC<ProgressTrackerProps> = ({
  currentStep,
  steps,
  overallStatus,
  progress = 0,
  error
}) => {
  const getStepIcon = (step: ProgressStep, index: number) => {
    const Icon = step.icon;
    
    if (step.status === 'completed') {
      return <CheckCircle className="h-5 w-5 text-green-600" />;
    } else if (step.status === 'failed') {
      return <AlertCircle className="h-5 w-5 text-red-600" />;
    } else if (index === currentStep && step.status === 'processing') {
      return <Icon className="h-5 w-5 text-blue-600 animate-pulse" />;
    } else if (index <= currentStep) {
      return <Icon className="h-5 w-5 text-blue-600" />;
    } else {
      return <Icon className="h-5 w-5 text-gray-400" />;
    }
  };

  const getStepStatus = (index: number) => {
    if (index < currentStep) return 'completed';
    if (index === currentStep) return steps[index]?.status || 'processing';
    return 'pending';
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5" />
            Analysis Progress
          </CardTitle>
          <StatusIndicator status={overallStatus} />
        </div>
        {progress > 0 && (
          <div className="space-y-2">
            <div className="flex justify-between text-sm text-gray-600">
              <span>Overall Progress</span>
              <span>{Math.round(progress)}%</span>
            </div>
            <Progress value={progress} className="h-2" />
          </div>
        )}
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {steps.map((step, index) => (
            <div
              key={step.id}
              className={`flex items-start space-x-3 p-3 rounded-lg transition-colors ${
                index === currentStep 
                  ? 'bg-blue-50 border border-blue-200' 
                  : index < currentStep 
                    ? 'bg-green-50 border border-green-200'
                    : 'bg-gray-50 border border-gray-200'
              }`}
            >
              <div className="flex-shrink-0 mt-0.5">
                {getStepIcon(step, index)}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-medium text-gray-900">
                    {step.title}
                  </h4>
                  <StatusIndicator 
                    status={getStepStatus(index)} 
                    showIcon={false}
                    className="text-xs"
                  />
                </div>
                <p className="text-sm text-gray-600 mt-1">
                  {step.description}
                </p>
                {index === currentStep && step.status === 'processing' && (
                  <div className="mt-2">
                    <div className="w-full bg-gray-200 rounded-full h-1.5">
                      <div className="bg-blue-600 h-1.5 rounded-full animate-pulse" style={{ width: '60%' }}></div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}
          
          {error && (
            <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
              <div className="flex items-center space-x-2">
                <AlertCircle className="h-5 w-5 text-red-600" />
                <span className="text-sm font-medium text-red-800">Error</span>
              </div>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
};

export default ProgressTracker;

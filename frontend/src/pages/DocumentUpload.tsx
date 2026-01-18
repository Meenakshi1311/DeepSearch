import React, { useState, useCallback, useEffect } from 'react';
import { useDropzone } from 'react-dropzone';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useToast } from '../hooks/use-toast';
import { documentService, aiProviderService, AIProvider } from '../services/api';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Textarea } from '../components/ui/textarea';
import { Upload, FileText, Loader2, CheckCircle, AlertCircle, Bot, Settings } from 'lucide-react';
import ProgressTracker from '../components/ProgressTracker';
import StatusIndicator from '../components/StatusIndicator';

// Function to format analysis result for better readability
const formatAnalysisResult = (text: string) => {
  if (!text) return null;
  
  // Clean up the text first
  let cleanedText = text
    .replace(/\n{3,}/g, '\n\n') // Replace multiple newlines with double newlines
    .replace(/\s{2,}/g, ' ') // Replace multiple spaces with single space
    .trim();
  
  // Try to extract meaningful analysis content
  const analysisSections = extractAnalysisSections(cleanedText);
  
  if (analysisSections.length > 0) {
    return analysisSections.map((section, index) => (
      <div key={index} className="mb-6">
        {section.title && (
          <h4 className="font-semibold text-gray-800 mb-3 text-lg border-b border-gray-200 pb-2">
            {section.title}
          </h4>
        )}
        <div className="text-gray-700 leading-relaxed">
          {section.content}
        </div>
      </div>
    ));
  }
  
  // Fallback: format as structured paragraphs
  return formatAsStructuredText(cleanedText);
};

// Extract meaningful analysis sections from the text
const extractAnalysisSections = (text: string) => {
  const sections: Array<{ title: string; content: React.ReactNode }> = [];
  
  // Look for key analysis indicators
  const keyPhrases = [
    'Risk Assessment',
    'Investment Recommendation',
    'Financial Analysis',
    'Key Findings',
    'Summary',
    'Conclusion',
    'Recommendations',
    'Risk Factors',
    'Opportunities',
    'Challenges'
  ];
  
  // Try to find structured analysis content
  for (const phrase of keyPhrases) {
    const regex = new RegExp(`${phrase}[\\s\\S]*?(?=${keyPhrases.join('|')}|$)`, 'i');
    const match = text.match(regex);
    if (match) {
      const content = match[0].replace(new RegExp(`^${phrase}\\s*:?\\s*`, 'i'), '').trim();
      if (content.length > 50) { // Only include substantial content
        sections.push({
          title: phrase,
          content: formatTextContent(content)
        });
      }
    }
  }
  
  // If no structured sections found, try to extract from the end of the text
  if (sections.length === 0) {
    const endSection = text.slice(-1000); // Last 1000 characters
    if (endSection.includes('Confidence Score') || endSection.includes('Risk Rating') || endSection.includes('Investment Recommendation')) {
      sections.push({
        title: 'Analysis Summary',
        content: formatTextContent(endSection)
      });
    }
  }
  
  return sections;
};

// Format text content with proper line breaks and structure
const formatTextContent = (content: string) => {
  // Split into paragraphs and format
  const paragraphs = content
    .split(/\n\s*\n/)
    .map(p => p.trim())
    .filter(p => p.length > 0);
  
  return paragraphs.map((paragraph, index) => {
    // Check if it's a bullet point or list item
    if (paragraph.match(/^[-•*]\s/) || paragraph.match(/^\d+\.\s/)) {
      return (
        <div key={index} className="mb-2 ml-4">
          <span className="text-gray-700">{paragraph}</span>
        </div>
      );
    }
    
    // Check if it's a key-value pair (like "Confidence Score: 75%")
    const keyValueMatch = paragraph.match(/^([^:]+):\s*(.+)$/);
    if (keyValueMatch) {
      const [, key, value] = keyValueMatch;
      return (
        <div key={index} className="mb-3 flex">
          <span className="font-medium text-gray-800 min-w-0 flex-shrink-0 mr-2">{key}:</span>
          <span className="text-gray-700">{value}</span>
        </div>
      );
    }
    
    // Regular paragraph
    return (
      <p key={index} className="mb-3 text-gray-700 leading-relaxed">
        {paragraph}
      </p>
    );
  });
};

// Fallback formatting for unstructured text
const formatAsStructuredText = (text: string) => {
  // Split into sentences and group into paragraphs
  const sentences = text.split(/[.!?]+/).filter(s => s.trim().length > 10);
  const paragraphs: string[] = [];
  
  for (let i = 0; i < sentences.length; i += 3) {
    const paragraph = sentences.slice(i, i + 3).join('. ').trim();
    if (paragraph) {
      paragraphs.push(paragraph + (paragraph.endsWith('.') ? '' : '.'));
    }
  }
  
  return paragraphs.map((paragraph, index) => (
    <p key={index} className="mb-4 text-gray-700 leading-relaxed">
      {paragraph}
    </p>
  ));
};

const DocumentUpload: React.FC = () => {
  const [query, setQuery] = useState('Analyze this financial document for investment insights');
  const [analysisType, setAnalysisType] = useState('comprehensive');
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [selectedProvider, setSelectedProvider] = useState<string>('');
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [currentStep, setCurrentStep] = useState(0);
  const [analysisStatus, setAnalysisStatus] = useState<'pending' | 'processing' | 'completed' | 'failed'>('pending');
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string>('');
  const { toast } = useToast();

  // Fetch available AI providers
  const { data: providersData, isLoading: providersLoading } = useQuery({
    queryKey: ['ai-providers'],
    queryFn: aiProviderService.getProviders,
  });

  // Fetch models for selected provider
  const { data: modelsData, isLoading: modelsLoading } = useQuery({
    queryKey: ['provider-models', selectedProvider],
    queryFn: () => aiProviderService.getProviderModels(selectedProvider),
    enabled: !!selectedProvider,
  });

  // Set default provider when providers are loaded
  useEffect(() => {
    if (providersData && !selectedProvider) {
      // Prefer Gemini if configured, otherwise use the default or first configured provider
      const geminiProvider = providersData.providers.find(p => p.name === 'gemini' && p.configured);
      const defaultProvider = providersData.default_provider;
      const configuredProvider = providersData.providers.find(p => p.configured);
      
      setSelectedProvider(geminiProvider?.name || configuredProvider?.name || defaultProvider || '');
    }
  }, [providersData, selectedProvider]);

  // Set default model when models are loaded
  useEffect(() => {
    if (modelsData && !selectedModel) {
      // Prefer Gemini 2.0 Flash if available, otherwise use the first model
      const geminiFlashModel = modelsData.models.find((model: string) => 
        model.includes('gemini-2.0-flash') || model.includes('gemini/gemini-2.0-flash')
      );
      setSelectedModel(geminiFlashModel || modelsData.models[0] || '');
    }
  }, [modelsData, selectedModel]);

  // Update query based on analysis type
  useEffect(() => {
    const queries = {
      comprehensive: 'Analyze this financial document for comprehensive investment insights, including financial performance, risk assessment, and market opportunities.',
      investment: 'Analyze this financial document for specific investment opportunities, portfolio recommendations, and investment strategy insights.',
      risk: 'Analyze this financial document for risk assessment, identifying potential risks, risk mitigation strategies, and risk-adjusted returns.',
      verification: 'Verify and validate this financial document for data accuracy, completeness, and compliance with financial reporting standards.'
    };
    
    setQuery(queries[analysisType as keyof typeof queries] || queries.comprehensive);
  }, [analysisType]);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (file) {
      // Define supported file types
      const supportedTypes = [
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', // .xlsx
        'application/vnd.ms-excel', // .xls
        'text/csv', // .csv
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document', // .docx
        'application/msword', // .doc
        'text/plain', // .txt
        'application/rtf' // .rtf
      ];
      
      const supportedExtensions = ['.pdf', '.xlsx', '.xls', '.csv', '.docx', '.doc', '.txt', '.rtf'];
      const fileExtension = file.name.toLowerCase().substring(file.name.lastIndexOf('.'));
      
      if (!supportedTypes.includes(file.type) && !supportedExtensions.includes(fileExtension)) {
        toast({
          title: "Invalid file type",
          description: "Please upload a supported file format: PDF, Excel (.xlsx, .xls), CSV, Word (.docx, .doc), TXT, or RTF.",
          variant: "destructive",
        });
        return;
      }
      
      if (file.size > 100 * 1024 * 1024) { // 100MB
        toast({
          title: "File too large",
          description: "Please upload a file smaller than 100MB.",
          variant: "destructive",
        });
        return;
      }
      
      setUploadedFile(file);
    }
  }, [toast]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.ms-excel': ['.xls'],
      'text/csv': ['.csv'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/msword': ['.doc'],
      'text/plain': ['.txt'],
      'application/rtf': ['.rtf']
    },
    multiple: false,
    maxSize: 100 * 1024 * 1024, // 100MB
  });

  // Define analysis steps
  const analysisSteps = [
    {
      id: 'upload',
      title: 'Upload Document',
      description: 'Uploading and validating the document file',
      status: 'pending' as const,
      icon: Upload
    },
    {
      id: 'processing',
      title: 'Processing Document',
      description: 'Extracting text and preparing for analysis',
      status: 'pending' as const,
      icon: FileText
    },
    {
      id: 'analysis',
      title: 'AI Analysis',
      description: 'Running AI-powered financial analysis',
      status: 'pending' as const,
      icon: Bot
    },
    {
      id: 'completion',
      title: 'Analysis Complete',
      description: 'Finalizing results and generating report',
      status: 'pending' as const,
      icon: CheckCircle
    }
  ];

  const analysisMutation = useMutation({
    mutationFn: async (formData: FormData) => {
      setAnalysisStatus('processing');
      setCurrentStep(0);
      setProgress(0);
      setError('');
      
      // Simulate progress updates
      const progressInterval = setInterval(() => {
        setProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return prev;
          }
          return prev + Math.random() * 10;
        });
      }, 1000);

      // Simulate step progression
      const stepInterval = setInterval(() => {
        setCurrentStep(prev => {
          if (prev >= analysisSteps.length - 1) {
            clearInterval(stepInterval);
            return prev;
          }
          return prev + 1;
        });
      }, 2000);

      try {
        const result = await documentService.uploadAndAnalyzeWithProvider(formData);
        clearInterval(progressInterval);
        clearInterval(stepInterval);
        setProgress(100);
        setCurrentStep(analysisSteps.length - 1);
        setAnalysisStatus('completed');
        return result;
      } catch (error) {
        clearInterval(progressInterval);
        clearInterval(stepInterval);
        setAnalysisStatus('failed');
        throw error;
      }
    },
    onSuccess: (data) => {
      toast({
        title: "Analysis completed",
        description: `Your document has been analyzed successfully using ${data.provider}.`,
      });
      // Reset form after a delay
      setTimeout(() => {
        setUploadedFile(null);
        setQuery('Analyze this financial document for investment insights');
        setAnalysisType('comprehensive');
        setCurrentStep(0);
        setProgress(0);
        setAnalysisStatus('pending');
        setError('');
      }, 3000);
    },
    onError: (error: any) => {
      setError(error.response?.data?.detail || "An error occurred during analysis.");
      toast({
        title: "Analysis failed",
        description: error.response?.data?.detail || "An error occurred during analysis.",
        variant: "destructive",
      });
    },
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!uploadedFile) {
      toast({
        title: "No file selected",
        description: "Please select a supported file to upload.",
        variant: "destructive",
      });
      return;
    }

    if (!selectedProvider) {
      toast({
        title: "No AI provider selected",
        description: "Please select an AI provider for analysis.",
        variant: "destructive",
      });
      return;
    }

    const formData = new FormData();
    formData.append('file', uploadedFile);
    formData.append('query', query);
    formData.append('analysis_type', analysisType);
    formData.append('provider', selectedProvider);
    if (selectedModel) {
      formData.append('model', selectedModel);
    }

    analysisMutation.mutate(formData);
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Upload Document</h1>
        <p className="text-gray-600 mt-2">
          Upload a financial document for AI-powered analysis and insights.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Document Analysis</CardTitle>
          <CardDescription>
            Upload a financial document (PDF, Excel, CSV, Word, TXT, RTF) and specify your analysis requirements
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* File Upload */}
            <div className="space-y-2">
              <Label>Document File</Label>
              <div
                {...getRootProps()}
                className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
                  isDragActive
                    ? 'border-primary bg-primary/5'
                    : 'border-gray-300 hover:border-gray-400'
                }`}
              >
                <input {...getInputProps()} />
                {uploadedFile ? (
                  <div className="space-y-2">
                    <CheckCircle className="mx-auto h-12 w-12 text-green-600" />
                    <p className="text-sm font-medium text-gray-900">
                      {uploadedFile.name}
                    </p>
                    <p className="text-xs text-gray-500">
                      {(uploadedFile.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    <Upload className="mx-auto h-12 w-12 text-gray-400" />
                    <div>
                      <p className="text-sm font-medium text-gray-900">
                        {isDragActive
                          ? 'Drop the file here'
                          : 'Drag & drop a file here, or click to select'}
                      </p>
                      <p className="text-xs text-gray-500">
                        Supported formats: PDF, Excel, CSV, Word, TXT, RTF (up to 100MB)
                      </p>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* AI Provider Selection */}
            <div className="space-y-4">
              <div className="flex items-center space-x-2">
                <Bot className="h-5 w-5 text-blue-600" />
                <Label className="text-base font-medium">AI Provider Configuration</Label>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Provider Selection */}
                <div className="space-y-2">
                  <Label htmlFor="ai-provider">AI Provider</Label>
                  <Select 
                    value={selectedProvider} 
                    onValueChange={(value) => {
                      setSelectedProvider(value);
                      setSelectedModel(''); // Reset model when provider changes
                    }}
                    disabled={providersLoading}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select AI provider" />
                    </SelectTrigger>
                    <SelectContent>
                      {providersData?.providers.map((provider: AIProvider) => (
                        <SelectItem 
                          key={provider.name} 
                          value={provider.name}
                          disabled={!provider.configured}
                        >
                          <div className="flex items-center space-x-2">
                            <span className="capitalize">{provider.name}</span>
                            {provider.configured ? (
                              <CheckCircle className="h-4 w-4 text-green-600" />
                            ) : (
                              <AlertCircle className="h-4 w-4 text-red-600" />
                            )}
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {providersLoading && (
                    <p className="text-sm text-gray-500">Loading providers...</p>
                  )}
                </div>

                {/* Model Selection */}
                <div className="space-y-2">
                  <Label htmlFor="ai-model">AI Model</Label>
                  <Select 
                    value={selectedModel} 
                    onValueChange={setSelectedModel}
                    disabled={!selectedProvider || modelsLoading}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select model" />
                    </SelectTrigger>
                    <SelectContent>
                      {modelsData?.models.map((model: string) => (
                        <SelectItem key={model} value={model}>
                          {model}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {modelsLoading && (
                    <p className="text-sm text-gray-500">Loading models...</p>
                  )}
                </div>
              </div>

              {/* Provider Status */}
              {selectedProvider && providersData && (
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center space-x-2">
                    <Settings className="h-4 w-4 text-gray-600" />
                    <span className="text-sm font-medium">Provider Status:</span>
                    <span className={`text-sm px-2 py-1 rounded-full ${
                      providersData.providers.find(p => p.name === selectedProvider)?.configured
                        ? 'bg-green-100 text-green-800'
                        : 'bg-red-100 text-red-800'
                    }`}>
                      {providersData.providers.find(p => p.name === selectedProvider)?.configured
                        ? 'Configured'
                        : 'Not Configured'}
                    </span>
                  </div>
                </div>
              )}
            </div>

            {/* Analysis Type */}
            <div className="space-y-2">
              <Label htmlFor="analysis-type">Analysis Type</Label>
              <Select value={analysisType} onValueChange={setAnalysisType}>
                <SelectTrigger>
                  <SelectValue placeholder="Select analysis type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="comprehensive">Comprehensive Analysis</SelectItem>
                  <SelectItem value="investment">Investment Analysis</SelectItem>
                  <SelectItem value="risk">Risk Assessment</SelectItem>
                  <SelectItem value="verification">Document Verification</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Query */}
            <div className="space-y-2">
              <Label htmlFor="query">Analysis Query</Label>
              <Textarea
                id="query"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Describe what you want to analyze in the document..."
                rows={4}
                className="resize-none"
              />
            </div>

            {/* Submit Button */}
            <Button
              type="submit"
              className="w-full"
              disabled={!uploadedFile || !selectedProvider || analysisMutation.isPending}
            >
              {analysisMutation.isPending ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Analyzing Document...
                </>
              ) : (
                <>
                  <FileText className="mr-2 h-4 w-4" />
                  Analyze Document with {selectedProvider ? selectedProvider.charAt(0).toUpperCase() + selectedProvider.slice(1) : 'AI'}
                </>
              )}
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Progress Tracker */}
      {analysisMutation.isPending && (
        <ProgressTracker
          currentStep={currentStep}
          steps={analysisSteps}
          overallStatus={analysisStatus}
          progress={progress}
          error={error}
        />
      )}

      {/* Analysis Results */}
      {analysisMutation.isSuccess && analysisMutation.data && (
        <Card>
          <CardHeader>
            <CardTitle>Analysis Results</CardTitle>
            <CardDescription>
              Analysis completed using {analysisMutation.data.provider} in {analysisMutation.data.processing_time?.toFixed(2)} seconds
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="bg-white border border-gray-200 rounded-lg shadow-sm">
                <div className="p-6">
                  <h3 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                    <Bot className="w-5 h-5 mr-2 text-blue-600" />
                    Analysis Summary
                  </h3>
                  <div className="prose prose-sm max-w-none">
                    {formatAnalysisResult(analysisMutation.data.result || analysisMutation.data.analysis)}
                  </div>
                </div>
              </div>
              
              <div className="bg-gray-50 rounded-lg p-4">
                <h4 className="font-medium text-gray-900 mb-4">Analysis Details</h4>
                <div className="space-y-3">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="flex flex-col space-y-1">
                      <span className="text-xs font-medium text-gray-500 uppercase tracking-wide">AI Provider</span>
                      <span className="text-sm text-gray-900 font-medium">{analysisMutation.data.provider}</span>
                    </div>
                    <div className="flex flex-col space-y-1">
                      <span className="text-xs font-medium text-gray-500 uppercase tracking-wide">AI Model</span>
                      <span className="text-sm text-gray-900 font-medium">{analysisMutation.data.model}</span>
                    </div>
                  </div>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="flex flex-col space-y-1">
                      <span className="text-xs font-medium text-gray-500 uppercase tracking-wide">Analysis Type</span>
                      <span className="text-sm text-gray-900 font-medium capitalize">{analysisMutation.data.analysis_type}</span>
                    </div>
                    <div className="flex flex-col space-y-1">
                      <span className="text-xs font-medium text-gray-500 uppercase tracking-wide">Analysis ID</span>
                      <span className="text-xs text-gray-700 font-mono bg-gray-100 px-2 py-1 rounded">{analysisMutation.data.analysis_id}</span>
                    </div>
                  </div>
                  
                  <div className="flex flex-col space-y-1">
                    <span className="text-xs font-medium text-gray-500 uppercase tracking-wide">Timestamp</span>
                    <span className="text-sm text-gray-900 font-medium">{new Date(analysisMutation.data.timestamp).toLocaleString('en-IN')}</span>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

export default DocumentUpload;

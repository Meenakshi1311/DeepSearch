import React, { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { X, Download, Copy, Clock, FileText, BarChart3, TrendingUp, AlertTriangle, CheckCircle, Bot } from 'lucide-react';
import { useToast } from '../hooks/use-toast';

interface AnalysisDetailViewProps {
  analysis: {
    _id: string;
    analysis_type: string;
    query: string;
    result: string;
    confidence_score?: number;
    risk_rating?: string;
    investment_recommendation?: string;
    created_at: string;
    processing_time?: number;
    agent_used?: string;
    tools_used?: string[];
    ai_provider?: string;
    ai_model?: string;
  };
  onClose: () => void;
}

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

const AnalysisDetailView: React.FC<AnalysisDetailViewProps> = ({ analysis, onClose }) => {
  const [copiedSection, setCopiedSection] = useState<string | null>(null);
  const { toast } = useToast();

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-IN', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const formatDuration = (seconds?: number) => {
    if (!seconds) return 'N/A';
    if (seconds < 60) return `${seconds.toFixed(1)}s`;
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    return `${minutes}m ${remainingSeconds.toFixed(1)}s`;
  };

  const getAnalysisTypeColor = (type: string) => {
    switch (type) {
      case 'comprehensive':
        return 'bg-blue-100 text-blue-800';
      case 'investment':
        return 'bg-green-100 text-green-800';
      case 'risk':
        return 'bg-red-100 text-red-800';
      case 'verification':
        return 'bg-purple-100 text-purple-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const getRiskColor = (rating?: string) => {
    if (!rating) return 'bg-gray-100 text-gray-800';
    switch (rating.toLowerCase()) {
      case 'low':
        return 'bg-green-100 text-green-800';
      case 'medium':
        return 'bg-yellow-100 text-yellow-800';
      case 'high':
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const copyToClipboard = async (text: string, section: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedSection(section);
      toast({
        title: "Copied to clipboard",
        description: `${section} copied to clipboard.`,
      });
      setTimeout(() => setCopiedSection(null), 2000);
    } catch (error) {
      toast({
        title: "Copy failed",
        description: "Failed to copy to clipboard. Please try again.",
        variant: "destructive",
      });
    }
  };

  const exportAnalysis = async (format: 'json' | 'txt') => {
    try {
      let content: string;
      let filename: string;
      let mimeType: string;

      if (format === 'json') {
        content = JSON.stringify(analysis, null, 2);
        filename = `analysis-${analysis._id}.json`;
        mimeType = 'application/json';
      } else {
        content = `Analysis Report
================

Analysis ID: ${analysis._id}
Type: ${analysis.analysis_type}
Date: ${formatDate(analysis.created_at)}
Processing Time: ${formatDuration(analysis.processing_time)}
AI Provider: ${analysis.ai_provider || 'N/A'}
AI Model: ${analysis.ai_model || 'N/A'}
Agent Used: ${analysis.agent_used || 'N/A'}

Query:
${analysis.query}

Result:
${analysis.result}

${analysis.confidence_score ? `Confidence Score: ${(analysis.confidence_score * 100).toFixed(1)}%` : ''}
${analysis.risk_rating ? `Risk Rating: ${analysis.risk_rating}` : ''}
${analysis.investment_recommendation ? `Investment Recommendation: ${analysis.investment_recommendation}` : ''}
`;
        filename = `analysis-${analysis._id}.txt`;
        mimeType = 'text/plain';
      }

      const blob = new Blob([content], { type: mimeType });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      toast({
        title: "Export successful",
        description: `Analysis exported as ${format.toUpperCase()}`,
      });
    } catch (error) {
      toast({
        title: "Export failed",
        description: "Failed to export analysis. Please try again.",
        variant: "destructive",
      });
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <Card className="w-full max-w-4xl h-full max-h-[90vh] flex flex-col">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-4">
          <div className="flex items-center space-x-3">
            <BarChart3 className="h-6 w-6 text-green-600" />
            <div>
              <CardTitle className="text-lg">
                {analysis.analysis_type.charAt(0).toUpperCase() + analysis.analysis_type.slice(1)} Analysis
              </CardTitle>
              <div className="flex items-center space-x-4 text-sm text-gray-600 mt-1">
                <div className="flex items-center space-x-1">
                  <Clock className="h-4 w-4" />
                  <span>{formatDate(analysis.created_at)}</span>
                </div>
                <Badge className={getAnalysisTypeColor(analysis.analysis_type)}>
                  {analysis.analysis_type}
                </Badge>
                {analysis.confidence_score && (
                  <div className="flex items-center space-x-1">
                    <TrendingUp className="h-4 w-4" />
                    <span>{(analysis.confidence_score * 100).toFixed(1)}% confidence</span>
                  </div>
                )}
              </div>
            </div>
          </div>
          
          <div className="flex items-center space-x-2">
            <Button variant="outline" size="sm" onClick={() => exportAnalysis('txt')}>
              <Download className="h-4 w-4 mr-2" />
              Export TXT
            </Button>
            <Button variant="outline" size="sm" onClick={() => exportAnalysis('json')}>
              <Download className="h-4 w-4 mr-2" />
              Export JSON
            </Button>
            <Button variant="outline" size="sm" onClick={onClose}>
              <X className="h-4 w-4" />
            </Button>
          </div>
        </CardHeader>
        
        <CardContent className="flex-1 overflow-auto space-y-6">
          {/* Analysis Metadata */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Analysis Details</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-medium text-gray-600">Processing Time</label>
                  <p className="text-sm">{formatDuration(analysis.processing_time)}</p>
                </div>
                <div>
                  <label className="text-sm font-medium text-gray-600">AI Provider</label>
                  <p className="text-sm">{analysis.ai_provider || 'N/A'}</p>
                </div>
                <div>
                  <label className="text-sm font-medium text-gray-600">AI Model</label>
                  <p className="text-sm">{analysis.ai_model || 'N/A'}</p>
                </div>
                <div>
                  <label className="text-sm font-medium text-gray-600">Agent Used</label>
                  <p className="text-sm">{analysis.agent_used || 'N/A'}</p>
                </div>
                {analysis.tools_used && analysis.tools_used.length > 0 && (
                  <div className="md:col-span-2">
                    <label className="text-sm font-medium text-gray-600">Tools Used</label>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {analysis.tools_used.map((tool, index) => (
                        <Badge key={index} variant="outline" className="text-xs">
                          {tool}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Query Section */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">Query</CardTitle>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => copyToClipboard(analysis.query, 'Query')}
                >
                  {copiedSection === 'Query' ? <CheckCircle className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="bg-gray-50 p-4 rounded-lg">
                <p className="text-sm whitespace-pre-wrap">{analysis.query}</p>
              </div>
            </CardContent>
          </Card>

          {/* Analysis Result */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base flex items-center">
                  <Bot className="w-4 h-4 mr-2 text-blue-600" />
                  Analysis Result
                </CardTitle>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => copyToClipboard(analysis.result, 'Result')}
                >
                  {copiedSection === 'Result' ? <CheckCircle className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="bg-white border border-gray-200 rounded-lg p-6">
                <div className="prose prose-sm max-w-none">
                  {formatAnalysisResult(analysis.result)}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Additional Metrics */}
          {(analysis.confidence_score || analysis.risk_rating || analysis.investment_recommendation) && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Additional Metrics</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {analysis.confidence_score && (
                  <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg">
                    <div className="flex items-center space-x-2">
                      <TrendingUp className="h-5 w-5 text-green-600" />
                      <span className="font-medium">Confidence Score</span>
                    </div>
                    <span className="text-lg font-bold text-green-600">
                      {(analysis.confidence_score * 100).toFixed(1)}%
                    </span>
                  </div>
                )}
                
                {analysis.risk_rating && (
                  <div className="flex items-center justify-between p-3 bg-yellow-50 rounded-lg">
                    <div className="flex items-center space-x-2">
                      <AlertTriangle className="h-5 w-5 text-yellow-600" />
                      <span className="font-medium">Risk Rating</span>
                    </div>
                    <Badge className={getRiskColor(analysis.risk_rating)}>
                      {analysis.risk_rating}
                    </Badge>
                  </div>
                )}
                
                {analysis.investment_recommendation && (
                  <div className="p-3 bg-blue-50 rounded-lg">
                    <div className="flex items-center space-x-2 mb-2">
                      <FileText className="h-5 w-5 text-blue-600" />
                      <span className="font-medium">Investment Recommendation</span>
                    </div>
                    <p className="text-sm text-gray-700">{analysis.investment_recommendation}</p>
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default AnalysisDetailView;

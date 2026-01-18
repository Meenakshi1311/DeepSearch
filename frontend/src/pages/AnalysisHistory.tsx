import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { analysisService } from '../services/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { BarChart3, Eye, Download, Calendar, Clock, FileText, Search, Filter, SortAsc, SortDesc, ExternalLink } from 'lucide-react';
import { useToast } from '../hooks/use-toast';
import AnalysisDetailView from '../components/AnalysisDetailView';

const AnalysisHistory: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState('all');
  const [dateFilter, setDateFilter] = useState('all');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [selectedAnalyses, setSelectedAnalyses] = useState<string[]>([]);
  const [expandedAnalysis, setExpandedAnalysis] = useState<string | null>(null);
  const [viewingAnalysis, setViewingAnalysis] = useState<any>(null);
  
  const { toast } = useToast();

  const { data: analysesData, isLoading, error } = useQuery({
    queryKey: ['analysis-history'],
    queryFn: () => analysisService.getHistory(100, 0),
  });

  // Memoize the analyses array to prevent unnecessary re-renders
  const analyses = React.useMemo(() => {
    return analysesData?.analyses || [];
  }, [analysesData?.analyses]);

  // Filter and sort analyses - moved before early returns to fix React hooks rule
  const filteredAndSortedAnalyses = React.useMemo(() => {
    let filtered = analyses;

    // Apply search filter
    if (searchTerm) {
      filtered = filtered.filter(analysis =>
        analysis.query.toLowerCase().includes(searchTerm.toLowerCase()) ||
        analysis.result.toLowerCase().includes(searchTerm.toLowerCase()) ||
        analysis.analysis_type.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Apply type filter
    if (typeFilter !== 'all') {
      filtered = filtered.filter(analysis => analysis.analysis_type === typeFilter);
    }

    // Apply date filter
    if (dateFilter !== 'all') {
      const now = new Date();
      const filterDate = new Date();
      
      switch (dateFilter) {
        case 'today':
          filterDate.setHours(0, 0, 0, 0);
          break;
        case 'week':
          filterDate.setDate(now.getDate() - 7);
          break;
        case 'month':
          filterDate.setMonth(now.getMonth() - 1);
          break;
        case 'year':
          filterDate.setFullYear(now.getFullYear() - 1);
          break;
      }
      
      filtered = filtered.filter(analysis => new Date(analysis.created_at) >= filterDate);
    }

    // Apply sorting
    filtered.sort((a, b) => {
      let aValue, bValue;
      
      switch (sortBy) {
        case 'analysis_type':
          aValue = a.analysis_type;
          bValue = b.analysis_type;
          break;
        case 'processing_time':
          aValue = a.processing_time || 0;
          bValue = b.processing_time || 0;
          break;
        case 'confidence_score':
          aValue = a.confidence_score || 0;
          bValue = b.confidence_score || 0;
          break;
        default:
          aValue = new Date(a.created_at).getTime();
          bValue = new Date(b.created_at).getTime();
      }

      if (sortOrder === 'asc') {
        return aValue > bValue ? 1 : -1;
      } else {
        return aValue < bValue ? 1 : -1;
      }
    });

    return filtered;
  }, [analyses, searchTerm, typeFilter, dateFilter, sortBy, sortOrder]);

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

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-IN', {
      year: 'numeric',
      month: 'short',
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

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-red-600">Error loading analysis history: {error.message}</p>
      </div>
    );
  }

  const displayAnalyses = filteredAndSortedAnalyses;

  // Export functions
  const exportAnalysis = async (analysis: any, format: 'json' | 'pdf' | 'csv') => {
    try {
      let content: string;
      let filename: string;
      let mimeType: string;

      switch (format) {
        case 'json':
          content = JSON.stringify(analysis, null, 2);
          filename = `analysis-${analysis._id}.json`;
          mimeType = 'application/json';
          break;
        case 'csv':
          content = `Analysis ID,Type,Query,Result,Confidence Score,Risk Rating,Processing Time,Created At\n${analysis._id},${analysis.analysis_type},"${analysis.query}","${analysis.result.replace(/"/g, '""')}",${analysis.confidence_score || 'N/A'},${analysis.risk_rating || 'N/A'},${analysis.processing_time || 'N/A'},${analysis.created_at}`;
          filename = `analysis-${analysis._id}.csv`;
          mimeType = 'text/csv';
          break;
        case 'pdf':
          // For PDF, we'd need a PDF generation library
          toast({
            title: "PDF Export",
            description: "PDF export feature coming soon!",
          });
          return;
        default:
          return;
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
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Analysis History</h1>
        <p className="text-gray-600 mt-2">
          View your completed financial document analyses and results.
        </p>
      </div>

      {/* Search and Filter Controls */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-5 w-5" />
            Search & Filter
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
            {/* Search */}
            <div className="lg:col-span-2">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                <Input
                  placeholder="Search analyses..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>

            {/* Type Filter */}
            <Select value={typeFilter} onValueChange={setTypeFilter}>
              <SelectTrigger>
                <SelectValue placeholder="Filter by type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Types</SelectItem>
                <SelectItem value="comprehensive">Comprehensive</SelectItem>
                <SelectItem value="investment">Investment</SelectItem>
                <SelectItem value="risk">Risk</SelectItem>
                <SelectItem value="verification">Verification</SelectItem>
              </SelectContent>
            </Select>

            {/* Date Filter */}
            <Select value={dateFilter} onValueChange={setDateFilter}>
              <SelectTrigger>
                <SelectValue placeholder="Filter by date" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Time</SelectItem>
                <SelectItem value="today">Today</SelectItem>
                <SelectItem value="week">This Week</SelectItem>
                <SelectItem value="month">This Month</SelectItem>
                <SelectItem value="year">This Year</SelectItem>
              </SelectContent>
            </Select>

            {/* Sort */}
            <div className="flex gap-2">
              <Select value={sortBy} onValueChange={setSortBy}>
                <SelectTrigger>
                  <SelectValue placeholder="Sort by" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="created_at">Date</SelectItem>
                  <SelectItem value="analysis_type">Type</SelectItem>
                  <SelectItem value="processing_time">Processing Time</SelectItem>
                  <SelectItem value="confidence_score">Confidence Score</SelectItem>
                </SelectContent>
              </Select>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')}
              >
                {sortOrder === 'asc' ? <SortAsc className="h-4 w-4" /> : <SortDesc className="h-4 w-4" />}
              </Button>
            </div>
          </div>

          {/* Bulk Actions */}
          {selectedAnalyses.length > 0 && (
            <div className="mt-4 p-4 bg-blue-50 rounded-lg">
              <div className="flex items-center justify-between">
                <span className="text-sm text-blue-700">
                  {selectedAnalyses.length} analysis(es) selected
                </span>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      // Implement bulk export
                      toast({
                        title: "Bulk export",
                        description: "Bulk export feature coming soon!",
                      });
                    }}
                  >
                    <Download className="h-4 w-4 mr-2" />
                    Export Selected
                  </Button>
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {displayAnalyses.length === 0 ? (
        <Card>
          <CardContent className="text-center py-12">
            <BarChart3 className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-4 text-lg font-medium text-gray-900">No analyses yet</h3>
            <p className="mt-2 text-gray-500">
              You haven't completed any document analyses yet.
            </p>
            <Button className="mt-4" onClick={() => window.location.href = '/upload'}>
              Start Your First Analysis
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6">
          {displayAnalyses.map((analysis) => (
            <Card key={analysis._id} className={selectedAnalyses.includes(analysis._id) ? 'ring-2 ring-blue-500' : ''}>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-3">
                    <input
                      type="checkbox"
                      checked={selectedAnalyses.includes(analysis._id)}
                      onChange={(e) => {
                        if (e.target.checked) {
                          setSelectedAnalyses([...selectedAnalyses, analysis._id]);
                        } else {
                          setSelectedAnalyses(selectedAnalyses.filter(id => id !== analysis._id));
                        }
                      }}
                      className="h-4 w-4 text-blue-600 rounded border-gray-300"
                    />
                    <BarChart3 className="h-8 w-8 text-green-600" />
                    <div>
                      <CardTitle className="text-lg">
                        {analysis.analysis_type.charAt(0).toUpperCase() + analysis.analysis_type.slice(1)} Analysis
                      </CardTitle>
                      <CardDescription>
                        Completed on {formatDate(analysis.created_at)}
                      </CardDescription>
                    </div>
                  </div>
                  <Badge className={getAnalysisTypeColor(analysis.analysis_type)}>
                    {analysis.analysis_type}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                  <div className="flex items-center space-x-2 text-sm text-gray-600">
                    <Clock className="h-4 w-4" />
                    <span>Processing: {formatDuration(analysis.processing_time)}</span>
                  </div>
                  <div className="flex items-center space-x-2 text-sm text-gray-600">
                    <FileText className="h-4 w-4" />
                    <span>Agent: {analysis.agent_used || 'N/A'}</span>
                  </div>
                  <div className="text-sm text-gray-600">
                    Query: {analysis.query.length > 50 
                      ? `${analysis.query.substring(0, 50)}...` 
                      : analysis.query}
                  </div>
                </div>

                {/* Analysis Result Preview */}
                <div className="mb-4 p-4 bg-gray-50 rounded-lg">
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="font-medium">Analysis Result</h4>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setExpandedAnalysis(expandedAnalysis === analysis._id ? null : analysis._id)}
                    >
                      {expandedAnalysis === analysis._id ? 'Show Less' : 'Show More'}
                    </Button>
                  </div>
                  <p className="text-sm text-gray-700">
                    {expandedAnalysis === analysis._id 
                      ? analysis.result
                      : analysis.result.length > 200 
                        ? `${analysis.result.substring(0, 200)}...` 
                        : analysis.result}
                  </p>
                </div>

                {/* Additional Metrics */}
                {(analysis.confidence_score || analysis.risk_rating) && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                    {analysis.confidence_score && (
                      <div className="text-sm">
                        <span className="font-medium">Confidence Score: </span>
                        <span className="text-green-600">
                          {(analysis.confidence_score * 100).toFixed(1)}%
                        </span>
                      </div>
                    )}
                    {analysis.risk_rating && (
                      <div className="text-sm">
                        <span className="font-medium">Risk Rating: </span>
                        <Badge variant="outline" className="ml-1">
                          {analysis.risk_rating}
                        </Badge>
                      </div>
                    )}
                  </div>
                )}
                
                <div className="flex flex-wrap gap-2">
                  <Button 
                    variant="outline" 
                    size="sm"
                    onClick={() => setViewingAnalysis(analysis)}
                  >
                    <Eye className="h-4 w-4 mr-2" />
                    View Full Analysis
                  </Button>
                  
                  {/* Export Options */}
                  <div className="flex gap-1">
                    <Button 
                      variant="outline" 
                      size="sm"
                      onClick={() => exportAnalysis(analysis, 'json')}
                    >
                      <Download className="h-4 w-4 mr-2" />
                      JSON
                    </Button>
                    <Button 
                      variant="outline" 
                      size="sm"
                      onClick={() => exportAnalysis(analysis, 'csv')}
                    >
                      <Download className="h-4 w-4 mr-2" />
                      CSV
                    </Button>
                  </div>
                  
                  <Button 
                    variant="outline" 
                    size="sm"
                    onClick={() => {
                      // Copy to clipboard
                      navigator.clipboard.writeText(analysis.result);
                      toast({
                        title: "Copied to clipboard",
                        description: "Analysis result copied to clipboard.",
                      });
                    }}
                  >
                    <ExternalLink className="h-4 w-4 mr-2" />
                    Copy Result
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Analysis Detail View Modal */}
      {viewingAnalysis && (
        <AnalysisDetailView
          analysis={viewingAnalysis}
          onClose={() => setViewingAnalysis(null)}
        />
      )}
    </div>
  );
};

export default AnalysisHistory;

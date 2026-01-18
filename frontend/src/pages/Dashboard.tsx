import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { useAuth } from '../hooks/useAuth';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { BarChart3, FileText, Upload, History, TrendingUp, Users } from 'lucide-react';
import { documentService, analysisService } from '../services/api';
import { useNavigate } from 'react-router-dom';

const Dashboard: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  // Fetch real data from API
  const { data: documentsData, isLoading: documentsLoading } = useQuery({
    queryKey: ['dashboard-documents'],
    queryFn: () => documentService.getDocuments(50, 0),
  });

  const { data: analysesData, isLoading: analysesLoading } = useQuery({
    queryKey: ['dashboard-analyses'],
    queryFn: () => analysisService.getHistory(50, 0),
  });

  // Memoize the arrays to prevent unnecessary re-renders
  const documents = React.useMemo(() => {
    return documentsData?.documents || [];
  }, [documentsData?.documents]);

  const analyses = React.useMemo(() => {
    return analysesData?.analyses || [];
  }, [analysesData?.analyses]);
  
  const totalDocuments = documents.length;
  const completedAnalyses = analyses.length;

  // Helper function to check if date is within last week
  const isWithinLastWeek = (dateString: string): boolean => {
    if (!dateString) return false;
    const date = new Date(dateString);
    if (isNaN(date.getTime())) return false;
    
    const weekAgo = new Date();
    weekAgo.setDate(weekAgo.getDate() - 7);
    return date > weekAgo;
  };

  const stats = [
    {
      title: 'Total Documents',
      value: totalDocuments.toString(),
      description: `${documents.filter(doc => isWithinLastWeek(doc.upload_date)).length} uploaded this week`,
      icon: FileText,
      color: 'text-blue-600',
    },
    {
      title: 'Analyses Completed',
      value: completedAnalyses.toString(),
      description: `${analyses.filter(analysis => isWithinLastWeek(analysis.created_at)).length} completed this week`,
      icon: BarChart3,
      color: 'text-green-600',
    },
  ];

  // Create recent activities from real data only
  const recentActivities = React.useMemo(() => {
    const activities: Array<{
      id: string;
      type: string;
      title: string;
      description: string;
      time: string;
      status: string;
    }> = [];
    
    // Add recent documents
    documents.slice(0, 5).forEach(doc => {
      activities.push({
        id: `doc-${doc._id}`,
        type: 'upload',
        title: doc.original_filename,
        description: `Document uploaded successfully`,
        time: formatTimeAgo(doc.upload_date),
        status: doc.analysis_status,
      });
    });
    
    // Add recent analyses
    analyses.slice(0, 5).forEach(analysis => {
      activities.push({
        id: `analysis-${analysis._id}`,
        type: 'analysis',
        title: `${analysis.analysis_type.charAt(0).toUpperCase() + analysis.analysis_type.slice(1)} Analysis`,
        description: 'Analysis completed',
        time: formatTimeAgo(analysis.created_at),
        status: 'completed',
      });
    });
    
    // Sort by time and take first 6
    return activities
      .sort((a, b) => {
        // Sort by actual date, not the formatted time string
        const aDateString = a.type === 'upload' 
          ? documents.find(d => d._id === a.id.replace('doc-', ''))?.upload_date
          : analyses.find(an => an._id === a.id.replace('analysis-', ''))?.created_at;
        const bDateString = b.type === 'upload'
          ? documents.find(d => d._id === b.id.replace('doc-', ''))?.upload_date
          : analyses.find(an => an._id === b.id.replace('analysis-', ''))?.created_at;
        
        const aDate = aDateString ? new Date(aDateString) : new Date(0);
        const bDate = bDateString ? new Date(bDateString) : new Date(0);
        
        // Handle invalid dates by putting them at the end
        const aTime = isNaN(aDate.getTime()) ? 0 : aDate.getTime();
        const bTime = isNaN(bDate.getTime()) ? 0 : bDate.getTime();
        
        return bTime - aTime;
      })
      .slice(0, 6);
  }, [documents, analyses]);

  // Helper function to format time ago
  function formatTimeAgo(dateString: string): string {
    if (!dateString) return 'Unknown time';
    
    const now = new Date();
    const date = new Date(dateString);
    
    // Check if the date is valid
    if (isNaN(date.getTime())) {
      console.warn('Invalid date string:', dateString);
      return 'Unknown time';
    }
    
    const diffInSeconds = Math.floor((now.getTime() - date.getTime()) / 1000);
    
    if (diffInSeconds < 60) return 'Just now';
    if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)} minutes ago`;
    if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)} hours ago`;
    if (diffInSeconds < 604800) return `${Math.floor(diffInSeconds / 86400)} days ago`;
    return date.toLocaleDateString('en-IN');
  }

  // Show loading state
  if (documentsLoading || analysesLoading) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">
            Welcome back, {user?.username}!
          </h1>
          <p className="text-gray-600 mt-2">
            Loading your financial document analysis data...
          </p>
        </div>
        <div className="flex items-center justify-center min-h-64">
          <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">
          Welcome back, {user?.username}!
        </h1>
        <p className="text-gray-600 mt-2">
          Here's what's happening with your financial document analysis.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <Card key={stat.title}>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">
                  {stat.title}
                </CardTitle>
                <Icon className={`h-4 w-4 ${stat.color}`} />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stat.value}</div>
                <p className="text-xs text-muted-foreground">
                  {stat.description}
                </p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Activities */}
        <Card>
          <CardHeader>
            <CardTitle>Recent Activities</CardTitle>
            <CardDescription>
              Your latest document uploads and analyses
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {recentActivities.length > 0 ? (
                recentActivities.map((activity) => (
                  <div key={activity.id} className="flex items-center space-x-4">
                    <div className="flex-shrink-0">
                      {activity.type === 'upload' ? (
                        <Upload className="h-5 w-5 text-blue-600" />
                      ) : (
                        <BarChart3 className="h-5 w-5 text-green-600" />
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {activity.title}
                      </p>
                      <p className="text-sm text-gray-500 truncate">
                        {activity.description}
                      </p>
                    </div>
                    <div className="flex-shrink-0 text-sm text-gray-500">
                      {activity.time}
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-center py-8">
                  <BarChart3 className="mx-auto h-12 w-12 text-gray-400" />
                  <h3 className="mt-4 text-lg font-medium text-gray-900">No recent activity</h3>
                  <p className="mt-2 text-gray-500">
                    Upload your first document to get started with analysis.
                  </p>
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Quick Actions */}
        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
            <CardDescription>
              Common tasks and shortcuts
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div 
                className="flex items-center space-x-4 p-4 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                onClick={() => navigate('/upload')}
              >
                <Upload className="h-6 w-6 text-blue-600" />
                <div>
                  <h3 className="font-medium">Upload New Document</h3>
                  <p className="text-sm text-gray-500">
                    Analyze a new financial document
                  </p>
                </div>
              </div>
              
              <div 
                className="flex items-center space-x-4 p-4 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                onClick={() => navigate('/history')}
              >
                <History className="h-6 w-6 text-green-600" />
                <div>
                  <h3 className="font-medium">View Analysis History</h3>
                  <p className="text-sm text-gray-500">
                    Review past analyses and results
                  </p>
                </div>
              </div>
              
              <div 
                className="flex items-center space-x-4 p-4 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                onClick={() => navigate('/documents')}
              >
                <FileText className="h-6 w-6 text-purple-600" />
                <div>
                  <h3 className="font-medium">Manage Documents</h3>
                  <p className="text-sm text-gray-500">
                    View and organize your documents
                  </p>
                </div>
              </div>

              {user?.role === 'admin' && (
                <div 
                  className="flex items-center space-x-4 p-4 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                  onClick={() => navigate('/admin')}
                >
                  <Users className="h-6 w-6 text-red-600" />
                  <div>
                    <h3 className="font-medium">Admin Panel</h3>
                    <p className="text-sm text-gray-500">
                      Manage users and system settings
                    </p>
                  </div>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default Dashboard;

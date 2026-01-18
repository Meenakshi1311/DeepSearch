import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useLocation, useNavigate } from 'react-router-dom';
import { adminService } from '../services/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import UserList from '../components/UserList';
import AddUserForm from '../components/AddUserForm';
import { 
  Users, 
  Activity, 
  BarChart3, 
  AlertTriangle,
  CheckCircle
} from 'lucide-react';

const AdminPanel: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const [showAddUserForm, setShowAddUserForm] = useState(false);
  
  // Determine active tab based on URL
  const getActiveTab = () => {
    const path = location.pathname;
    if (path.includes('/admin/users')) return 'user-management';
    if (path.includes('/admin/audit-logs')) return 'audit-logs';
    if (path.includes('/admin/settings')) return 'settings';
    return 'audit-logs'; // default
  };

  const activeTab = getActiveTab();

  const { data: auditLogs, isLoading: logsLoading, error: logsError } = useQuery({
    queryKey: ['audit-logs'],
    queryFn: () => adminService.getAuditLogs(undefined, 50, 0),
  });

  const { data: stats, isLoading: statsLoading, error: statsError } = useQuery({
    queryKey: ['admin-stats'],
    queryFn: () => adminService.getStats(),
  });


  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-IN', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      timeZone: 'Asia/Kolkata',
    });
  };

  const getActionColor = (action: string) => {
    switch (action) {
      case 'login':
        return 'bg-green-100 text-green-800';
      case 'upload_document':
        return 'bg-blue-100 text-blue-800';
      case 'complete_analysis':
        return 'bg-purple-100 text-purple-800';
      case 'create_user':
        return 'bg-orange-100 text-orange-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const systemStats = [
    {
      title: 'Total Users',
      value: statsLoading ? '...' : stats?.total_users?.toLocaleString() || '0',
      description: 'Registered users',
      icon: Users,
      color: 'text-blue-600',
    },
    {
      title: 'Documents Processed',
      value: statsLoading ? '...' : stats?.total_documents?.toLocaleString() || '0',
      description: 'Total documents uploaded',
      icon: BarChart3,
      color: 'text-green-600',
    },
    {
      title: 'Analyses Completed',
      value: statsLoading ? '...' : stats?.total_analyses?.toLocaleString() || '0',
      description: 'Total analyses performed',
      icon: Activity,
      color: 'text-purple-600',
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Admin Panel</h1>
        <p className="text-gray-600 mt-2">
          System administration and monitoring dashboard.
        </p>
      </div>

      {/* System Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {systemStats.map((stat) => {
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

      {/* Admin Tabs */}
      <Tabs value={activeTab} onValueChange={(value) => {
        if (value === 'audit-logs') navigate('/admin/audit-logs');
        else if (value === 'user-management') navigate('/admin/users');
        else if (value === 'settings') navigate('/admin/settings');
      }} className="space-y-6">
        <TabsList>
          <TabsTrigger value="audit-logs">Audit Logs</TabsTrigger>
          <TabsTrigger value="user-management">User Management</TabsTrigger>
          <TabsTrigger value="settings">Settings</TabsTrigger>
        </TabsList>

        <TabsContent value="audit-logs" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Recent Audit Logs</CardTitle>
              <CardDescription>
                System activity and user actions
              </CardDescription>
            </CardHeader>
            <CardContent>
              {logsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
                </div>
              ) : logsError ? (
                <div className="text-center py-8">
                  <AlertTriangle className="mx-auto h-12 w-12 text-red-400" />
                  <h3 className="mt-4 text-lg font-medium text-gray-900">Error Loading Audit Logs</h3>
                  <p className="mt-2 text-gray-500">
                    {logsError.message || 'Failed to load audit logs'}
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  {auditLogs?.logs?.slice(0, 10).map((log: any) => (
                    <div key={log._id} className="flex items-center justify-between p-4 border rounded-lg">
                      <div className="flex items-center space-x-4">
                        <div className="flex-shrink-0">
                          {log.action === 'login' ? (
                            <CheckCircle className="h-5 w-5 text-green-600" />
                          ) : log.action === 'upload_document' ? (
                            <BarChart3 className="h-5 w-5 text-blue-600" />
                          ) : (
                            <Activity className="h-5 w-5 text-gray-600" />
                          )}
                        </div>
                        <div>
                          <p className="text-sm font-medium">
                            {log.action.replace('_', ' ').toUpperCase()}
                          </p>
                          <p className="text-xs text-gray-500">
                            User: {log.user_id} | Resource: {log.resource_type}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center space-x-2">
                        <Badge className={getActionColor(log.action)}>
                          {log.action}
                        </Badge>
                        <span className="text-xs text-gray-500">
                          {formatDate(log.timestamp)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>


        <TabsContent value="user-management" className="space-y-6">
          <UserList onAddUser={() => setShowAddUserForm(true)} />
        </TabsContent>

        <TabsContent value="settings" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>System Settings</CardTitle>
              <CardDescription>
                Configure system-wide settings and preferences
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="space-y-4">
                    <h3 className="text-lg font-medium">General Settings</h3>
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium">System Name</p>
                          <p className="text-sm text-gray-500">Financial Document Analyzer</p>
                        </div>
                        <Button variant="outline" size="sm">Edit</Button>
                      </div>
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium">Maintenance Mode</p>
                          <p className="text-sm text-gray-500">Disable user access during maintenance</p>
                        </div>
                        <Button variant="outline" size="sm">Configure</Button>
                      </div>
                    </div>
                  </div>
                  
                  <div className="space-y-4">
                    <h3 className="text-lg font-medium">Security Settings</h3>
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium">Session Timeout</p>
                          <p className="text-sm text-gray-500">30 minutes</p>
                        </div>
                        <Button variant="outline" size="sm">Change</Button>
                      </div>
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium">Password Policy</p>
                          <p className="text-sm text-gray-500">Minimum 8 characters</p>
                        </div>
                        <Button variant="outline" size="sm">Edit</Button>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="border-t pt-6">
                  <h3 className="text-lg font-medium mb-4">AI Provider Settings</h3>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <Card>
                      <CardHeader className="pb-3">
                        <CardTitle className="text-sm">OpenAI</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="flex items-center justify-between">
                          <Badge variant="outline">Configured</Badge>
                          <Button variant="outline" size="sm">Settings</Button>
                        </div>
                      </CardContent>
                    </Card>
                    <Card>
                      <CardHeader className="pb-3">
                        <CardTitle className="text-sm">Anthropic</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="flex items-center justify-between">
                          <Badge variant="secondary">Not Configured</Badge>
                          <Button variant="outline" size="sm">Setup</Button>
                        </div>
                      </CardContent>
                    </Card>
                    <Card>
                      <CardHeader className="pb-3">
                        <CardTitle className="text-sm">Google Gemini</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="flex items-center justify-between">
                          <Badge variant="secondary">Not Configured</Badge>
                          <Button variant="outline" size="sm">Setup</Button>
                        </div>
                      </CardContent>
                    </Card>
                  </div>
                </div>

                <div className="border-t pt-6">
                  <h3 className="text-lg font-medium mb-4">Database Settings</h3>
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium">Connection Status</p>
                        <p className="text-sm text-gray-500">Connected to MongoDB</p>
                      </div>
                      <Badge className="bg-green-100 text-green-800">Online</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium">Backup Schedule</p>
                        <p className="text-sm text-gray-500">Daily at 2:00 AM</p>
                      </div>
                      <Button variant="outline" size="sm">Configure</Button>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Add User Modal */}
      {showAddUserForm && (
        <AddUserForm onClose={() => setShowAddUserForm(false)} />
      )}
    </div>
  );
};

export default AdminPanel;

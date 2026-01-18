# Financial Document Analyzer - API Documentation

## Overview

The Financial Document Analyzer API provides comprehensive financial document analysis using AI-powered agents. The API is built with FastAPI and provides RESTful endpoints for document upload, analysis, user management, and system administration.

## Base URL

```
Production: https://api.yourdomain.com
Development: http://localhost:8000
```

## Authentication

The API uses JWT (JSON Web Token) authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

### Getting a Token

```http
POST /auth/login
Content-Type: application/json

{
  "username": "your_username",
  "password": "your_password"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

## User Roles

- **admin**: Full system access, user management, system monitoring
- **analyst**: Document analysis, view own documents and analyses
- **viewer**: View own documents and analyses (read-only)

## API Endpoints

### Authentication

#### Login
```http
POST /auth/login
```

**Request Body:**
```json
{
  "username": "string",
  "password": "string"
}
```

**Response:**
```json
{
  "access_token": "string",
  "token_type": "string",
  "expires_in": 1800
}
```

**Error Responses:**
- `400 Bad Request`: Invalid username format
- `401 Unauthorized`: Incorrect credentials

#### Get Current User
```http
GET /auth/me
Authorization: Bearer <token>
```

**Response:**
```json
{
  "id": "string",
  "username": "string",
  "email": "string",
  "role": "string",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z",
  "last_login": "2024-01-01T00:00:00Z"
}
```

#### Register User (Admin Only)
```http
POST /auth/register
Authorization: Bearer <admin-token>
```

**Request Body:**
```json
{
  "username": "string",
  "email": "string",
  "password": "string",
  "role": "viewer|analyst|admin"
}
```

**Response:**
```json
{
  "message": "User created successfully",
  "user_id": "string"
}
```

### Document Analysis

#### Analyze Document
```http
POST /analyze
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

**Form Data:**
- `file`: Document file (required) - PDF, Excel, CSV, Word, TXT, or RTF
- `query`: Analysis query (optional, default: "Analyze this financial document for investment insights")
- `analysis_type`: Type of analysis (optional, default: "comprehensive")

**Analysis Types:**
- `comprehensive`: Full analysis with all agents
- `investment`: Investment-focused analysis
- `risk`: Risk assessment analysis
- `verification`: Document verification

**Response:**
```json
{
  "status": "success",
  "query": "string",
  "analysis_type": "string",
  "analysis": "string",
  "file_processed": "string",
  "file_id": "string",
  "document_id": "string",
  "result_id": "string",
  "processing_time": 45.2
}
```

**Error Responses:**
- `400 Bad Request`: Invalid file type, file too large, invalid query, unsupported file format
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `429 Too Many Requests`: Rate limit exceeded

### Document Management

#### Get User Documents
```http
GET /documents?limit=50&skip=0
Authorization: Bearer <token>
```

**Query Parameters:**
- `limit`: Number of documents to return (default: 50)
- `skip`: Number of documents to skip (default: 0)

**Response:**
```json
{
  "documents": [
    {
      "_id": "string",
      "user_id": "string",
      "filename": "string",
      "original_filename": "string",
      "file_size": 1024000,
      "file_type": "pdf",
      "upload_date": "2024-01-01T00:00:00Z",
      "analysis_status": "completed|processing|failed",
      "analysis_type": "string",
      "query": "string",
      "file_path": "string"
    }
  ],
  "total": 25,
  "limit": 50,
  "skip": 0
}
```

#### Get Document Details
```http
GET /documents/{document_id}
Authorization: Bearer <token>
```

**Response:**
```json
{
  "_id": "string",
  "user_id": "string",
  "filename": "string",
  "original_filename": "string",
  "file_size": 1024000,
  "file_type": "pdf",
  "upload_date": "2024-01-01T00:00:00Z",
  "analysis_status": "completed",
  "analysis_type": "comprehensive",
  "query": "string",
  "file_path": "string"
}
```

### Analysis History

#### Get Analysis History
```http
GET /analysis/history?limit=50&skip=0
Authorization: Bearer <token>
```

**Response:**
```json
{
  "analyses": [
    {
      "_id": "string",
      "document_id": "string",
      "user_id": "string",
      "analysis_type": "string",
      "query": "string",
      "result": "string",
      "confidence_score": 0.95,
      "risk_rating": "low|medium|high",
      "investment_recommendation": "string",
      "created_at": "2024-01-01T00:00:00Z",
      "processing_time": 45.2,
      "agent_used": "string",
      "tools_used": ["string"]
    }
  ],
  "total": 15,
  "limit": 50,
  "skip": 0
}
```

#### Get Analysis Result
```http
GET /analysis/{result_id}
Authorization: Bearer <token>
```

**Response:**
```json
{
  "_id": "string",
  "document_id": "string",
  "user_id": "string",
  "analysis_type": "string",
  "query": "string",
  "result": "string",
  "confidence_score": 0.95,
  "risk_rating": "low",
  "investment_recommendation": "string",
  "created_at": "2024-01-01T00:00:00Z",
  "processing_time": 45.2,
  "agent_used": "financial_analyst_crew",
  "tools_used": ["read_financial_document", "search_tool"]
}
```

### System Information

#### Health Check
```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z",
  "services": {
    "api": "running",
    "database": "connected",
    "llm": "available"
  }
}
```

#### API Status
```http
GET /
```

**Response:**
```json
{
  "message": "Financial Document Analyzer API is running",
  "version": "1.0.0",
  "status": "healthy"
}
```

### AI Provider Management

#### Get Available AI Providers
```http
GET /ai/providers
```

**Response:**
```json
{
  "providers": [
    {
      "name": "openai",
      "configured": true,
      "available_models": [
        "gpt-4o",
        "gpt-4o-mini",
        "gpt-4-turbo",
        "gpt-4",
        "gpt-3.5-turbo"
      ],
      "default_model": "gpt-4o"
    },
    {
      "name": "gemini",
      "configured": true,
      "available_models": [
        "gemini/gemini-2.5-flash",
        "gemini/gemini-2.0-flash",
        "gemini/gemini-2.0-pro",
        "gemini/gemini-1.5-pro",
        "gemini/gemini-1.5-flash"
      ],
      "default_model": "gemini/gemini-2.0-flash"
    }
  ],
  "default_provider": "openai"
}
```

#### Get Provider Models
```http
GET /ai/providers/{provider}/models
```

**Path Parameters:**
- `provider`: AI provider name (openai, gemini)

**Response:**
```json
{
  "provider": "openai",
  "models": [
    "gpt-4o",
    "gpt-4o-mini",
    "gpt-4-turbo",
    "gpt-4",
    "gpt-3.5-turbo"
  ],
  "configured": true
}
```

#### Analyze with Specific AI Provider
```http
POST /ai/analyze
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

**Form Data:**
- `file`: Document file (required)
- `query`: Analysis query (required)
- `analysis_type`: Type of analysis (optional, default: "comprehensive")
- `provider`: AI provider (optional, uses default if not specified)
- `model`: Specific model (optional, uses provider default if not specified)

**Response:**
```json
{
  "status": "success",
  "query": "string",
  "analysis_type": "string",
  "provider": "openai",
  "model": "gpt-4o",
  "analysis": "string",
  "file_processed": "string",
  "file_id": "string",
  "document_id": "string",
  "result_id": "string",
  "processing_time": 45.2
}
```

**Error Responses:**
- `400 Bad Request`: Unsupported provider, provider not configured, invalid file type
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `429 Too Many Requests`: Rate limit exceeded

### Admin Endpoints

#### Get All Users (Admin Only)
```http
GET /admin/users
Authorization: Bearer <admin-token>
```

**Response:**
```json
{
  "users": [
    {
      "_id": "string",
      "username": "string",
      "email": "string",
      "role": "string",
      "is_active": true,
      "created_at": "2024-01-01T00:00:00Z",
      "last_login": "2024-01-01T00:00:00Z"
    }
  ],
  "total": 10
}
```

#### Get Audit Logs (Admin Only)
```http
GET /admin/audit-logs?user_id=string&limit=100&skip=0
Authorization: Bearer <admin-token>
```

**Query Parameters:**
- `user_id`: Filter by user ID (optional)
- `limit`: Number of logs to return (default: 100)
- `skip`: Number of logs to skip (default: 0)

**Response:**
```json
{
  "logs": [
    {
      "_id": "string",
      "user_id": "string",
      "action": "string",
      "resource_type": "string",
      "resource_id": "string",
      "timestamp": "2024-01-01T00:00:00Z",
      "ip_address": "192.168.1.1",
      "user_agent": "string",
      "details": {}
    }
  ],
  "total": 150,
  "limit": 100,
  "skip": 0
}
```

#### Get System Metrics (Admin Only)
```http
GET /admin/metrics?metric_type=string&hours=24
Authorization: Bearer <admin-token>
```

**Query Parameters:**
- `metric_type`: Type of metric to retrieve (optional)
- `hours`: Time range in hours (default: 24)

**Response:**
```json
{
  "metrics": [
    {
      "_id": "string",
      "timestamp": "2024-01-01T00:00:00Z",
      "metric_type": "string",
      "value": 123.45,
      "metadata": {}
    }
  ],
  "total": 50,
  "hours": 24,
  "metric_type": "api_call"
}
```

#### Get Admin Statistics (Admin Only)
```http
GET /admin/stats
Authorization: Bearer <admin-token>
```

**Response:**
```json
{
  "total_users": 25,
  "active_users": 18,
  "total_documents": 150,
  "total_analyses": 120,
  "system_health": {
    "database": "healthy",
    "redis": "healthy",
    "ai_providers": {
      "openai": "available",
      "gemini": "available"
    }
  },
  "recent_activity": {
    "uploads_last_24h": 12,
    "analyses_last_24h": 8,
    "new_users_last_7d": 3
  }
}
```

## Error Handling

### Standard Error Response Format

```json
{
  "detail": "Error message description"
}
```

### HTTP Status Codes

- `200 OK`: Request successful
- `201 Created`: Resource created successfully
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `409 Conflict`: Resource already exists
- `422 Unprocessable Entity`: Validation error
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Server error

### Common Error Scenarios

#### Authentication Errors
```json
{
  "detail": "Could not validate credentials"
}
```

#### Validation Errors
```json
{
  "detail": "Invalid file type. Supported formats: PDF, Excel (.xlsx, .xls), CSV, Word (.docx, .doc), TXT, RTF."
}
```

#### Rate Limiting
```json
{
  "detail": "Rate limit exceeded"
}
```

#### Permission Errors
```json
{
  "detail": "Insufficient permissions"
}
```

## Rate Limiting

The API implements rate limiting to prevent abuse:

- **General endpoints**: 100 requests per minute per IP
- **Analysis endpoints**: 10 requests per 5 minutes per IP
- **Authentication endpoints**: 5 requests per minute per IP

Rate limit headers are included in responses:
- `X-RateLimit-Limit`: Maximum requests allowed
- `X-RateLimit-Remaining`: Remaining requests in current window
- `X-RateLimit-Reset`: Time when the rate limit resets

## File Upload Guidelines

### Supported File Types
- **PDF**: `.pdf` - Financial reports, statements, and documents
- **Excel**: `.xlsx`, `.xls` - Spreadsheets and financial data
- **CSV**: `.csv` - Comma-separated value files
- **Word**: `.docx`, `.doc` - Word documents and reports
- **Text**: `.txt` - Plain text files
- **RTF**: `.rtf` - Rich text format documents

### File Size Limits
- Maximum file size: 100MB
- Recommended file size: < 10MB for optimal performance

### File Naming
- Filenames are automatically sanitized for security
- Original filenames are preserved in metadata
- Secure random filenames are generated for storage

### Upload Process
1. File is validated for type and size
2. Filename is sanitized and secured
3. File is temporarily stored for processing
4. Analysis is performed by AI agents
5. Temporary file is cleaned up
6. Results are stored in database

## Security Features

### Input Validation
- All inputs are validated and sanitized
- File uploads are scanned for malicious content
- Query parameters are length-limited and content-filtered

### Security Headers
The API includes security headers:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Strict-Transport-Security: max-age=31536000`

### Audit Logging
All significant actions are logged:
- User authentication
- Document uploads
- Analysis requests
- Administrative actions
- Security events

## SDK Examples

### Python Example

```python
import requests
import json

# Authentication
auth_response = requests.post(
    "https://api.yourdomain.com/auth/login",
    json={"username": "your_username", "password": "your_password"}
)
token = auth_response.json()["access_token"]

# Upload and analyze document
headers = {"Authorization": f"Bearer {token}"}
files = {"file": open("document.pdf", "rb")}
data = {
    "query": "Analyze this financial document for investment opportunities",
    "analysis_type": "comprehensive"
}

response = requests.post(
    "https://api.yourdomain.com/analyze",
    headers=headers,
    files=files,
    data=data
)

result = response.json()
print(f"Analysis: {result['analysis']}")

# Analyze with specific AI provider
data_with_provider = {
    "query": "Analyze this financial document for investment opportunities",
    "analysis_type": "comprehensive",
    "provider": "gemini",
    "model": "gemini/gemini-2.0-flash"
}

response = requests.post(
    "https://api.yourdomain.com/ai/analyze",
    headers=headers,
    files=files,
    data=data_with_provider
)

result = response.json()
print(f"Analysis with Gemini: {result['analysis']}")
```

### JavaScript Example

```javascript
// Authentication
const authResponse = await fetch('https://api.yourdomain.com/auth/login', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    username: 'your_username',
    password: 'your_password'
  })
});

const { access_token } = await authResponse.json();

// Upload and analyze document
const formData = new FormData();
formData.append('file', fileInput.files[0]);
formData.append('query', 'Analyze this financial document');
formData.append('analysis_type', 'comprehensive');

const response = await fetch('https://api.yourdomain.com/analyze', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${access_token}`
  },
  body: formData
});

const result = await response.json();
console.log('Analysis:', result.analysis);

// Analyze with specific AI provider
const formDataWithProvider = new FormData();
formDataWithProvider.append('file', fileInput.files[0]);
formDataWithProvider.append('query', 'Analyze this financial document');
formDataWithProvider.append('analysis_type', 'comprehensive');
formDataWithProvider.append('provider', 'gemini');
formDataWithProvider.append('model', 'gemini/gemini-2.0-flash');

const responseWithProvider = await fetch('https://api.yourdomain.com/ai/analyze', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${access_token}`
  },
  body: formDataWithProvider
});

const resultWithProvider = await responseWithProvider.json();
console.log('Analysis with Gemini:', resultWithProvider.analysis);
```

### cURL Examples

#### Login
```bash
curl -X POST "https://api.yourdomain.com/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "your_username", "password": "your_password"}'
```

#### Analyze Document
```bash
curl -X POST "https://api.yourdomain.com/analyze" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@document.pdf" \
  -F "query=Analyze this financial document" \
  -F "analysis_type=comprehensive"
```

#### Analyze with Specific AI Provider
```bash
curl -X POST "https://api.yourdomain.com/ai/analyze" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@document.pdf" \
  -F "query=Analyze this financial document" \
  -F "analysis_type=comprehensive" \
  -F "provider=gemini" \
  -F "model=gemini/gemini-2.0-flash"
```

#### Get Available AI Providers
```bash
curl -X GET "https://api.yourdomain.com/ai/providers" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Get Documents
```bash
curl -X GET "https://api.yourdomain.com/documents" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Webhook Support

Webhooks can be configured to receive notifications for:
- Analysis completion
- Document processing status changes
- System alerts
- User activity

Webhook payload format:
```json
{
  "event_type": "analysis_completed",
  "timestamp": "2024-01-01T00:00:00Z",
  "data": {
    "document_id": "string",
    "user_id": "string",
    "analysis_id": "string",
    "status": "completed"
  }
}
```

## API Versioning

The API uses URL versioning:
- Current version: v1 (default)
- Future versions: v2, v3, etc.

Example:
```
https://api.yourdomain.com/v1/analyze
```

## Support and Contact

For API support:
- Check the health endpoint for system status
- Review error messages and status codes
- Check rate limiting headers
- Contact system administrator for issues

## AI Provider Configuration

The API supports multiple AI providers for document analysis:

### OpenAI Configuration
Set the following environment variables:
```bash
OPENAI_API_KEY=your_openai_api_key_here
DEFAULT_AI_PROVIDER=openai  # Optional, defaults to openai
```

### Google Gemini Configuration
Set the following environment variables:
```bash
GOOGLE_API_KEY=your_google_api_key_here
DEFAULT_AI_PROVIDER=gemini  # Optional, defaults to openai
```

### Provider Selection
- Use `/ai/providers` endpoint to check available providers
- Use `/ai/analyze` endpoint to specify provider and model
- Default provider is used if none specified in `/analyze` endpoint

## Changelog

### Version 1.1.0
- Added multi-AI provider support (OpenAI and Google Gemini)
- Added AI provider management endpoints (`/ai/providers`, `/ai/providers/{provider}/models`)
- Added provider-specific analysis endpoint (`/ai/analyze`)
- Added admin statistics endpoint (`/admin/stats`)
- Expanded supported file types (Excel, CSV, Word, TXT, RTF)
- Enhanced error messages with detailed file type information

### Version 1.0.0
- Initial API release
- Document analysis endpoints
- User authentication and management
- Admin panel endpoints
- Rate limiting and security features

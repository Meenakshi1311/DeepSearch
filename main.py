from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
import uuid
import asyncio
import logging
import re
import signal
from typing import Optional
import aiofiles
from datetime import datetime, timedelta, timezone

from crewai import Crew, Process
from agents import create_agents_with_provider
from task import create_tasks_with_agents, analyze_financial_document, investment_analysis, risk_assessment, verification
from llm_factory import LLMFactory
from auth import (
    authenticate_user, create_access_token, get_current_active_user, 
    require_analyst_or_admin, require_admin, TokenData, UserLogin, UserCreate, Token
)
from json_encoder import jsonable_encoder
from database import connect_to_mongo, close_mongo_connection, db_ops, DocumentMetadata, AnalysisResult, AuditLog
from security import (
    SecurityMiddleware, FileUploadSecurity, InputValidator, 
    SecurityAudit, initialize_security, rate_limiter
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# IST timezone (UTC+5:30)
IST = timezone(timedelta(hours=5, minutes=30))

# Timeout configurations
FILE_UPLOAD_TIMEOUT = 300  # 5 minutes for file upload
ANALYSIS_TIMEOUT = 600     # 10 minutes for analysis
DATABASE_TIMEOUT = 30      # 30 seconds for database operations

def get_ist_now() -> datetime:
    """Get current datetime in IST timezone"""
    return datetime.now(IST)

def get_file_type_from_extension(filename: str) -> str:
    """Get file type from filename extension"""
    if not filename:
        return "unknown"
    
    ext = os.path.splitext(filename.lower())[1]
    type_mapping = {
        '.pdf': 'pdf',
        '.xlsx': 'excel',
        '.xls': 'excel',
        '.csv': 'csv',
        '.docx': 'word',
        '.doc': 'word',
        '.txt': 'text',
        '.rtf': 'rtf'
    }
    return type_mapping.get(ext, 'unknown')

async def extract_confidence_score(analysis_text: str) -> Optional[float]:
    """
    Extract confidence score from analysis text using LLM.
    """
    if not analysis_text:
        return None
    
    try:
        # Create LLM instance for confidence scoring
        llm = LLMFactory.create_llm()
        
        # Create a simple prompt for confidence scoring
        confidence_prompt = f"""
        Based on the following financial analysis text, provide a confidence score between 0.0 and 1.0.
        Consider the certainty, clarity, and strength of the analysis and recommendations.
        
        Analysis text:
        {analysis_text}
        
        Please respond with ONLY a number between 0.0 and 1.0 (e.g., 0.85 for 85% confidence).
        Do not include any other text or explanation.
        """
        
        # Get confidence score from LLM
        response = await llm.ainvoke(confidence_prompt)
        confidence_text = response.content.strip() if hasattr(response, 'content') else str(response).strip()
        
        # Extract numeric value
        import re
        match = re.search(r'(\d+(?:\.\d+)?)', confidence_text)
        if match:
            score = float(match.group(1))
            # Ensure score is between 0 and 1
            return max(0.0, min(1.0, score))
        else:
            # Fallback to default if parsing fails
            return 0.5
            
    except Exception as e:
        logger.warning(f"Failed to get confidence score from LLM: {str(e)}")
        # Fallback to default confidence score
        return 0.5

def extract_risk_rating(analysis_text: str) -> Optional[str]:
    """
    Extract risk rating from analysis text.
    Looks for patterns like "risk: high", "risk rating: medium", etc.
    """
    if not analysis_text:
        return None
    
    text_lower = analysis_text.lower()
    
    # Risk rating patterns
    risk_patterns = [
        r'risk[:\s]+(high|medium|low)',  # "risk: high"
        r'risk\s*rating[:\s]+(high|medium|low)',  # "risk rating: medium"
        r'(high|medium|low)\s*risk',     # "high risk"
    ]
    
    for pattern in risk_patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            return matches[0].capitalize()
    
    # Look for risk indicators in text
    if any(word in text_lower for word in ['high risk', 'very risky', 'dangerous', 'volatile']):
        return 'High'
    elif any(word in text_lower for word in ['low risk', 'safe', 'stable', 'conservative']):
        return 'Low'
    elif any(word in text_lower for word in ['moderate risk', 'medium risk', 'balanced']):
        return 'Medium'
    
    return None

def extract_investment_recommendation(analysis_text: str) -> Optional[str]:
    """
    Extract investment recommendation from analysis text.
    Returns the full investment recommendation section, not just buy/sell/hold.
    """
    if not analysis_text:
        return None
    
    # Look for investment recommendation sections
    patterns = [
        r'Investment Recommendation[s]?[:\s]*(.*?)(?=\n\n|\n[A-Z]|$)',
        r'Recommendation[s]?[:\s]*(.*?)(?=\n\n|\n[A-Z]|$)',
        r'Investment Analysis[:\s]*(.*?)(?=\n\n|\n[A-Z]|$)',
        r'Analysis[:\s]*(.*?)(?=\n\n|\n[A-Z]|$)',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, analysis_text, re.DOTALL | re.IGNORECASE)
        if matches:
            recommendation = matches[0].strip()
            # Clean up the text
            recommendation = re.sub(r'\n+', ' ', recommendation)
            recommendation = re.sub(r'\s+', ' ', recommendation)
            if len(recommendation) > 50:  # Only return substantial recommendations
                return recommendation
    
    # Fallback: look for simple buy/sell/hold patterns
    text_lower = analysis_text.lower()
    rec_patterns = [
        r'recommend[:\s]+(buy|sell|hold)',  # "recommend: buy"
        r'recommendation[:\s]+(buy|sell|hold)',  # "recommendation: hold"
        r'(buy|sell|hold)\s*recommendation',     # "buy recommendation"
        r'action[:\s]+(buy|sell|hold)',          # "action: sell"
    ]
    
    for pattern in rec_patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            return matches[0].capitalize()
    
    # Look for recommendation indicators in text
    if any(word in text_lower for word in ['buy', 'purchase', 'invest', 'acquire']):
        return 'Buy'
    elif any(word in text_lower for word in ['sell', 'divest', 'exit', 'liquidate']):
        return 'Sell'
    elif any(word in text_lower for word in ['hold', 'maintain', 'keep', 'retain']):
        return 'Hold'
    
    # If no specific recommendation found, return a portion of the analysis
    if len(analysis_text) > 200:
        return analysis_text[:500] + "..." if len(analysis_text) > 500 else analysis_text
    
    return None

app = FastAPI(
    title="Financial Document Analyzer",
    description="A comprehensive financial document analysis system using AI-powered analysis agents",
    version="1.0.0"
)

# Add CORS middleware with production-ready configuration
def get_cors_origins():
    """Get CORS origins from environment or use defaults"""
    origins_env = os.getenv("ALLOWED_ORIGINS", "")
    if origins_env:
        return [origin.strip() for origin in origins_env.split(",")]
    else:
        # Default development origins
        return [
            "http://localhost:3000",
            "http://localhost:8080",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8080"
        ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Accept",
        "Accept-Language",
        "Content-Language",
        "Content-Type",
        "Authorization",
        "X-Requested-With",
        "X-CSRFToken"
    ],
    expose_headers=["X-Total-Count", "X-Page-Count"],
    max_age=3600,  # Cache preflight requests for 1 hour
)

# Add security middleware
app.add_middleware(SecurityMiddleware, rate_limiter=rate_limiter)

# Security
security = HTTPBearer(auto_error=False)

# Database lifecycle events
@app.on_event("startup")
async def startup_event():
    """Initialize database connection and security on startup"""
    await connect_to_mongo()
    await initialize_security()
    logger.info("Application startup completed")

@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on shutdown"""
    await close_mongo_connection()
    logger.info("Application shutdown completed")

def run_crew(query: str, file_path: str = "data/sample.pdf", analysis_type: str = "comprehensive"):
    """Run the financial analysis crew based on analysis type"""
    try:
        # Create agents with current environment settings
        agents = create_agents_with_provider()
        
        if analysis_type == "comprehensive":
            financial_crew = Crew(
                agents=[agents['financial_analyst'], agents['investment_advisor'], agents['risk_assessor']],
                tasks=[analyze_financial_document, investment_analysis, risk_assessment],
                process=Process.sequential,
                verbose=True
            )
        elif analysis_type == "investment":
            financial_crew = Crew(
                agents=[agents['investment_advisor']],
                tasks=[investment_analysis],
                process=Process.sequential,
                verbose=True
            )
        elif analysis_type == "risk":
            financial_crew = Crew(
                agents=[agents['risk_assessor']],
                tasks=[risk_assessment],
                process=Process.sequential,
                verbose=True
            )
        elif analysis_type == "verification":
            financial_crew = Crew(
                agents=[agents['verifier']],
                tasks=[verification],
                process=Process.sequential,
                verbose=True
            )
        else:
            financial_crew = Crew(
                agents=[agents['financial_analyst']],
                tasks=[analyze_financial_document],
                process=Process.sequential,
                verbose=True
            )
        
        result = financial_crew.kickoff({'query': query, 'file_path': file_path})
        return result
        
    except Exception as e:
        logger.error(f"Error in crew execution: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Crew execution failed: {str(e)}")

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Financial Document Analyzer API is running",
        "version": "1.0.0",
        "status": "healthy"
    }

@app.get("/health")
async def health_check():
    """Detailed health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": get_ist_now().isoformat(),
        "services": {
            "api": "running",
            "database": "connected",
            "llm": "available"
        }
    }

@app.get("/favicon.ico")
async def favicon():
    """Serve favicon.ico to prevent proxy errors"""
    # Return a simple 204 No Content response for favicon requests
    from fastapi.responses import Response
    return Response(status_code=204)

@app.get("/manifest.json")
async def manifest():
    """Serve manifest.json to prevent proxy errors"""
    # Return a simple 204 No Content response for manifest requests
    from fastapi.responses import Response
    return Response(status_code=204)

@app.options("/{path:path}")
async def options_handler(path: str):
    """Handle CORS preflight requests"""
    return {"message": "OK"}

# Authentication endpoints
@app.post("/auth/login", response_model=Token)
async def login(user_credentials: UserLogin, request: Request):
    """Authenticate user and return access token"""
    # Input validation
    if not InputValidator.validate_username(user_credentials.username):
        await SecurityAudit.log_security_event(
            "invalid_username_login",
            None,
            request.client.host if request.client else "unknown",
            {"username": user_credentials.username},
            "warning"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid username format"
        )
    
    # First check if user exists and is active
    from database import db_ops
    user_exists = await db_ops.get_user_by_username(user_credentials.username)
    
    if not user_exists:
        await SecurityAudit.log_security_event(
            "failed_login",
            None,
            request.client.host if request.client else "unknown",
            {"username": user_credentials.username, "reason": "user_not_found"},
            "warning"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user_exists.get("is_active", True):
        await SecurityAudit.log_security_event(
            "failed_login",
            None,
            request.client.host if request.client else "unknown",
            {"username": user_credentials.username, "reason": "account_inactive"},
            "warning"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive. Please contact an administrator.",
        )
    
    # Now authenticate with password
    user = await authenticate_user(user_credentials.username, user_credentials.password)
    if not user:
        await SecurityAudit.log_security_event(
            "failed_login",
            None,
            request.client.host if request.client else "unknown",
            {"username": user_credentials.username, "reason": "invalid_password"},
            "warning"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Update last login
    await db_ops.update_user_last_login(str(user["_id"]))
    
    # Create access token
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(
        data={"sub": user["username"], "user_id": str(user["_id"]), "role": user["role"]},
        expires_delta=access_token_expires
    )
    
    # Log authentication
    await db_ops.create_audit_log({
        "user_id": str(user["_id"]),
        "action": "login",
        "resource_type": "user",
        "resource_id": str(user["_id"]),
        "timestamp": get_ist_now(),
        "details": {"username": user["username"]}
    })
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": 1800  # 30 minutes
    }

@app.get("/auth/me")
async def get_current_user_info(current_user: TokenData = Depends(get_current_active_user)):
    """Get current user information"""
    # Use database lookup
    user = await db_ops.get_user_by_id(current_user.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Convert ObjectId and datetime to JSON-serializable format
    user_data = jsonable_encoder(user)
    
    return {
        "id": user_data["_id"],
        "username": user_data["username"],
        "email": user_data["email"],
        "role": user_data["role"],
        "is_active": user_data["is_active"],
        "created_at": user_data["created_at"],
        "last_login": user_data.get("last_login")
    }

@app.post("/auth/register")
async def register_user(user_data: UserCreate, current_user: TokenData = Depends(require_admin)):
    """Register a new user (admin only)"""
    # Check if user already exists
    existing_user = await db_ops.get_user_by_username(user_data.username)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    # Create new user
    from auth import get_password_hash
    user_doc = {
        "username": user_data.username,
        "email": user_data.email,
        "role": user_data.role,
        "hashed_password": get_password_hash(user_data.password),
        "is_active": True,
        "created_at": get_ist_now()
    }
    
    user_id = await db_ops.create_user(user_doc)
    
    # Log user creation
    await db_ops.create_audit_log({
        "user_id": current_user.user_id,
        "action": "create_user",
        "resource_type": "user",
        "resource_id": user_id,
        "timestamp": get_ist_now(),
        "details": {"new_username": user_data.username, "new_role": user_data.role}
    })
    
    return {"message": "User created successfully", "user_id": user_id}

@app.post("/analyze")
async def analyze_financial_document(
    request: Request,
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    analysis_type: str = Form(default="comprehensive"),
    current_user: TokenData = Depends(require_analyst_or_admin)
):
    """Analyze financial document and provide comprehensive investment recommendations"""
    
    # Security validation
    if not FileUploadSecurity.validate_file_type(file.filename, file.content_type):
        await SecurityAudit.log_security_event(
            "invalid_file_type",
            current_user.user_id,
            request.client.host if request.client else "unknown",
            {"filename": file.filename, "content_type": file.content_type},
            "warning"
        )
        
        # Provide more specific error messages
        if not file.filename:
            error_msg = "No filename provided."
        elif not file.content_type:
            error_msg = "File type could not be determined."
        elif file.content_type not in ALLOWED_FILE_TYPES:
            supported_types = "PDF, Excel (.xlsx, .xls), CSV, Word (.docx, .doc), TXT, RTF"
            error_msg = f"Invalid file type '{file.content_type}'. Supported formats: {supported_types}."
        else:
            supported_extensions = ['.pdf', '.xlsx', '.xls', '.csv', '.docx', '.doc', '.txt', '.rtf']
            file_ext = os.path.splitext(file.filename.lower())[1]
            if file_ext not in supported_extensions:
                error_msg = f"File '{file.filename}' has unsupported extension. Supported: {', '.join(supported_extensions)}."
            else:
                error_msg = "File validation failed. Please ensure the file is in a supported format."
        
        raise HTTPException(
            status_code=400, 
            detail=error_msg
        )
    
    if not FileUploadSecurity.validate_file_size(file.size or 0):
        await SecurityAudit.log_security_event(
            "file_size_exceeded",
            current_user.user_id,
            request.client.host if request.client else "unknown",
            {"filename": file.filename, "file_size": file.size},
            "warning"
        )
        raise HTTPException(
            status_code=400,
            detail="File size exceeds 100MB limit"
        )
    
    if not InputValidator.validate_query(query):
        await SecurityAudit.log_security_event(
            "invalid_query",
            current_user.user_id,
            request.client.host if request.client else "unknown",
            {"query_length": len(query) if query else 0},
            "warning"
        )
        raise HTTPException(
            status_code=400,
            detail="Invalid query format or content"
        )
    
    # Validate analysis type
    if not InputValidator.validate_analysis_type(analysis_type):
        await SecurityAudit.log_security_event(
            "invalid_analysis_type",
            current_user.user_id,
            request.client.host if request.client else "unknown",
            {"analysis_type": analysis_type},
            "warning"
        )
        raise HTTPException(
            status_code=400,
            detail="Invalid analysis type format or content"
        )
    
    # Generate secure filename
    secure_filename = FileUploadSecurity.generate_secure_filename(file.filename)
    file_path = f"data/{secure_filename}"
    
    # Create document metadata record
    doc_metadata = {
        "user_id": current_user.user_id,
        "filename": file.filename,
        "original_filename": file.filename,
        "file_size": file.size or 0,
        "file_type": get_file_type_from_extension(file.filename),
        "upload_date": get_ist_now(),
        "analysis_status": "processing",
        "analysis_type": analysis_type,
        "query": query,
        "file_path": file_path
    }
    
    try:
        # Ensure data directory exists
        os.makedirs("data", exist_ok=True)
        
        # Save uploaded file with timeout and memory management
        try:
            async with asyncio.timeout(FILE_UPLOAD_TIMEOUT):
                # For large files, read in chunks to manage memory
                chunk_size = 1024 * 1024  # 1MB chunks
                async with aiofiles.open(file_path, "wb") as f:
                    while True:
                        chunk = await file.read(chunk_size)
                        if not chunk:
                            break
                        await f.write(chunk)
                        # Force garbage collection for large files
                        if file.size and file.size > 10 * 1024 * 1024:  # 10MB+
                            import gc
                            gc.collect()
        except asyncio.TimeoutError:
            # Clean up partial file
            if os.path.exists(file_path):
                os.remove(file_path)
            raise HTTPException(
                status_code=408,
                detail=f"File upload timeout. Please try with a smaller file or check your connection."
            )
        except MemoryError:
            # Clean up partial file
            if os.path.exists(file_path):
                os.remove(file_path)
            raise HTTPException(
                status_code=413,
                detail=f"File too large for processing. Please try with a smaller file."
            )
        
        # Validate query
        if not query or query.strip() == "":
            query = "Analyze this financial document for investment insights"
        
        # Create document record in database
        doc_id = await db_ops.create_document_metadata(doc_metadata)
        
        # Log document upload
        await db_ops.create_audit_log({
            "user_id": current_user.user_id,
            "action": "upload_document",
            "resource_type": "document",
            "resource_id": doc_id,
            "timestamp": get_ist_now(),
            "ip_address": request.client.host if request.client else None,
            "details": {
                "filename": file.filename,
                "file_size": file.size,
                "analysis_type": analysis_type
            }
        })
        
        # Process the financial document with all analysts
        logger.info(f"Starting analysis for file: {file.filename}, type: {analysis_type}")
        start_time = get_ist_now()
        
        try:
            async with asyncio.timeout(ANALYSIS_TIMEOUT):
                # Run analysis in thread pool to avoid blocking
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None, 
                    run_crew, 
                    query.strip(), 
                    file_path, 
                    analysis_type
                )
        except asyncio.TimeoutError:
            # Update document status to failed
            await db_ops.update_document_status(doc_id, "failed")
            raise HTTPException(
                status_code=408,
                detail=f"Analysis timeout. The document may be too complex or the AI service is slow. Please try again."
            )
        
        processing_time = (get_ist_now() - start_time).total_seconds()
        
        # Update document status
        await db_ops.update_document_status(doc_id, "completed")
        
        # Extract confidence score and other metrics from analysis result
        result_text = str(response)
        confidence_score = await extract_confidence_score(result_text)
        risk_rating = extract_risk_rating(result_text)
        investment_recommendation = extract_investment_recommendation(result_text)
        
        # Create analysis result record
        analysis_result = {
            "document_id": doc_id,
            "user_id": current_user.user_id,
            "query": query,
            "file_path": file_path,
            "analysis_type": analysis_type,
            "result": result_text,
            "created_at": get_ist_now(),
            "processing_time": processing_time,
            "agent_used": "financial_analyst_crew",
            "confidence_score": confidence_score,
            "risk_rating": risk_rating,
            "investment_recommendation": investment_recommendation
        }
        
        result_id = await db_ops.create_analysis_result(analysis_result)
        
        # Log analysis completion
        await db_ops.create_audit_log({
            "user_id": current_user.user_id,
            "action": "complete_analysis",
            "resource_type": "analysis",
            "resource_id": result_id,
            "timestamp": get_ist_now(),
            "details": {
                "document_id": doc_id,
                "analysis_type": analysis_type,
                "processing_time": processing_time
            }
        })
        
        return {
            "status": "success",
            "query": query,
            "analysis_type": analysis_type,
            "analysis": result_text,
            "file_processed": file.filename,
            "file_id": doc_id,
            "document_id": doc_id,
            "result_id": result_id,
            "processing_time": processing_time,
            "confidence_score": confidence_score,
            "risk_rating": risk_rating,
            "investment_recommendation": investment_recommendation
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing financial document: {str(e)}")
        
        # Update document status to failed
        try:
            await db_ops.update_document_status(doc_id, "failed")
        except Exception as db_error:
            logger.error(f"Failed to update document status: {db_error}")
        
        # Log the error
        try:
            await db_ops.create_audit_log({
                "user_id": current_user.user_id,
                "action": "analysis_failed",
                "resource_type": "document",
                "resource_id": doc_id,
                "timestamp": get_ist_now(),
                "details": {
                    "error": str(e),
                    "filename": file.filename,
                    "analysis_type": analysis_type
                }
            })
        except Exception as log_error:
            logger.error(f"Failed to log error: {log_error}")
        
        raise HTTPException(status_code=500, detail=f"Error processing financial document: {str(e)}")
    
    finally:
        # Clean up uploaded file
        if 'file_path' in locals() and os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"Cleaned up temporary file: {file_path}")
            except Exception as e:
                logger.warning(f"Failed to clean up file {file_path}: {str(e)}")

# Document management endpoints
@app.get("/documents")
async def get_user_documents(
    current_user: TokenData = Depends(get_current_active_user),
    limit: int = 50,
    skip: int = 0
):
    """Get user's uploaded documents"""
    documents = await db_ops.get_user_documents(current_user.user_id, limit, skip)
    return {
        "documents": documents,
        "total": len(documents),
        "limit": limit,
        "skip": skip
    }

@app.get("/documents/{document_id}")
async def get_document(
    document_id: str,
    current_user: TokenData = Depends(get_current_active_user)
):
    """Get specific document details"""
    document = await db_ops.get_document_by_id(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check if user owns the document or is admin
    if document["user_id"] != current_user.user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return document

@app.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    current_user: TokenData = Depends(get_current_active_user)
):
    """Delete a document"""
    document = await db_ops.get_document_by_id(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check if user owns the document or is admin
    if document["user_id"] != current_user.user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Delete the physical file
    try:
        if os.path.exists(document["file_path"]):
            os.remove(document["file_path"])
    except Exception as e:
        logger.warning(f"Failed to delete physical file {document['file_path']}: {str(e)}")
    
    # Delete from database
    await db_ops.delete_document(document_id)
    
    # Log deletion
    await db_ops.create_audit_log({
        "user_id": current_user.user_id,
        "action": "delete_document",
        "resource_type": "document",
        "resource_id": document_id,
        "timestamp": get_ist_now(),
        "details": {"filename": document["original_filename"]}
    })
    
    return {"message": "Document deleted successfully"}

@app.get("/documents/{document_id}/preview")
async def preview_document(
    document_id: str,
    token: str = None
):
    """Preview a document (for iframe access)"""
    # Verify token if provided
    if token:
        try:
            from auth import verify_token
            current_user = verify_token(token)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token required"
        )
    
    document = await db_ops.get_document_by_id(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check if user owns the document or is admin
    if document["user_id"] != current_user.user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Check if file exists
    if not os.path.exists(document["file_path"]):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on disk"
        )
    
    # Log preview
    await db_ops.create_audit_log({
        "user_id": current_user.user_id,
        "action": "preview_document",
        "resource_type": "document",
        "resource_id": document_id,
        "timestamp": get_ist_now(),
        "details": {"filename": document["original_filename"]}
    })
    
    # Return file for preview (inline display)
    from fastapi.responses import FileResponse
    return FileResponse(
        path=document["file_path"],
        filename=document["original_filename"],
        media_type="application/pdf",
        headers={
            "Content-Disposition": "inline",
            "X-Frame-Options": "SAMEORIGIN",
            "Content-Security-Policy": "frame-ancestors 'self'"
        }
    )

@app.get("/documents/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: TokenData = Depends(get_current_active_user)
):
    """Download a document"""
    print(f"Download request received for document_id: {document_id}, user_id: {current_user.user_id}")
    
    try:
        document = await db_ops.get_document_by_id(document_id)
        if not document:
            print(f"Document not found in database: {document_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        print(f"Document found: {document['original_filename']}, file_path: {document['file_path']}")
        
        # Check if user owns the document or is admin
        if document["user_id"] != current_user.user_id and current_user.role != "admin":
            print(f"Access denied: user {current_user.user_id} trying to access document owned by {document['user_id']}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        # Check if file exists
        file_path = document["file_path"]
        if not os.path.exists(file_path):
            print(f"File not found at path: {file_path}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File not found on disk: {file_path}"
            )
        
        print(f"File exists, proceeding with download: {file_path}")
        
        # Log download
        await db_ops.create_audit_log({
            "user_id": current_user.user_id,
            "action": "download_document",
            "resource_type": "document",
            "resource_id": document_id,
            "timestamp": get_ist_now(),
            "details": {"filename": document["original_filename"]}
        })
        
        # Return file for download
        from fastapi.responses import FileResponse
        return FileResponse(
            path=file_path,
            filename=document["original_filename"],
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=\"{document['original_filename']}\"",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET",
                "Access-Control-Allow-Headers": "Authorization, Content-Type"
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Download error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/analysis/history")
async def get_analysis_history(
    current_user: TokenData = Depends(get_current_active_user),
    limit: int = 50,
    skip: int = 0
):
    """Get user's analysis history"""
    analyses = await db_ops.get_user_analysis_history(current_user.user_id, limit, skip)
    return {
        "analyses": analyses,
        "total": len(analyses),
        "limit": limit,
        "skip": skip
    }

@app.get("/analysis/{result_id}")
async def get_analysis_result(
    result_id: str,
    current_user: TokenData = Depends(get_current_active_user)
):
    """Get specific analysis result"""
    # Get analysis result from database
    analysis = await db_ops.get_analysis_result_by_id(result_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis result not found"
        )
    
    # Check if user owns the analysis or is admin
    if analysis["user_id"] != current_user.user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return analysis

# Admin endpoints
@app.get("/admin/users")
async def get_all_users(
    current_user: TokenData = Depends(require_admin),
    limit: int = 100,
    skip: int = 0
):
    """Get all users (admin only)"""
    users = await db_ops.get_all_users(limit, skip)
    
    # Convert ObjectId and datetime to JSON-serializable format
    serialized_users = []
    for user in users:
        user_dict = jsonable_encoder(user)
        # Rename _id to id for frontend compatibility
        if '_id' in user_dict:
            user_dict['id'] = user_dict.pop('_id')
        serialized_users.append(user_dict)
    
    return {
        "users": serialized_users,
        "total": len(serialized_users),
        "limit": limit,
        "skip": skip
    }

@app.put("/admin/users/{user_id}")
async def update_user(
    user_id: str,
    user_data: dict,
    current_user: TokenData = Depends(require_admin)
):
    """Update user information (admin only)"""
    try:
        # Validate required fields
        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No update data provided"
            )
        
        # Check if user exists
        existing_user = await db_ops.get_user_by_id(user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Validate username if provided
        if "username" in user_data:
            if not InputValidator.validate_username(user_data["username"]):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid username format"
                )
            
            # Check if username is already taken by another user
            existing_username_user = await db_ops.get_user_by_username(user_data["username"])
            if existing_username_user and str(existing_username_user["_id"]) != user_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username already taken"
                )
        
        # Validate email if provided
        if "email" in user_data:
            if not InputValidator.validate_email(user_data["email"]):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid email format"
                )
        
        # Validate role if provided
        if "role" in user_data:
            valid_roles = ["admin", "analyst", "viewer"]
            if user_data["role"] not in valid_roles:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid role. Must be one of: {', '.join(valid_roles)}"
                )
        
        # Hash password if provided
        if "password" in user_data and user_data["password"]:
            from auth import get_password_hash
            user_data["hashed_password"] = get_password_hash(user_data["password"])
            del user_data["password"]  # Remove plain password
        
        # Update user
        success = await db_ops.update_user(user_id, user_data)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No changes made to user"
            )
        
        # Log the action
        await db_ops.create_audit_log({
            "user_id": current_user.user_id,
            "action": "update_user",
            "resource_type": "user",
            "resource_id": user_id,
            "details": f"Updated user {user_data.get('username', existing_user.get('username', 'unknown'))}",
            "timestamp": get_ist_now(),
            "ip_address": "127.0.0.1",  # In production, get from request
            "user_agent": "admin-panel"
        })
        
        return {"message": "User updated successfully", "user_id": user_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user"
        )

@app.get("/admin/audit-logs")
async def get_audit_logs(
    current_user: TokenData = Depends(require_admin),
    user_id: str = None,
    limit: int = 100,
    skip: int = 0
):
    """Get audit logs (admin only)"""
    # Use database query
    logs = await db_ops.get_audit_logs(user_id, limit, skip)
    
    # Convert ObjectId and datetime to JSON-serializable format
    serialized_logs = [jsonable_encoder(log) for log in logs]
    
    return {
        "logs": serialized_logs,
        "total": len(serialized_logs),
        "limit": limit,
        "skip": skip
    }

@app.get("/admin/metrics")
async def get_system_metrics(
    current_user: TokenData = Depends(require_admin),
    metric_type: str = None,
    hours: int = 24
):
    """Get system metrics (admin only)"""
    # Use database query
    metrics = await db_ops.get_system_metrics(metric_type, hours)
    
    # Convert ObjectId and datetime to JSON-serializable format
    serialized_metrics = [jsonable_encoder(metric) for metric in metrics]
    
    return {
        "metrics": serialized_metrics,
        "total": len(serialized_metrics),
        "hours": hours,
        "metric_type": metric_type
    }

@app.get("/admin/stats")
async def get_admin_stats(
    current_user: TokenData = Depends(require_admin)
):
    """Get admin dashboard statistics (admin only)"""
    try:
        # Get counts from database
        user_count = await db_ops.get_user_count()
        document_count = await db_ops.get_document_count()
        analysis_count = await db_ops.get_analysis_count()
        
        return {
            "total_users": user_count,
            "total_documents": document_count,
            "total_analyses": analysis_count
        }
    except Exception as e:
        logger.error(f"Error getting admin stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get admin statistics")

# AI Provider Management endpoints
@app.get("/ai/providers")
async def get_available_providers():
    """Get list of available AI providers and their status"""
    providers = []
    
    for provider in LLMFactory.SUPPORTED_PROVIDERS:
        is_configured = LLMFactory.validate_provider_config(provider)
        available_models = LLMFactory.get_available_models(provider)
        
        providers.append({
            "name": provider,
            "configured": is_configured,
            "available_models": available_models,
            "default_model": available_models[0] if available_models else None
        })
    
    return {
        "providers": providers,
        "default_provider": os.getenv("DEFAULT_AI_PROVIDER", "openai")
    }

@app.get("/ai/providers/{provider}/models")
async def get_provider_models(provider: str):
    """Get available models for a specific provider"""
    if provider not in LLMFactory.SUPPORTED_PROVIDERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported provider: {provider}"
        )
    
    models = LLMFactory.get_available_models(provider)
    is_configured = LLMFactory.validate_provider_config(provider)
    
    return {
        "provider": provider,
        "models": models,
        "configured": is_configured
    }

@app.post("/ai/analyze")
async def analyze_with_provider(
    query: str = Form(...),
    file: UploadFile = File(...),
    analysis_type: str = Form("comprehensive"),
    provider: str = Form(None),
    model: str = Form(None),
    current_user: TokenData = Depends(require_analyst_or_admin)
):
    """Analyze financial document with specified AI provider"""
    try:
        # Validate provider
        if provider and provider not in LLMFactory.SUPPORTED_PROVIDERS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported provider: {provider}"
            )
        
        # Validate provider configuration
        if provider and not LLMFactory.validate_provider_config(provider):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Provider {provider} is not properly configured"
            )
        
        # Use default provider if none specified
        if not provider:
            provider = os.getenv("DEFAULT_AI_PROVIDER", "openai")
        
        # Read file content first to get actual size
        content = await file.read()
        file_size = len(content)
        
        # Validate file type
        if not FileUploadSecurity.validate_file_type(file.filename, file.content_type):
            supported_types = "PDF, Excel (.xlsx, .xls), CSV, Word (.docx, .doc), TXT, RTF"
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file type. Supported formats: {supported_types}."
            )
        
        # Validate file size
        if not FileUploadSecurity.validate_file_size(file_size):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File size exceeds 100MB limit. File size: {file_size / (1024*1024):.2f}MB"
            )
        
        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join("data", unique_filename)
        
        # Save uploaded file
        os.makedirs("data", exist_ok=True)
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)
        
        # Create document metadata record
        doc_metadata = {
            "user_id": current_user.user_id,
            "filename": file.filename,
            "original_filename": file.filename,
            "file_size": file_size,
            "file_type": get_file_type_from_extension(file.filename),
            "upload_date": get_ist_now(),
            "analysis_status": "processing",
            "analysis_type": analysis_type,
            "query": query,
            "file_path": file_path
        }
        
        # Create document record in database
        doc_id = await db_ops.create_document_metadata(doc_metadata)
        
        # Log document upload
        await db_ops.create_audit_log({
            "user_id": current_user.user_id,
            "action": "upload_document",
            "resource_type": "document",
            "resource_id": doc_id,
            "timestamp": get_ist_now(),
            "details": {
                "filename": file.filename,
                "file_size": file_size,
                "analysis_type": analysis_type,
                "provider": provider
            }
        })
        
        # Create agents with specified provider
        agents = create_agents_with_provider(provider)
        
        # Create tasks with provider-specific agents
        tasks = create_tasks_with_agents(agents)
        
        # Create crew with provider-specific agents and tasks
        if analysis_type == "comprehensive":
            financial_crew = Crew(
                agents=[agents['financial_analyst'], agents['investment_advisor'], agents['risk_assessor']],
                tasks=[tasks['analyze_financial_document'], tasks['investment_analysis'], tasks['risk_assessment']],
                process=Process.sequential,
                verbose=True
            )
        elif analysis_type == "investment":
            financial_crew = Crew(
                agents=[agents['investment_advisor']],
                tasks=[tasks['investment_analysis']],
                process=Process.sequential,
                verbose=True
            )
        elif analysis_type == "risk":
            financial_crew = Crew(
                agents=[agents['risk_assessor']],
                tasks=[tasks['risk_assessment']],
                process=Process.sequential,
                verbose=True
            )
        elif analysis_type == "verification":
            financial_crew = Crew(
                agents=[agents['verifier']],
                tasks=[tasks['verification']],
                process=Process.sequential,
                verbose=True
            )
        else:
            financial_crew = Crew(
                agents=[agents['financial_analyst']],
                tasks=[tasks['analyze_financial_document']],
                process=Process.sequential,
                verbose=True
            )
        
        # Execute analysis
        start_time = get_ist_now()
        result = financial_crew.kickoff({'query': query, 'file_path': file_path})
        processing_time = (get_ist_now() - start_time).total_seconds()
        
        # Update document status to completed
        await db_ops.update_document_status(doc_id, "completed")
        
        # Extract confidence score and other metrics from analysis result
        result_text = str(result)
        confidence_score = await extract_confidence_score(result_text)
        risk_rating = extract_risk_rating(result_text)
        investment_recommendation = extract_investment_recommendation(result_text)
        
        # Store analysis result
        analysis_result = AnalysisResult(
            document_id=doc_id,
            user_id=current_user.user_id,
            query=query,
            file_path=file_path,
            analysis_type=analysis_type,
            ai_provider=provider,
            ai_model=model or LLMFactory.get_available_models(provider)[0],
            result=result_text,
            created_at=datetime.utcnow(),
            processing_time=processing_time,
            agent_used="financial_analyst_crew",
            tools_used=["pdf_reader", "financial_analyzer", "investment_advisor", "risk_assessor"],
            confidence_score=confidence_score,
            risk_rating=risk_rating,
            investment_recommendation=investment_recommendation
        )
        
        result_id = await db_ops.create_analysis_result(analysis_result.dict())
        
        # Log the analysis
        await db_ops.create_audit_log({
            "user_id": current_user.user_id,
            "action": "analysis",
            "resource_type": "analysis",
            "resource_id": result_id,
            "timestamp": get_ist_now(),
            "details": {
                "document_id": doc_id,
                "query": query,
                "analysis_type": analysis_type,
                "ai_provider": provider,
                "ai_model": model or LLMFactory.get_available_models(provider)[0],
                "processing_time": processing_time
            }
        })
        
        return {
            "result": str(result),
            "analysis_id": result_id,
            "document_id": doc_id,
            "provider": provider,
            "model": model or LLMFactory.get_available_models(provider)[0],
            "analysis_type": analysis_type,
            "processing_time": processing_time,
            "timestamp": get_ist_now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in analysis with provider {provider}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis failed: {str(e)}"
        )
    
    finally:
        # Clean up uploaded file
        if 'file_path' in locals() and os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"Cleaned up temporary file: {file_path}")
            except Exception as e:
                logger.warning(f"Failed to clean up file {file_path}: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
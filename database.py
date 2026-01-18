"""
Database configuration and models for the Financial Document Analyzer
"""
import os
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from uuid import uuid4
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import IndexModel, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError, NetworkTimeout
from pydantic import BaseModel, Field

# IST timezone (UTC+5:30)
IST = timezone(timedelta(hours=5, minutes=30))

def get_ist_now() -> datetime:
    """Get current datetime in IST timezone"""
    return datetime.now(IST)

async def retry_database_operation(operation, *args, **kwargs):
    """
    Retry database operations with exponential backoff
    """
    last_exception = None
    
    for attempt in range(MAX_RETRIES):
        try:
            return await operation(*args, **kwargs)
        except (ConnectionFailure, ServerSelectionTimeoutError, NetworkTimeout) as e:
            last_exception = e
            if attempt < MAX_RETRIES - 1:
                delay = RETRY_DELAY * (RETRY_BACKOFF_FACTOR ** attempt)
                logger.warning(f"Database operation failed (attempt {attempt + 1}/{MAX_RETRIES}): {e}. Retrying in {delay}s...")
                await asyncio.sleep(delay)
            else:
                logger.error(f"Database operation failed after {MAX_RETRIES} attempts: {e}")
        except Exception as e:
            # Don't retry for non-connection errors
            logger.error(f"Non-retryable database error: {e}")
            raise e
    
    # If we get here, all retries failed
    raise last_exception
from bson import ObjectId
import logging

logger = logging.getLogger(__name__)

# Database configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "financial_analyzer")

# Retry configuration
MAX_RETRIES = 3
RETRY_DELAY = 1  # seconds
RETRY_BACKOFF_FACTOR = 2

# Global database client
client: Optional[AsyncIOMotorClient] = None
database = None

# Pydantic models for database documents
class UserDocument(BaseModel):
    id: str = Field(alias="_id")
    username: str
    email: str
    role: str
    hashed_password: str
    is_active: bool = True
    created_at: datetime
    last_login: Optional[datetime] = None
    profile: Optional[Dict[str, Any]] = None

class DocumentMetadata(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    filename: str
    original_filename: str
    file_size: int
    file_type: str
    upload_date: datetime
    analysis_status: str  # "pending", "processing", "completed", "failed"
    analysis_type: str  # "comprehensive", "investment", "risk", "verification"
    query: str
    file_path: str
    metadata: Optional[Dict[str, Any]] = None

class AnalysisResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    document_id: str
    user_id: str
    query: str
    file_path: str
    analysis_type: str
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    result: str
    created_at: datetime
    confidence_score: Optional[float] = None
    risk_rating: Optional[str] = None
    investment_recommendation: Optional[str] = None
    processing_time: Optional[float] = None
    agent_used: Optional[str] = None
    tools_used: Optional[List[str]] = None

class AuditLog(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    action: str
    resource_type: str  # "document", "analysis", "user"
    resource_id: str
    timestamp: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

class SystemMetrics(BaseModel):
    id: str = Field(alias="_id")
    timestamp: datetime
    metric_type: str  # "api_call", "analysis_completed", "error"
    value: float
    metadata: Optional[Dict[str, Any]] = None

# Database connection functions
async def connect_to_mongo():
    """Create database connection"""
    global client, database
    try:
        client = AsyncIOMotorClient(MONGODB_URL)
        database = client[DATABASE_NAME]
        
        # Test the connection
        await client.admin.command('ping')
        logger.info("Connected to MongoDB successfully")
        
        # Create indexes
        await create_indexes()
        
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise

async def close_mongo_connection():
    """Close database connection"""
    global client
    if client:
        client.close()
        logger.info("Disconnected from MongoDB")

def convert_objectid_to_str(obj: Any) -> Any:
    """Convert MongoDB ObjectId and other non-serializable types to JSON-serializable format"""
    if isinstance(obj, ObjectId):
        return str(obj)
    elif isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {key: convert_objectid_to_str(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_objectid_to_str(item) for item in obj]
    else:
        return obj

async def create_indexes():
    """Create database indexes for optimal performance"""
    try:
        # Users collection indexes
        users_collection = database.users
        await users_collection.create_indexes([
            IndexModel([("username", ASCENDING)], unique=True),
            IndexModel([("email", ASCENDING)], unique=True),
            IndexModel([("role", ASCENDING)]),
            IndexModel([("is_active", ASCENDING)])
        ])
        
        # Documents collection indexes
        documents_collection = database.documents
        await documents_collection.create_indexes([
            IndexModel([("user_id", ASCENDING)]),
            IndexModel([("upload_date", DESCENDING)]),
            IndexModel([("analysis_status", ASCENDING)]),
            IndexModel([("analysis_type", ASCENDING)]),
            IndexModel([("user_id", ASCENDING), ("upload_date", DESCENDING)])
        ])
        
        # Analysis results collection indexes
        analysis_collection = database.analysis_results
        await analysis_collection.create_indexes([
            IndexModel([("document_id", ASCENDING)]),
            IndexModel([("user_id", ASCENDING)]),
            IndexModel([("created_at", DESCENDING)]),
            IndexModel([("analysis_type", ASCENDING)]),
            IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)])
        ])
        
        # Audit logs collection indexes
        audit_collection = database.audit_logs
        await audit_collection.create_indexes([
            IndexModel([("user_id", ASCENDING)]),
            IndexModel([("timestamp", DESCENDING)]),
            IndexModel([("action", ASCENDING)]),
            IndexModel([("resource_type", ASCENDING)]),
            IndexModel([("user_id", ASCENDING), ("timestamp", DESCENDING)])
        ])
        
        # System metrics collection indexes
        metrics_collection = database.system_metrics
        await metrics_collection.create_indexes([
            IndexModel([("timestamp", DESCENDING)]),
            IndexModel([("metric_type", ASCENDING)]),
            IndexModel([("metric_type", ASCENDING), ("timestamp", DESCENDING)])
        ])
        
        logger.info("Database indexes created successfully")
        
    except Exception as e:
        logger.error(f"Failed to create database indexes: {e}")
        raise

# Database operations
class DatabaseOperations:
    """Database operations class"""
    
    @staticmethod
    async def create_user(user_data: Dict[str, Any]) -> str:
        """Create a new user"""
        async def _create_user():
            result = await database.users.insert_one(user_data)
            return str(result.inserted_id)
        
        return await retry_database_operation(_create_user)
    
    @staticmethod
    async def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
        """Get user by username"""
        async def _get_user():
            return await database.users.find_one({"username": username})
        
        return await retry_database_operation(_get_user)
    
    @staticmethod
    async def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        from bson import ObjectId
        return await database.users.find_one({"_id": ObjectId(user_id)})
    
    @staticmethod
    async def update_user_last_login(user_id: str):
        """Update user's last login timestamp"""
        from bson import ObjectId
        await database.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"last_login": get_ist_now()}}
        )
    
    @staticmethod
    async def update_user(user_id: str, update_data: Dict[str, Any]) -> bool:
        """Update user information"""
        from bson import ObjectId
        async def _update_user():
            # Remove fields that shouldn't be updated directly
            update_data_clean = {k: v for k, v in update_data.items() 
                               if k not in ['_id', 'created_at', 'last_login']}
            
            if not update_data_clean:
                return False
                
            result = await database.users.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": update_data_clean}
            )
            return result.modified_count > 0
        
        return await retry_database_operation(_update_user)
    
    @staticmethod
    async def create_document_metadata(doc_data: Dict[str, Any]) -> str:
        """Create document metadata record"""
        async def _create_document():
            result = await database.documents.insert_one(doc_data)
            return str(result.inserted_id)
        
        return await retry_database_operation(_create_document)
    
    @staticmethod
    async def get_document_by_id(doc_id: str) -> Optional[Dict[str, Any]]:
        """Get document by ID"""
        try:
            result = await database.documents.find_one({"_id": ObjectId(doc_id)})
            return convert_objectid_to_str(result) if result else None
        except Exception:
            # If ObjectId conversion fails, try as string
            result = await database.documents.find_one({"_id": doc_id})
            return convert_objectid_to_str(result) if result else None
    
    @staticmethod
    async def get_user_documents(user_id: str, limit: int = 50, skip: int = 0) -> List[Dict[str, Any]]:
        """Get user's documents"""
        cursor = database.documents.find(
            {"user_id": user_id}
        ).sort("upload_date", DESCENDING).skip(skip).limit(limit)
        results = await cursor.to_list(length=limit)
        return [convert_objectid_to_str(result) for result in results]
    
    @staticmethod
    async def update_document_status(doc_id: str, status: str):
        """Update document analysis status"""
        try:
            await database.documents.update_one(
                {"_id": ObjectId(doc_id)},
                {"$set": {"analysis_status": status}}
            )
        except Exception:
            # If ObjectId conversion fails, try as string
            await database.documents.update_one(
                {"_id": doc_id},
                {"$set": {"analysis_status": status}}
            )
    
    @staticmethod
    async def create_analysis_result(result_data: Dict[str, Any]) -> str:
        """Create analysis result record"""
        async def _create_analysis():
            result = await database.analysis_results.insert_one(result_data)
            return str(result.inserted_id)
        
        return await retry_database_operation(_create_analysis)
    
    @staticmethod
    async def get_analysis_results_by_document(doc_id: str) -> List[Dict[str, Any]]:
        """Get analysis results for a document"""
        cursor = database.analysis_results.find({"document_id": doc_id})
        results = await cursor.to_list(length=None)
        return [convert_objectid_to_str(result) for result in results]
    
    @staticmethod
    async def get_user_analysis_history(user_id: str, limit: int = 50, skip: int = 0) -> List[Dict[str, Any]]:
        """Get user's analysis history"""
        cursor = database.analysis_results.find(
            {"user_id": user_id}
        ).sort("created_at", DESCENDING).skip(skip).limit(limit)
        results = await cursor.to_list(length=limit)
        return [convert_objectid_to_str(result) for result in results]
    
    @staticmethod
    async def create_audit_log(log_data: Dict[str, Any]) -> str:
        """Create audit log entry"""
        result = await database.audit_logs.insert_one(log_data)
        return str(result.inserted_id)
    
    @staticmethod
    async def get_audit_logs(user_id: str = None, limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        """Get audit logs"""
        query = {}
        if user_id:
            query["user_id"] = user_id
        
        cursor = database.audit_logs.find(query).sort("timestamp", DESCENDING).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)
    
    @staticmethod
    async def create_system_metric(metric_data: Dict[str, Any]) -> str:
        """Create system metric record"""
        result = await database.system_metrics.insert_one(metric_data)
        return str(result.inserted_id)
    
    @staticmethod
    async def get_system_metrics(metric_type: str = None, hours: int = 24) -> List[Dict[str, Any]]:
        """Get system metrics"""
        from datetime import timedelta
        
        query = {
            "timestamp": {
                "$gte": get_ist_now() - timedelta(hours=hours)
            }
        }
        
        if metric_type:
            query["metric_type"] = metric_type
        
        cursor = database.system_metrics.find(query).sort("timestamp", DESCENDING)
        return await cursor.to_list(length=None)
    
    @staticmethod
    async def get_analysis_result_by_id(result_id: str) -> Optional[Dict[str, Any]]:
        """Get analysis result by ID"""
        try:
            result = await database.analysis_results.find_one({"_id": ObjectId(result_id)})
            return convert_objectid_to_str(result) if result else None
        except Exception:
            # If ObjectId conversion fails, try as string
            result = await database.analysis_results.find_one({"_id": result_id})
            return convert_objectid_to_str(result) if result else None
    
    @staticmethod
    async def delete_document(doc_id: str):
        """Delete document from database"""
        try:
            await database.documents.delete_one({"_id": ObjectId(doc_id)})
        except Exception:
            # If ObjectId conversion fails, try as string
            await database.documents.delete_one({"_id": doc_id})
    
    @staticmethod
    async def get_all_users(limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        """Get all users (admin only)"""
        cursor = database.users.find({}).skip(skip).limit(limit)
        results = await cursor.to_list(length=limit)
        return [convert_objectid_to_str(result) for result in results]
    
    @staticmethod
    async def get_user_count() -> int:
        """Get total number of users"""
        return await database.users.count_documents({})
    
    @staticmethod
    async def get_document_count() -> int:
        """Get total number of documents"""
        return await database.documents.count_documents({})
    
    @staticmethod
    async def get_analysis_count() -> int:
        """Get total number of analysis results"""
        return await database.analysis_results.count_documents({})

# Initialize database operations instance
db_ops = DatabaseOperations()

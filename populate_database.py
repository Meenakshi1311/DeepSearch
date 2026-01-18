"""
Script to populate the database with initial user data
"""
import asyncio
import os
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext

# Database configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "financial_analyzer")

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# IST timezone (UTC+5:30)
IST = timezone(timedelta(hours=5, minutes=30))

def get_ist_now() -> datetime:
    """Get current datetime in IST timezone"""
    return datetime.now(IST)

def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)

async def populate_database():
    """Populate the database with initial data"""
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    
    try:
        # Clear existing users
        await db.users.delete_many({})
        
        # Create users collection with initial data
        users_data = [
            {
                "username": "admin",
                "email": "admin@financial-analyzer.com",
                "role": "admin",
                "hashed_password": get_password_hash("admin123"),
                "is_active": True,
                "created_at": get_ist_now(),
                "last_login": None
            },
            {
                "username": "analyst",
                "email": "analyst@financial-analyzer.com", 
                "role": "analyst",
                "hashed_password": get_password_hash("analyst123"),
                "is_active": True,
                "created_at": get_ist_now(),
                "last_login": None
            },
            {
                "username": "viewer",
                "email": "viewer@financial-analyzer.com",
                "role": "viewer", 
                "hashed_password": get_password_hash("viewer123"),
                "is_active": True,
                "created_at": get_ist_now(),
                "last_login": None
            }
        ]
        
        # Insert users
        result = await db.users.insert_many(users_data)
        print(f"Inserted {len(result.inserted_ids)} users")
        
        # Create some sample audit logs
        await db.audit_logs.delete_many({})
        audit_logs_data = [
            {
                "user_id": str(result.inserted_ids[0]),  # admin user
                "action": "login",
                "resource_type": "user",
                "resource_id": str(result.inserted_ids[0]),
                "timestamp": get_ist_now(),
                "details": {"username": "admin"}
            },
            {
                "user_id": str(result.inserted_ids[0]),  # admin user
                "action": "view_dashboard",
                "resource_type": "dashboard", 
                "resource_id": "dashboard",
                "timestamp": get_ist_now(),
                "details": {"page": "dashboard"}
            }
        ]
        
        await db.audit_logs.insert_many(audit_logs_data)
        print("Inserted sample audit logs")
        
        # Create some sample system metrics
        await db.system_metrics.delete_many({})
        metrics_data = [
            {
                "metric_type": "api_requests",
                "value": 150,
                "timestamp": get_ist_now(),
                "details": {"endpoint": "/auth/login"}
            },
            {
                "metric_type": "active_users",
                "value": 3,
                "timestamp": get_ist_now(),
                "details": {"users": ["admin", "analyst", "viewer"]}
            }
        ]
        
        await db.system_metrics.insert_many(metrics_data)
        print("Inserted sample system metrics")
        
        print("Database populated successfully!")
        
    except Exception as e:
        print(f"Error populating database: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    asyncio.run(populate_database())

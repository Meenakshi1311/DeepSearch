"""
Custom JSON encoder to handle MongoDB ObjectId and other non-serializable types
"""
import json
from datetime import datetime
from bson import ObjectId
from typing import Any


class CustomJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles MongoDB ObjectId and datetime objects"""
    
    def default(self, obj: Any) -> Any:
        if isinstance(obj, ObjectId):
            return str(obj)
        elif isinstance(obj, datetime):
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        return super().default(obj)


def jsonable_encoder(obj: Any) -> Any:
    """Convert objects to JSON-serializable format"""
    if isinstance(obj, ObjectId):
        return str(obj)
    elif isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {key: jsonable_encoder(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [jsonable_encoder(item) for item in obj]
    elif hasattr(obj, '__dict__'):
        return {key: jsonable_encoder(value) for key, value in obj.__dict__.items()}
    else:
        return obj

# =============================================================================
# FILE: app/user_service.py
# =============================================================================

from bson import ObjectId
from datetime import datetime
from typing import Optional
from fastapi import HTTPException
from app.database import get_database
from app.auth import get_password_hash, verify_password
from app.models import UserCreate

async def create_user(user_data: UserCreate) -> dict:
    """Create new user"""
    db = get_database()
    users_collection = db["users"]
    
    # Check if user exists
    existing_user = await users_collection.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_dict = {
        "email": user_data.email,
        "hashed_password": get_password_hash(user_data.password),
        "full_name": user_data.full_name,
        "phone": user_data.phone,
        "created_at": datetime.utcnow()
    }
    
    result = await users_collection.insert_one(user_dict)
    user_dict["_id"] = result.inserted_id
    
    return user_dict

async def authenticate_user(email: str, password: str) -> Optional[dict]:
    """Authenticate user"""
    db = get_database()
    users_collection = db["users"]
    
    user = await users_collection.find_one({"email": email})
    if not user:
        return None
    
    if not verify_password(password, user["hashed_password"]):
        return None
    
    return user

async def get_user_by_id(user_id: str) -> Optional[dict]:
    """Get user by ID"""
    db = get_database()
    users_collection = db["users"]
    
    user = await users_collection.find_one({"_id": ObjectId(user_id)})
    return user


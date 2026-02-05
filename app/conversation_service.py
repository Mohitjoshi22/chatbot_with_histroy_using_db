# =============================================================================
# FILE: app/conversation_service.py
# =============================================================================

from typing import List, Optional
from bson import ObjectId
from datetime import datetime
from app.database import get_database

async def create_conversation(user_id: str, name: str = "New Conversation") -> dict:
    """Create new conversation"""
    db = get_database()
    conversations_collection = db["conversations"]
    
    conversation = {
        "user_id": user_id,
        "name": name,
        "pdf_count": 0,
        "message_count": 0,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    result = await conversations_collection.insert_one(conversation)
    conversation["_id"] = result.inserted_id
    
    return conversation

async def get_user_conversations(user_id: str) -> List[dict]:
    """Get all conversations for a user"""
    db = get_database()
    conversations_collection = db["conversations"]
    
    cursor = conversations_collection.find({"user_id": user_id}).sort("updated_at", -1)
    conversations = await cursor.to_list(length=100)
    
    return conversations

async def get_conversation(conversation_id: str, user_id: str) -> Optional[dict]:
    """Get conversation by ID"""
    db = get_database()
    conversations_collection = db["conversations"]
    
    conversation = await conversations_collection.find_one({
        "_id": ObjectId(conversation_id),
        "user_id": user_id
    })
    
    return conversation

async def update_conversation_metadata(conversation_id: str):
    """Update conversation metadata"""
    db = get_database()
    conversations_collection = db["conversations"]
    
    # Count PDFs
    pdfs_collection = db["pdfs"]
    pdf_count = await pdfs_collection.count_documents({"conversation_id": conversation_id})
    
    # Count messages
    chats_collection = db["chats"]
    message_count = await chats_collection.count_documents({"conversation_id": conversation_id})
    
    await conversations_collection.update_one(
        {"_id": ObjectId(conversation_id)},
        {
            "$set": {
                "pdf_count": pdf_count,
                "message_count": message_count,
                "updated_at": datetime.utcnow()
            }
        }
    )

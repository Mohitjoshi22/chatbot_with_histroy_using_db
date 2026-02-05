# =============================================================================
# FILE: app/chat_service.py
# =============================================================================

from typing import Dict, List
from datetime import datetime
from app.database import get_database
from app.conversation_service import update_conversation_metadata
from app.llm_service import generate_summary
from app.config import MAX_CHAT_MESSAGES, SUMMARY_THRESHOLD

async def save_chat_message(
    conversation_id: str,
    user_id: str,
    question: str,
    answer: str
) -> dict:
    """Save chat message to database"""
    db = get_database()
    chats_collection = db["chats"]
    
    message = {
        "conversation_id": conversation_id,
        "user_id": user_id,
        "question": question,
        "answer": answer,
        "created_at": datetime.utcnow()
    }
    
    result = await chats_collection.insert_one(message)
    message["_id"] = result.inserted_id
    
    # Update conversation metadata
    await update_conversation_metadata(conversation_id)
    
    # Handle chat history and summarization
    await manage_chat_history(conversation_id)
    
    return message

async def get_chat_history(conversation_id: str) -> Dict:
    """Get chat history with summary"""
    db = get_database()
    chats_collection = db["chats"]
    summaries_collection = db["summaries"]
    
    # Get latest summary
    summary_doc = await summaries_collection.find_one(
        {"conversation_id": conversation_id},
        sort=[("created_at", -1)]
    )
    
    summary = summary_doc["summary"] if summary_doc else None
    
    # Get recent messages
    cursor = chats_collection.find({"conversation_id": conversation_id}).sort("created_at", -1).limit(MAX_CHAT_MESSAGES)
    messages = await cursor.to_list(length=MAX_CHAT_MESSAGES)
    messages.reverse()  # Show oldest first
    
    total_messages = await chats_collection.count_documents({"conversation_id": conversation_id})
    
    return {
        "messages": messages,
        "summary": summary,
        "total_messages": total_messages
    }

async def manage_chat_history(conversation_id: str):
    """Manage chat history - create summaries when needed"""
    db = get_database()
    chats_collection = db["chats"]
    summaries_collection = db["summaries"]
    
    # Count total messages
    total_messages = await chats_collection.count_documents({"conversation_id": conversation_id})
    
    # If we have more than MAX_CHAT_MESSAGES
    if total_messages > MAX_CHAT_MESSAGES:
        # Get oldest messages to summarize
        messages_to_summarize_count = SUMMARY_THRESHOLD
        
        cursor = chats_collection.find({"conversation_id": conversation_id}).sort("created_at", 1).limit(messages_to_summarize_count)
        messages_to_summarize = await cursor.to_list(length=messages_to_summarize_count)
        
        if messages_to_summarize:
            # Get existing summary
            existing_summary_doc = await summaries_collection.find_one(
                {"conversation_id": conversation_id},
                sort=[("created_at", -1)]
            )
            
            existing_summary = existing_summary_doc["summary"] if existing_summary_doc else ""
            
            # Prepare messages for summarization
            messages_data = [
                {"question": msg["question"], "answer": msg["answer"]}
                for msg in messages_to_summarize
            ]
            
            # Generate new summary
            new_summary = await generate_summary(messages_data)
            
            # Combine with existing summary
            if existing_summary:
                combined_summary = f"{existing_summary}\n\n[Additional context:] {new_summary}"
            else:
                combined_summary = new_summary
            
            # Save new summary
            await summaries_collection.insert_one({
                "conversation_id": conversation_id,
                "summary": combined_summary,
                "created_at": datetime.utcnow()
            })
            
            # Delete summarized messages
            message_ids = [msg["_id"] for msg in messages_to_summarize]
            await chats_collection.delete_many({"_id": {"$in": message_ids}})


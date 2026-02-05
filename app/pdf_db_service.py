# =============================================================================
# FILE: app/pdf_db_service.py
# =============================================================================

from typing import List
from datetime import datetime
from app.database import get_database
from app.conversation_service import update_conversation_metadata

async def save_pdf_metadata(conversation_id: str, pdf_name: str, pdf_url: str) -> dict:
    """Save PDF metadata to database"""
    db = get_database()
    pdfs_collection = db["pdfs"]
    
    pdf_data = {
        "conversation_id": conversation_id,
        "pdf_name": pdf_name,
        "pdf_url": pdf_url,
        "uploaded_at": datetime.utcnow()
    }
    
    result = await pdfs_collection.insert_one(pdf_data)
    pdf_data["_id"] = result.inserted_id
    
    # Update conversation metadata
    await update_conversation_metadata(conversation_id)
    
    return pdf_data

async def get_conversation_pdfs(conversation_id: str) -> List[dict]:
    """Get all PDFs for a conversation"""
    db = get_database()
    pdfs_collection = db["pdfs"]
    
    cursor = pdfs_collection.find({"conversation_id": conversation_id})
    pdfs = await cursor.to_list(length=100)
    
    return pdfs

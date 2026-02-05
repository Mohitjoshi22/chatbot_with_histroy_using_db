# =============================================================================
# FILE: app/main.py
# =============================================================================

from fastapi import FastAPI, File, UploadFile, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import List

from app.database import connect_to_mongo, close_mongo_connection
from app.models import (
    UserCreate, UserLogin, UserResponse, Token,
    ConversationCreate, ConversationResponse,
    PDFResponse, MessageCreate, MessageResponse, ChatHistoryResponse
)
from app.auth import create_access_token, get_current_user
from app.user_service import create_user, authenticate_user, get_user_by_id
from app.conversation_service import (
    create_conversation, get_user_conversations, get_conversation
)
from app.pdf_service import validate_pdf_size
from app.cloudinary_service import upload_pdf_to_cloudinary
from app.pdf_db_service import save_pdf_metadata, get_conversation_pdfs
from app.rag_service import answer_question
from app.chat_service import get_chat_history
from app.database import get_database

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    yield
    # Shutdown
    await close_mongo_connection()

app = FastAPI(title="RAG Chatbot API", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# AUTH ENDPOINTS
# =============================================================================

@app.post("/api/auth/signup", response_model=Token)
async def signup(user_data: UserCreate):
    """Sign up new user"""
    try:
        user = await create_user(user_data)
        
        # Create access token
        access_token = create_access_token(data={"sub": str(user["_id"])})
        
        # Prepare user response
        user_response = UserResponse(
            user_id=str(user["_id"]),
            email=user["email"],
            full_name=user["full_name"],
            phone=user.get("phone"),
            created_at=user["created_at"]
        )
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            user=user_response
        )
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/login", response_model=Token)
async def login(user_data: UserLogin):
    """Login user"""
    user = await authenticate_user(user_data.email, user_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": str(user["_id"])})
    
    # Prepare user response
    user_response = UserResponse(
        user_id=str(user["_id"]),
        email=user["email"],
        full_name=user["full_name"],
        phone=user.get("phone"),
        created_at=user["created_at"]
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=user_response
    )

@app.get("/api/auth/me", response_model=UserResponse)
async def get_current_user_info(user_id: str = Depends(get_current_user)):
    """Get current user info"""
    user = await get_user_by_id(user_id)
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserResponse(
        user_id=str(user["_id"]),
        email=user["email"],
        full_name=user["full_name"],
        phone=user.get("phone"),
        created_at=user["created_at"]
    )

# =============================================================================
# CONVERSATION ENDPOINTS
# =============================================================================

@app.post("/api/conversations", response_model=ConversationResponse)
async def create_new_conversation(
    
    conversation_data: ConversationCreate,
    user_id: str = Depends(get_current_user)
):
    """Create new conversation"""
    conversation = await create_conversation(user_id, conversation_data.name)
    
    return ConversationResponse(
        conversation_id=str(conversation["_id"]),
        user_id=conversation["user_id"],
        name=conversation["name"],
        pdf_count=conversation["pdf_count"],
        message_count=conversation["message_count"],
        created_at=conversation["created_at"],
        updated_at=conversation["updated_at"]
    )

@app.get("/api/conversations", response_model=List[ConversationResponse])
async def list_conversations(user_id: str = Depends(get_current_user)):
    """Get all conversations for current user"""
    conversations = await get_user_conversations(user_id)
    
    return [
        ConversationResponse(
            conversation_id=str(conv["_id"]),
            user_id=conv["user_id"],
            name=conv["name"],
            pdf_count=conv["pdf_count"],
            message_count=conv["message_count"],
            created_at=conv["created_at"],
            updated_at=conv["updated_at"]
        )
        for conv in conversations
    ]

@app.get("/api/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation_details(
    conversation_id: str,
    user_id: str = Depends(get_current_user)
):
    """Get conversation details"""
    conversation = await get_conversation(conversation_id, user_id)
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return ConversationResponse(
        conversation_id=str(conversation["_id"]),
        user_id=conversation["user_id"],
        name=conversation["name"],
        pdf_count=conversation["pdf_count"],
        message_count=conversation["message_count"],
        created_at=conversation["created_at"],
        updated_at=conversation["updated_at"]
    )


# =============================================================================
# PDF ENDPOINTS
# =============================================================================

@app.post("/api/conversations/{conversation_id}/pdfs")
async def upload_pdfs(
    conversation_id: str,
    files: List[UploadFile] = File(...),
    user_id: str = Depends(get_current_user)
):
    """Upload PDFs to conversation"""
    
    # Verify conversation belongs to user
    conversation = await get_conversation(conversation_id, user_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Read all files
    pdf_bytes_list = []
    filenames = []
    
    for file in files:
        content = await file.read()
        pdf_bytes_list.append(content)
        filenames.append(file.filename)
    
    # Validate size
    try:
        validate_pdf_size(pdf_bytes_list)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Upload to Cloudinary and save metadata
    uploaded_pdfs = []
    
    for pdf_bytes, filename in zip(pdf_bytes_list, filenames):
        try:
            # Upload to Cloudinary
            pdf_url = await upload_pdf_to_cloudinary(pdf_bytes, filename)
            
            # Save metadata to database
            pdf_data = await save_pdf_metadata(conversation_id, filename, pdf_url)
            
            uploaded_pdfs.append(PDFResponse(
                pdf_id=str(pdf_data["_id"]),
                conversation_id=conversation_id,
                pdf_name=pdf_data["pdf_name"],
                pdf_url=pdf_data["pdf_url"],
                uploaded_at=pdf_data["uploaded_at"]
            ))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to upload {filename}: {str(e)}")
    
    return {
        "message": f"Successfully uploaded {len(uploaded_pdfs)} PDF(s)",
        "pdfs": uploaded_pdfs
    }

@app.get("/api/conversations/{conversation_id}/pdfs", response_model=List[PDFResponse])
async def get_pdfs(
    conversation_id: str,
    user_id: str = Depends(get_current_user)
):
    """Get all PDFs in a conversation"""
    
    # Verify conversation belongs to user
    conversation = await get_conversation(conversation_id, user_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    pdfs = await get_conversation_pdfs(conversation_id)
    
    return [
        PDFResponse(
            pdf_id=str(pdf["_id"]),
            conversation_id=pdf["conversation_id"],
            pdf_name=pdf["pdf_name"],
            pdf_url=pdf["pdf_url"],
            uploaded_at=pdf["uploaded_at"]
        )
        for pdf in pdfs
    ]


# =============================================================================
# CHAT ENDPOINTS
# =============================================================================

@app.post("/api/conversations/{conversation_id}/ask", response_model=MessageResponse)
async def ask_question(
    conversation_id: str,
    message_data: MessageCreate,
    user_id: str = Depends(get_current_user)
):
    """Ask a question in a conversation"""
    
    # Verify conversation belongs to user
    conversation = await get_conversation(conversation_id, user_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Check if PDFs exist
    pdfs = await get_conversation_pdfs(conversation_id)
    if not pdfs:
        raise HTTPException(status_code=400, detail="Please upload PDFs first")
    
    try:
        # Get answer using RAG
        answer = await answer_question(conversation_id, user_id, message_data.question)
        
        # Get the saved message
        db = get_database()
        chats_collection = db["chats"]
        message = await chats_collection.find_one(
            {"conversation_id": conversation_id, "question": message_data.question},
            sort=[("created_at", -1)]
        )
        
        return MessageResponse(
            message_id=str(message["_id"]),
            conversation_id=message["conversation_id"],
            user_id=message["user_id"],
            question=message["question"],
            answer=message["answer"],
            created_at=message["created_at"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/conversations/{conversation_id}/history", response_model=ChatHistoryResponse)
async def get_conversation_history(
    conversation_id: str,
    user_id: str = Depends(get_current_user)
):
    """Get chat history for a conversation"""
    
    # Verify conversation belongs to user
    conversation = await get_conversation(conversation_id, user_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    chat_data = await get_chat_history(conversation_id)
    
    messages = [
        MessageResponse(
            message_id=str(msg["_id"]),
            conversation_id=msg["conversation_id"],
            user_id=msg["user_id"],
            question=msg["question"],
            answer=msg["answer"],
            created_at=msg["created_at"]
        )
        for msg in chat_data["messages"]
    ]
    
    return ChatHistoryResponse(
        messages=messages,
        summary=chat_data["summary"],
        total_messages=chat_data["total_messages"]
    )


# =============================================================================
# HEALTH CHECK
# =============================================================================

@app.get("/")
async def root():
    """Health check"""
    return {
        "status": "healthy",
        "message": "RAG Chatbot API is running",
        "version": "1.0.0"
    }


# =============================================================================
# RUN APPLICATION
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
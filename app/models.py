from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from bson import ObjectId

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")

# User Models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    phone: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    user_id: str
    email: str
    full_name: str
    phone: Optional[str]
    created_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

# Conversation Models
class ConversationCreate(BaseModel):
    name: str = "New Conversation"

class ConversationResponse(BaseModel):
    conversation_id: str
    user_id: str
    name: str
    pdf_count: int
    message_count: int
    created_at: datetime
    updated_at: datetime

# PDF Models
class PDFResponse(BaseModel):
    pdf_id: str
    conversation_id: str
    pdf_name: str
    pdf_url: str
    uploaded_at: datetime

# Chat Models
class MessageCreate(BaseModel):
    question: str

class MessageResponse(BaseModel):
    message_id: str
    conversation_id: str
    user_id: str
    question: str
    answer: str
    created_at: datetime

class ChatHistoryResponse(BaseModel):
    messages: List[MessageResponse]
    summary: Optional[str]
    total_messages: int


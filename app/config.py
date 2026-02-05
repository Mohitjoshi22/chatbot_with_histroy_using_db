import os
from dotenv import load_dotenv

load_dotenv()

# ===== API KEYS =====
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# ===== MongoDB =====
MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME", "rag_chatbot")

# ===== Cloudinary =====
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME")
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY")
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET")

# ===== JWT =====
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# ===== PDF & RAG Settings =====
MAX_TOTAL_PDF_SIZE_MB = int(os.getenv("MAX_TOTAL_PDF_SIZE_MB", "10"))
MAX_TOTAL_PDF_SIZE_BYTES = MAX_TOTAL_PDF_SIZE_MB * 1024 * 1024

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "600"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "65"))
TOP_K = int(os.getenv("TOP_K", "4"))

DEFAULT_MAX_TOKENS = int(os.getenv("DEFAULT_MAX_TOKENS", "500"))
MAX_ALLOWED_TOKENS = int(os.getenv("MAX_ALLOWED_TOKENS", "500"))
TOKEN_TO_WORD_RATIO = float(os.getenv("TOKEN_TO_WORD_RATIO", "1.5"))

# ===== Chat Memory Settings =====
MAX_CHAT_MESSAGES = int(os.getenv("MAX_CHAT_MESSAGES", "10"))
SUMMARY_THRESHOLD = int(os.getenv("SUMMARY_THRESHOLD", "5"))

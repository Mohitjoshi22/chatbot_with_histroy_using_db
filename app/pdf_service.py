# =============================================================================
# FILE: app/pdf_service.py
# =============================================================================

import io
from pypdf import PdfReader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from typing import List
from app.config import MAX_TOTAL_PDF_SIZE_BYTES, CHUNK_SIZE, CHUNK_OVERLAP

# Initialize embeddings
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

def validate_pdf_size(files_bytes: List[bytes]):
    """Validate total PDF size"""
    total_size = sum(len(f) for f in files_bytes)
    if total_size > MAX_TOTAL_PDF_SIZE_BYTES:
        raise ValueError(f"Total PDF size exceeds limit")

def extract_text_from_pdf(file_bytes: bytes) -> List[Document]:
    """Extract text from PDF"""
    documents = []
    pdf_file = io.BytesIO(file_bytes)
    pdf_reader = PdfReader(pdf_file)
    
    for page_num, page in enumerate(pdf_reader.pages):
        text = page.extract_text()
        if text.strip():
            doc = Document(
                page_content=text,
                metadata={"page": page_num + 1}
            )
            documents.append(doc)
    
    return documents

def chunk_documents(documents: List[Document]) -> List[Document]:
    """Chunk documents"""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )
    return splitter.split_documents(documents)

def create_vector_store(chunks: List[Document]) -> FAISS:
    """Create FAISS vector store"""
    return FAISS.from_documents(chunks, embeddings)


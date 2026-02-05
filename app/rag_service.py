# =============================================================================
# FILE: app/rag_service.py
# =============================================================================

import httpx
from langchain_community.vectorstores import FAISS
from app.pdf_db_service import get_conversation_pdfs
from app.pdf_service import extract_text_from_pdf, chunk_documents, create_vector_store
from app.llm_service import generate_answer
from app.chat_service import save_chat_message, get_chat_history
from app.config import TOP_K

async def download_pdf_from_url(url: str) -> bytes:
    """Download PDF from URL"""
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.content

async def process_conversation_pdfs(conversation_id: str) -> FAISS:
    """Process all PDFs in a conversation and create vector store"""
    # Get all PDFs for this conversation
    pdfs = await get_conversation_pdfs(conversation_id)
    
    if not pdfs:
        raise ValueError("No PDFs found for this conversation")
    
    all_chunks = []
    
    for pdf in pdfs:
        # Download PDF
        pdf_bytes = await download_pdf_from_url(pdf["pdf_url"])
        
        # Extract text
        documents = extract_text_from_pdf(pdf_bytes)
        
        # Chunk documents
        chunks = chunk_documents(documents)
        all_chunks.extend(chunks)
    
    # Create vector store
    vector_store = create_vector_store(all_chunks)
    
    return vector_store

async def answer_question(conversation_id: str, user_id: str, question: str) -> str:
    """Answer question using RAG"""
    
    # Get vector store for conversation
    vector_store = await process_conversation_pdfs(conversation_id)
    
    # Search for relevant documents
    docs = vector_store.similarity_search(question, k=TOP_K)
    
    if not docs:
        answer = "I don't know. This question is outside the provided PDF."
        await save_chat_message(conversation_id, user_id, question, answer)
        return answer
    
    # Create context from documents
    context = "\n\n".join(doc.page_content for doc in docs)
    
    # Get chat history summary
    chat_data = await get_chat_history(conversation_id)
    summary = chat_data.get("summary")
    
    # Generate answer
    answer = await generate_answer(context, question, summary)
    
    # Save to database
    await save_chat_message(conversation_id, user_id, question, answer)
    
    return answer


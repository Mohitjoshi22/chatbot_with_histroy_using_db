# =============================================================================
# FILE: app/llm_service.py
# =============================================================================

from typing import Optional, List
from langchain_groq import ChatGroq
from app.config import GROQ_API_KEY

# Initialize LLM
llm = ChatGroq(
    groq_api_key=GROQ_API_KEY,
    model_name="openai/gpt-oss-20b"
)

async def generate_answer(context: str, question: str, chat_summary: Optional[str] = None) -> str:
    """Generate answer using LLM"""
    
    summary_context = ""
    if chat_summary:
        summary_context = f"""
CONVERSATION SUMMARY:
{chat_summary}

---
"""

    prompt = f"""
You are a helpful document-based assistant with conversation memory.

{summary_context}

STRICT RULES:
1. Answer ONLY using the provided PDF content below.
2. You can reference the conversation summary if relevant.
3. If the answer is NOT in the PDF, say exactly: "I don't know. This question is outside the provided PDF."
4. Do NOT use external knowledge beyond the PDF.
5. Keep answers concise and accurate.

PDF CONTENT:
{context}

CURRENT QUESTION:
{question}

ANSWER:
"""

    response = llm.invoke(prompt)
    return response.content.strip()

async def generate_summary(messages: List[dict]) -> str:
    """Generate summary of conversation"""
    
    conversation_text = "\n".join([
        f"User: {msg['question']}\nAssistant: {msg['answer']}"
        for msg in messages
    ])
    
    prompt = f"""
Summarize the following conversation concisely. Focus on key topics discussed and important information exchanged.

CONVERSATION:
{conversation_text}

SUMMARY (2-3 sentences):
"""
    
    response = llm.invoke(prompt)
    return response.content.strip()


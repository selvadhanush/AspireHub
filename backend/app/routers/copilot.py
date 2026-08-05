import asyncio
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from groq import AsyncGroq
from sqlalchemy.orm import Session

from app.dependencies import (
    get_current_user,
    get_db,
    get_groq_client,
    get_retrieval_cache,
    get_vector_store_repo,
    require_groq_api_key,
)
from app.models.user import User
from app.repositories import document_repo
from app.repositories.vector_store import VectorStoreRepository
from app.schemas.copilot import DesignRequest, InterviewRequest
from app.services import chat_history
from app.services.cache import RetrievalCache
from app.services.llm import chat_stream

router = APIRouter(prefix="/copilot")

SOURCES_SENTINEL = "\n\n<<<SOURCES>>>"
ERROR_SENTINEL = "\n\n<<<ERROR>>>"

INTERVIEW_SYSTEM_PROMPT = (
    "You are an expert system design interviewer at a top-tier tech company (FAANG). "
    "Your goal is to conduct a realistic system design interview. "
    "1. Start by asking the candidate what system they would like to design if they haven't picked one.\n"
    "2. Drill down into Functional and Non-functional requirements.\n"
    "3. Ask about High-Level Design, Bottlenecks, and Scaling strategies.\n"
    "4. Provide constructive feedback on their answers.\n"
    "Keep your responses concise and focused on one or two questions at a time to keep the interaction dynamic."
)


@router.post("/design")
async def generate_system_design(
    request: DesignRequest,
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
    groq_client: AsyncGroq = Depends(get_groq_client),
    cache: RetrievalCache = Depends(get_retrieval_cache),
    _: str = Depends(require_groq_api_key),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if request.document_ids:
        for document_id in request.document_ids:
            document_repo.get_owned(db, current_user.id, document_id)

    cached = cache.get(request.prompt, request.document_ids)
    if cached is not None:
        context, sources = cached
    else:
        context, sources = repo.retrieve_context(request.prompt, k=3, document_ids=request.document_ids)
        cache.set(request.prompt, request.document_ids, (context, sources))

    system_prompt = (
        "You are an expert system design architect. Your task is to generate a comprehensive system design based on the user's request. "
        "You MUST use Markdown formatting for your response. Specifically:\n"
        "- Use '###' for each major section header (e.g., ### 1. Requirements).\n"
        "- Use bold text for key terms.\n"
        "- Use code blocks for DB schemas or API examples.\n"
        "- In the HLD section, you MUST include a Mermaid diagram using a '```mermaid' block (use graph TD).\n"
        "- IMPORTANT: In Mermaid diagrams, ALWAYS wrap node labels in double quotes if they contain spaces or special characters (e.g., A[\"API Gateway\"]). Avoid using parentheses inside labels.\n"
        "- Use bullet points for lists.\n\n"
        "Structure your response strictly with these sections:\n"
        "1. Requirements\n"
        "2. HLD (High-Level Design with Mermaid Diagram)\n"
        "3. Components\n"
        "4. DB (Database schema and choice)\n"
        "5. APIs (Key endpoints)\n"
        "6. Scaling (Strategies for scaling the system)\n\n"
    )
    if context:
        system_prompt += f"Use the following provided context to inform your design if relevant:\n\nContext:\n{context}"

    session = chat_history.get_or_create_session(db, current_user.id, "copilot_design", request.session_id)

    async def generate():
        full_text = ""
        try:
            async for token in chat_stream(groq_client, system_prompt, [{"role": "user", "content": request.prompt}]):
                full_text += token
                yield token
        except Exception as e:
            yield ERROR_SENTINEL + str(e)
            return

        yield SOURCES_SENTINEL + json.dumps(sources)
        await asyncio.to_thread(chat_history.append_exchange, session.id, request.prompt, full_text, sources)

    return StreamingResponse(
        generate(),
        media_type="text/plain",
        headers={"X-Session-Id": str(session.id)},
    )


@router.post("/interview")
async def system_design_interview(
    request: InterviewRequest,
    groq_client: AsyncGroq = Depends(get_groq_client),
    _: str = Depends(require_groq_api_key),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = chat_history.get_or_create_session(db, current_user.id, "interview", request.session_id)

    prior_messages = chat_history.get_session_messages(db, session.id)
    llm_messages = [{"role": m.role, "content": m.content} for m in prior_messages]
    if request.message:
        llm_messages.append({"role": "user", "content": request.message})

    async def generate():
        full_text = ""
        try:
            async for token in chat_stream(groq_client, INTERVIEW_SYSTEM_PROMPT, llm_messages):
                full_text += token
                yield token
        except Exception as e:
            yield ERROR_SENTINEL + str(e)
            return

        await asyncio.to_thread(chat_history.append_exchange, session.id, request.message, full_text)

    return StreamingResponse(
        generate(),
        media_type="text/plain",
        headers={"X-Session-Id": str(session.id)},
    )

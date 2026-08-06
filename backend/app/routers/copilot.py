import asyncio
import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from groq import AsyncGroq
from sqlalchemy.orm import Session

from app import config
from app.dependencies import (
    get_current_user,
    get_db,
    get_groq_client,
    get_retrieval_cache,
    get_vector_store_repo,
    require_groq_api_key,
)
from app.models.user import User
from app.rate_limit import limiter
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
@limiter.limit(config.RATE_LIMIT_LLM)
async def generate_system_design(
    request: Request,
    payload: DesignRequest,
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
    groq_client: AsyncGroq = Depends(get_groq_client),
    cache: RetrievalCache = Depends(get_retrieval_cache),
    _: str = Depends(require_groq_api_key),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.document_ids:
        for document_id in payload.document_ids:
            document_repo.get_owned(db, current_user.id, document_id)

    cached = cache.get(payload.prompt, payload.document_ids)
    if cached is not None:
        context, sources = cached
    else:
        context, sources = repo.retrieve_context(payload.prompt, k=3, document_ids=payload.document_ids)
        cache.set(payload.prompt, payload.document_ids, (context, sources))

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

    session = chat_history.get_or_create_session(db, current_user.id, "copilot_design", payload.session_id)

    async def generate():
        full_text = ""
        try:
            async for token in chat_stream(groq_client, system_prompt, [{"role": "user", "content": payload.prompt}]):
                full_text += token
                yield token
        except Exception as e:
            yield ERROR_SENTINEL + str(e)
            return

        yield SOURCES_SENTINEL + json.dumps(sources)
        await asyncio.to_thread(chat_history.append_exchange, session.id, payload.prompt, full_text, sources)

    return StreamingResponse(
        generate(),
        media_type="text/plain",
        headers={"X-Session-Id": str(session.id)},
    )


@router.post("/interview")
@limiter.limit(config.RATE_LIMIT_LLM)
async def system_design_interview(
    request: Request,
    payload: InterviewRequest,
    groq_client: AsyncGroq = Depends(get_groq_client),
    _: str = Depends(require_groq_api_key),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = chat_history.get_or_create_session(db, current_user.id, "interview", payload.session_id)

    # The DB keeps the full transcript regardless; only the LLM's context
    # window is capped, to the most recent MAX_INTERVIEW_HISTORY messages.
    # Guarded explicitly because a bare `[-0:]` slice (MAX_INTERVIEW_HISTORY=0,
    # meaning "no prior context") is a Python no-op that returns everything.
    history_limit = config.MAX_INTERVIEW_HISTORY
    all_prior_messages = chat_history.get_session_messages(db, session.id)
    prior_messages = all_prior_messages[-history_limit:] if history_limit > 0 else []
    llm_messages = [{"role": m.role, "content": m.content} for m in prior_messages]
    if payload.message:
        llm_messages.append({"role": "user", "content": payload.message})

    async def generate():
        full_text = ""
        try:
            async for token in chat_stream(groq_client, INTERVIEW_SYSTEM_PROMPT, llm_messages):
                full_text += token
                yield token
        except Exception as e:
            yield ERROR_SENTINEL + str(e)
            return

        await asyncio.to_thread(chat_history.append_exchange, session.id, payload.message, full_text)

    return StreamingResponse(
        generate(),
        media_type="text/plain",
        headers={"X-Session-Id": str(session.id)},
    )

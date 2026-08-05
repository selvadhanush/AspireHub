from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, get_vector_store_repo, require_groq_api_key
from app.exceptions import LLMCallError
from app.models.user import User
from app.repositories import document_repo
from app.repositories.vector_store import VectorStoreRepository
from app.schemas.copilot import DesignRequest, DesignResponse, InterviewRequest, InterviewResponse
from app.services import chat_history
from app.services.llm import chat

router = APIRouter(prefix="/copilot")

INTERVIEW_SYSTEM_PROMPT = (
    "You are an expert system design interviewer at a top-tier tech company (FAANG). "
    "Your goal is to conduct a realistic system design interview. "
    "1. Start by asking the candidate what system they would like to design if they haven't picked one.\n"
    "2. Drill down into Functional and Non-functional requirements.\n"
    "3. Ask about High-Level Design, Bottlenecks, and Scaling strategies.\n"
    "4. Provide constructive feedback on their answers.\n"
    "Keep your responses concise and focused on one or two questions at a time to keep the interaction dynamic."
)


@router.post("/design", response_model=DesignResponse)
async def generate_system_design(
    request: DesignRequest,
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
    _: str = Depends(require_groq_api_key),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if request.document_ids:
        for document_id in request.document_ids:
            document_repo.get_owned(db, current_user.id, document_id)

    context, sources = repo.retrieve_context(request.prompt, k=3, document_ids=request.document_ids)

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

    try:
        content = await chat(system_prompt, [{"role": "user", "content": request.prompt}])
    except Exception as e:
        raise LLMCallError(str(e))

    session = chat_history.get_or_create_session(db, current_user.id, "copilot_design", request.session_id)
    chat_history.append_message(db, session.id, "user", request.prompt)
    chat_history.append_message(db, session.id, "assistant", content, sources=sources)

    return DesignResponse(response=content, sources=sources, session_id=session.id)


@router.post("/interview", response_model=InterviewResponse)
async def system_design_interview(
    request: InterviewRequest,
    _: str = Depends(require_groq_api_key),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = chat_history.get_or_create_session(db, current_user.id, "interview", request.session_id)

    prior_messages = chat_history.get_session_messages(db, session.id)
    llm_messages = [{"role": m.role, "content": m.content} for m in prior_messages]
    if request.message:
        chat_history.append_message(db, session.id, "user", request.message)
        llm_messages.append({"role": "user", "content": request.message})

    try:
        content = await chat(INTERVIEW_SYSTEM_PROMPT, llm_messages)
    except Exception as e:
        raise LLMCallError(str(e))

    chat_history.append_message(db, session.id, "assistant", content)

    return InterviewResponse(response=content, session_id=session.id)

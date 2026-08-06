import json
import uuid
from unittest.mock import patch

from app.repositories import document_repo
from app.services import chat_history
from tests.conftest import fake_chat_stream, split_stream_response

SOURCES_SENTINEL = "\n\n<<<SOURCES>>>"


def test_design_happy_path_200(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    with patch("app.routers.copilot.chat_stream", fake_chat_stream("### 1. Requirements\n...")):
        response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 200
    answer, sources_json = split_stream_response(response.text, SOURCES_SENTINEL)
    assert answer == "### 1. Requirements\n..."
    assert json.loads(sources_json) == []
    assert "X-Session-Id" in response.headers


def test_design_without_auth_returns_401(client, mock_vector_repo):
    response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 401


def test_design_context_found_included_in_prompt(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("retrieved doc content", [])
    captured = {}

    def _stream(client, system_prompt, messages):
        captured["system_prompt"] = system_prompt
        return fake_chat_stream("design doc")(client, system_prompt, messages)

    with patch("app.routers.copilot.chat_stream", _stream):
        client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert "retrieved doc content" in captured["system_prompt"]


def test_design_returns_sources_from_retrieved_chunks(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("context", [{"filename": "sample.pdf", "page_number": 1}])

    with patch("app.routers.copilot.chat_stream", fake_chat_stream("design doc")):
        response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    _, sources_json = split_stream_response(response.text, SOURCES_SENTINEL)
    assert json.loads(sources_json) == [{"filename": "sample.pdf", "page_number": 1}]


def test_design_passes_document_ids_through_to_retrieval(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    doc_id = str(uuid.uuid4())
    document_repo.create(db_session, document_id=doc_id, user_id=override_current_user.id, filename="a.pdf")

    with patch("app.routers.copilot.chat_stream", fake_chat_stream("design doc")):
        client.post("/copilot/design", json={"prompt": "Design a URL shortener", "document_ids": [doc_id]})

    mock_vector_repo.retrieve_context.assert_called_once_with(
        "Design a URL shortener", k=3, document_ids=[doc_id]
    )


def test_design_document_id_not_owned_returns_404(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    response = client.post(
        "/copilot/design", json={"prompt": "Design a URL shortener", "document_ids": [str(uuid.uuid4())]}
    )

    assert response.status_code == 404


def test_design_with_malformed_document_id_returns_422(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    response = client.post(
        "/copilot/design", json={"prompt": "Design a URL shortener", "document_ids": ["not-a-uuid"]}
    )

    assert response.status_code == 422


def test_design_context_empty_still_200(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("", [])
    captured = {}

    def _stream(client, system_prompt, messages):
        captured["system_prompt"] = system_prompt
        return fake_chat_stream("design doc")(client, system_prompt, messages)

    with patch("app.routers.copilot.chat_stream", _stream):
        response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 200
    assert "Context:" not in captured["system_prompt"]


def test_design_missing_api_key_500(client, mock_vector_repo, db_session, override_current_user, override_groq_missing):
    response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 500
    assert "detail" in response.json()


def test_design_missing_prompt_422(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    response = client.post("/copilot/design", json={})

    assert response.status_code == 422


def test_design_repeated_identical_prompt_hits_retrieval_cache(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("context", [])

    with patch("app.routers.copilot.chat_stream", fake_chat_stream("design doc")):
        client.post("/copilot/design", json={"prompt": "Design a URL shortener"})
        client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    mock_vector_repo.retrieve_context.assert_called_once()


def test_interview_happy_path_200(client, db_session, override_current_user, override_groq_ok):
    with patch("app.routers.copilot.chat_stream", fake_chat_stream("Let's design a URL shortener.")):
        response = client.post(
            "/copilot/interview",
            json={"message": "I want to design a URL shortener"},
        )

    assert response.status_code == 200
    assert response.text == "Let's design a URL shortener."
    assert "X-Session-Id" in response.headers


def test_interview_without_auth_returns_401(client):
    response = client.post("/copilot/interview", json={"message": "hi"})

    assert response.status_code == 401


def test_interview_missing_api_key_500(client, db_session, override_current_user, override_groq_missing):
    response = client.post("/copilot/interview", json={"message": "hi"})

    assert response.status_code == 500
    assert "detail" in response.json()


def test_interview_empty_message_starts_session_200(client, db_session, override_current_user, override_groq_ok):
    with patch("app.routers.copilot.chat_stream", fake_chat_stream("What system would you like to design?")):
        response = client.post("/copilot/interview", json={})

    assert response.status_code == 200
    # No user message persisted for an empty opening call, only the reply.
    session_id = int(response.headers["X-Session-Id"])
    messages = chat_history.get_session_messages(db_session, session_id)
    assert [m.role for m in messages] == ["assistant"]


def test_interview_continues_existing_session(client, db_session, override_current_user, override_groq_ok):
    with patch("app.routers.copilot.chat_stream", fake_chat_stream("Tell me about your requirements.")):
        first = client.post("/copilot/interview", json={})
        session_id = int(first.headers["X-Session-Id"])

    captured = {}

    def _stream(client, system_prompt, messages):
        captured["messages"] = messages
        return fake_chat_stream("Good, now think about scaling.")(client, system_prompt, messages)

    with patch("app.routers.copilot.chat_stream", _stream):
        second = client.post(
            "/copilot/interview", json={"session_id": session_id, "message": "A URL shortener."}
        )

    assert int(second.headers["X-Session-Id"]) == session_id
    messages = chat_history.get_session_messages(db_session, session_id)
    assert [m.role for m in messages] == ["assistant", "user", "assistant"]
    # The second call's prompt to the LLM includes the full prior history.
    assert captured["messages"][0]["content"] == "Tell me about your requirements."

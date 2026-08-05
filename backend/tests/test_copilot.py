from unittest.mock import AsyncMock, patch

from app.repositories import document_repo
from app.services import chat_history


def test_design_happy_path_200(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "### 1. Requirements\n..."
        response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 200
    body = response.json()
    assert body["response"] == "### 1. Requirements\n..."
    assert body["sources"] == []
    assert body["session_id"]


def test_design_without_auth_returns_401(client, mock_vector_repo):
    response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 401


def test_design_context_found_included_in_prompt(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("retrieved doc content", [])

    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "design doc"
        client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    system_prompt = mock_chat.await_args.args[0]
    assert "retrieved doc content" in system_prompt


def test_design_returns_sources_from_retrieved_chunks(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("context", [{"filename": "sample.pdf", "page_number": 1}])

    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "design doc"
        response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.json()["sources"] == [{"filename": "sample.pdf", "page_number": 1}]


def test_design_passes_document_ids_through_to_retrieval(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    document_repo.create(db_session, document_id="doc-1", user_id=override_current_user.id, filename="a.pdf")

    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "design doc"
        client.post("/copilot/design", json={"prompt": "Design a URL shortener", "document_ids": ["doc-1"]})

    mock_vector_repo.retrieve_context.assert_called_once_with(
        "Design a URL shortener", k=3, document_ids=["doc-1"]
    )


def test_design_document_id_not_owned_returns_404(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    response = client.post(
        "/copilot/design", json={"prompt": "Design a URL shortener", "document_ids": ["not-mine"]}
    )

    assert response.status_code == 404


def test_design_context_empty_still_200(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("", [])

    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "design doc"
        response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 200
    system_prompt = mock_chat.await_args.args[0]
    assert "Context:" not in system_prompt


def test_design_missing_api_key_500(client, mock_vector_repo, db_session, override_current_user, override_groq_missing):
    response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 500
    assert "detail" in response.json()


def test_design_missing_prompt_422(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    response = client.post("/copilot/design", json={})

    assert response.status_code == 422


def test_interview_happy_path_200(client, db_session, override_current_user, override_groq_ok):
    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "Let's design a URL shortener."
        response = client.post(
            "/copilot/interview",
            json={"message": "I want to design a URL shortener"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["response"] == "Let's design a URL shortener."
    assert body["session_id"]
    mock_chat.assert_awaited_once()


def test_interview_without_auth_returns_401(client):
    response = client.post("/copilot/interview", json={"message": "hi"})

    assert response.status_code == 401


def test_interview_missing_api_key_500(client, db_session, override_current_user, override_groq_missing):
    response = client.post("/copilot/interview", json={"message": "hi"})

    assert response.status_code == 500
    assert "detail" in response.json()


def test_interview_empty_message_starts_session_200(client, db_session, override_current_user, override_groq_ok):
    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "What system would you like to design?"
        response = client.post("/copilot/interview", json={})

    assert response.status_code == 200
    mock_chat.assert_awaited_once()
    # No user message persisted for an empty opening call, only the reply.
    messages = chat_history.get_session_messages(db_session, response.json()["session_id"])
    assert [m.role for m in messages] == ["assistant"]


def test_interview_continues_existing_session(client, db_session, override_current_user, override_groq_ok):
    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "Tell me about your requirements."
        first = client.post("/copilot/interview", json={})
        session_id = first.json()["session_id"]

        mock_chat.return_value = "Good, now think about scaling."
        second = client.post(
            "/copilot/interview", json={"session_id": session_id, "message": "A URL shortener."}
        )

    assert second.json()["session_id"] == session_id
    messages = chat_history.get_session_messages(db_session, session_id)
    assert [m.role for m in messages] == ["assistant", "user", "assistant"]
    # The second call's prompt to the LLM includes the full prior history.
    llm_messages = mock_chat.await_args_list[1].args[1]
    assert llm_messages[0]["content"] == "Tell me about your requirements."

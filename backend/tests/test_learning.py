from unittest.mock import AsyncMock, patch

from app.repositories import document_repo


def test_upload_valid_pdf_returns_chunks_created(client, mock_vector_repo, db_session, override_current_user, sample_pdf_bytes):
    response = client.post(
        "/upload",
        files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "sample.pdf"
    assert body["chunks_created"] > 0
    assert body["document_id"]
    mock_vector_repo.add_documents.assert_called_once()
    chunks, metadatas = mock_vector_repo.add_documents.call_args.args
    assert len(chunks) == len(metadatas) == body["chunks_created"]
    assert all(m["document_id"] == body["document_id"] for m in metadatas)
    assert all(m["filename"] == "sample.pdf" for m in metadatas)
    assert all(m["page_number"] == 1 for m in metadatas)


def test_upload_without_auth_returns_401(client, mock_vector_repo, sample_pdf_bytes):
    response = client.post(
        "/upload",
        files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 401


def test_upload_records_document_ownership(client, mock_vector_repo, db_session, override_current_user, sample_pdf_bytes):
    response = client.post(
        "/upload",
        files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")},
    )

    document_id = response.json()["document_id"]
    owned = document_repo.get_owned(db_session, override_current_user.id, document_id)
    assert owned.filename == "sample.pdf"


def test_list_documents_scoped_to_current_user(client, mock_vector_repo, db_session, override_current_user):
    document_repo.create(db_session, document_id="doc-1", user_id=override_current_user.id, filename="mine.pdf")

    response = client.get("/documents")

    assert response.status_code == 200
    assert response.json() == [{"document_id": "doc-1", "filename": "mine.pdf"}]


def test_list_documents_without_auth_returns_401(client, mock_vector_repo):
    response = client.get("/documents")

    assert response.status_code == 401


def test_upload_rejects_non_pdf_extension(client, mock_vector_repo, db_session, override_current_user, sample_pdf_bytes):
    response = client.post(
        "/upload",
        files={"file": ("sample.txt", sample_pdf_bytes, "text/plain")},
    )

    assert response.status_code == 400
    mock_vector_repo.add_documents.assert_not_called()


def test_upload_no_extractable_text_returns_400(client, mock_vector_repo, db_session, override_current_user, empty_text_pdf_bytes):
    response = client.post(
        "/upload",
        files={"file": ("blank.pdf", empty_text_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 400
    mock_vector_repo.add_documents.assert_not_called()


def test_upload_chroma_failure_returns_500(client, mock_vector_repo, db_session, override_current_user, sample_pdf_bytes):
    mock_vector_repo.add_documents.side_effect = Exception("boom")

    response = client.post(
        "/upload",
        files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 500
    assert "detail" in response.json()


def test_ask_returns_answer_with_context(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("some retrieved context", [])

    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "The answer, grounded in context."
        response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 200
    body = response.json()
    assert body["response"] == "The answer, grounded in context."
    assert body["sources"] == []
    assert body["session_id"]
    system_prompt = mock_chat.await_args.args[0]
    assert "some retrieved context" in system_prompt


def test_ask_without_auth_returns_401(client, mock_vector_repo):
    response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 401


def test_ask_returns_answer_with_empty_context(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("", [])

    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "A generic answer."
        response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 200
    assert response.json()["response"] == "A generic answer."
    system_prompt = mock_chat.await_args.args[0]
    assert "Context:" not in system_prompt


def test_ask_returns_sources_from_retrieved_chunks(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = (
        "some context",
        [{"filename": "sample.pdf", "page_number": 2}],
    )

    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "answer"
        response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 200
    assert response.json()["sources"] == [{"filename": "sample.pdf", "page_number": 2}]


def test_ask_passes_document_ids_through_to_retrieval(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    document_repo.create(db_session, document_id="doc-1", user_id=override_current_user.id, filename="a.pdf")
    document_repo.create(db_session, document_id="doc-2", user_id=override_current_user.id, filename="b.pdf")

    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "answer"
        client.post("/ask", json={"prompt": "summarize", "document_ids": ["doc-1", "doc-2"]})

    mock_vector_repo.retrieve_context.assert_called_once_with("summarize", k=3, document_ids=["doc-1", "doc-2"])


def test_ask_with_document_id_not_owned_returns_404(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    response = client.post("/ask", json={"prompt": "summarize", "document_ids": ["someone-elses-doc"]})

    assert response.status_code == 404


def test_ask_persists_session_and_messages(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    from app.services import chat_history

    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "answer"
        response = client.post("/ask", json={"prompt": "hello"})

    session_id = response.json()["session_id"]
    messages = chat_history.get_session_messages(db_session, session_id)
    assert [m.role for m in messages] == ["user", "assistant"]
    assert messages[0].content == "hello"
    assert messages[1].content == "answer"


def test_ask_reuses_session_when_session_id_passed(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    from app.services import chat_history

    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "answer"
        first = client.post("/ask", json={"prompt": "hello"})
        session_id = first.json()["session_id"]
        second = client.post("/ask", json={"prompt": "follow up", "session_id": session_id})

    assert second.json()["session_id"] == session_id
    messages = chat_history.get_session_messages(db_session, session_id)
    assert len(messages) == 4


def test_ask_missing_api_key_returns_500(client, mock_vector_repo, db_session, override_current_user, override_groq_missing):
    response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 500
    assert "detail" in response.json()


def test_ask_chat_raises_returns_500(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.side_effect = Exception("groq is down")
        response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 500
    assert "detail" in response.json()


def test_ask_missing_prompt_field_422(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    response = client.post("/ask", json={})

    assert response.status_code == 422

from unittest.mock import AsyncMock, patch


def test_upload_valid_pdf_returns_chunks_created(client, mock_vector_repo, sample_pdf_bytes):
    response = client.post(
        "/upload",
        files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "sample.pdf"
    assert body["chunks_created"] > 0
    mock_vector_repo.add_texts.assert_called_once()


def test_upload_rejects_non_pdf_extension(client, mock_vector_repo, sample_pdf_bytes):
    response = client.post(
        "/upload",
        files={"file": ("sample.txt", sample_pdf_bytes, "text/plain")},
    )

    assert response.status_code == 400
    mock_vector_repo.add_texts.assert_not_called()


def test_upload_no_extractable_text_returns_400(client, mock_vector_repo, empty_text_pdf_bytes):
    response = client.post(
        "/upload",
        files={"file": ("blank.pdf", empty_text_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 400
    mock_vector_repo.add_texts.assert_not_called()


def test_upload_chroma_failure_returns_500(client, mock_vector_repo, sample_pdf_bytes):
    mock_vector_repo.add_texts.side_effect = Exception("boom")

    response = client.post(
        "/upload",
        files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 500
    assert "detail" in response.json()


def test_ask_returns_answer_with_context(client, mock_vector_repo, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = "some retrieved context"

    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "The answer, grounded in context."
        response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 200
    assert response.json() == {"response": "The answer, grounded in context."}
    system_prompt = mock_chat.await_args.args[0]
    assert "some retrieved context" in system_prompt


def test_ask_returns_answer_with_empty_context(client, mock_vector_repo, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ""

    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "A generic answer."
        response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 200
    assert response.json() == {"response": "A generic answer."}
    system_prompt = mock_chat.await_args.args[0]
    assert "Context:" not in system_prompt


def test_ask_missing_api_key_returns_500(client, mock_vector_repo, override_groq_missing):
    response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 500
    assert "detail" in response.json()


def test_ask_chat_raises_returns_500(client, mock_vector_repo, override_groq_ok):
    with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.side_effect = Exception("groq is down")
        response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 500
    assert "detail" in response.json()


def test_ask_missing_prompt_field_422(client, mock_vector_repo, override_groq_ok):
    response = client.post("/ask", json={})

    assert response.status_code == 422

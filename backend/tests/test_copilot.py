from unittest.mock import AsyncMock, patch


def test_design_happy_path_200(client, mock_vector_repo, override_groq_ok):
    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "### 1. Requirements\n..."
        response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 200
    assert response.json() == {"response": "### 1. Requirements\n...", "sources": []}


def test_design_context_found_included_in_prompt(client, mock_vector_repo, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("retrieved doc content", [])

    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "design doc"
        client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    system_prompt = mock_chat.await_args.args[0]
    assert "retrieved doc content" in system_prompt


def test_design_returns_sources_from_retrieved_chunks(client, mock_vector_repo, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("context", [{"filename": "sample.pdf", "page_number": 1}])

    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "design doc"
        response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.json()["sources"] == [{"filename": "sample.pdf", "page_number": 1}]


def test_design_passes_document_ids_through_to_retrieval(client, mock_vector_repo, override_groq_ok):
    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "design doc"
        client.post("/copilot/design", json={"prompt": "Design a URL shortener", "document_ids": ["doc-1"]})

    mock_vector_repo.retrieve_context.assert_called_once_with(
        "Design a URL shortener", k=3, document_ids=["doc-1"]
    )


def test_design_context_empty_still_200(client, mock_vector_repo, override_groq_ok):
    mock_vector_repo.retrieve_context.return_value = ("", [])

    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "design doc"
        response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 200
    system_prompt = mock_chat.await_args.args[0]
    assert "Context:" not in system_prompt


def test_design_missing_api_key_500(client, mock_vector_repo, override_groq_missing):
    response = client.post("/copilot/design", json={"prompt": "Design a URL shortener"})

    assert response.status_code == 500
    assert "detail" in response.json()


def test_design_missing_prompt_422(client, mock_vector_repo, override_groq_ok):
    response = client.post("/copilot/design", json={})

    assert response.status_code == 422


def test_interview_happy_path_200(client, override_groq_ok):
    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "Let's design a URL shortener."
        response = client.post(
            "/copilot/interview",
            json={"messages": [{"role": "user", "content": "I want to design a URL shortener"}]},
        )

    assert response.status_code == 200
    assert response.json() == {"response": "Let's design a URL shortener."}
    mock_chat.assert_awaited_once()


def test_interview_missing_api_key_500(client, override_groq_missing):
    response = client.post(
        "/copilot/interview",
        json={"messages": [{"role": "user", "content": "hi"}]},
    )

    assert response.status_code == 500
    assert "detail" in response.json()


def test_interview_empty_messages_list_is_valid_200(client, override_groq_ok):
    with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "What system would you like to design?"
        response = client.post("/copilot/interview", json={"messages": []})

    assert response.status_code == 200
    mock_chat.assert_awaited_once()


def test_interview_malformed_message_shape_422(client, override_groq_ok):
    response = client.post(
        "/copilot/interview",
        json={"messages": [{"role": "user"}]},  # missing required "content"
    )

    assert response.status_code == 422

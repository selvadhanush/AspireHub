from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.dependencies import get_vector_store_repo, require_groq_api_key
from app.main import app

client = TestClient(app)


class FakeVectorStoreRepo:
    def retrieve_context(self, query: str, k: int = 3) -> str:
        return ""


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"Hello": "World"}


def test_ask_question():
    app.dependency_overrides[get_vector_store_repo] = lambda: FakeVectorStoreRepo()
    app.dependency_overrides[require_groq_api_key] = lambda: "test-key"
    try:
        with patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat:
            mock_chat.return_value = "Four."
            response = client.post("/ask", json={"prompt": "What is 2+2?"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"response": "Four."}
    mock_chat.assert_awaited_once()


def test_copilot_interview():
    app.dependency_overrides[require_groq_api_key] = lambda: "test-key"
    try:
        with patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat:
            mock_chat.return_value = "Let's design a URL shortener."
            response = client.post(
                "/copilot/interview",
                json={"messages": [{"role": "user", "content": "I want to design a URL shortener"}]},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"response": "Let's design a URL shortener."}
    mock_chat.assert_awaited_once()

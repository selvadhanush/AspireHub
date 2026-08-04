from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"Hello": "World"}


def test_ask_question():
    with (
        patch("app.routers.learning.GROQ_API_KEY", "test-key"),
        patch("app.routers.learning.retrieve_context", return_value=""),
        patch("app.routers.learning.chat", new_callable=AsyncMock) as mock_chat,
    ):
        mock_chat.return_value = "Four."
        response = client.post("/ask", json={"prompt": "What is 2+2?"})

    assert response.status_code == 200
    assert response.json() == {"response": "Four."}
    mock_chat.assert_awaited_once()


def test_copilot_interview():
    with (
        patch("app.routers.copilot.GROQ_API_KEY", "test-key"),
        patch("app.routers.copilot.chat", new_callable=AsyncMock) as mock_chat,
    ):
        mock_chat.return_value = "Let's design a URL shortener."
        response = client.post(
            "/copilot/interview",
            json={"messages": [{"role": "user", "content": "I want to design a URL shortener"}]},
        )

    assert response.status_code == 200
    assert response.json() == {"response": "Let's design a URL shortener."}
    mock_chat.assert_awaited_once()

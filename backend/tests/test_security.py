from unittest.mock import patch

from app import config
from app.services import chat_history
from tests.conftest import fake_chat_stream


def test_ask_rate_limit_returns_429_past_the_limit(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    limit = int(config.RATE_LIMIT_LLM.split("/")[0])

    with patch("app.routers.learning.chat_stream", fake_chat_stream("answer")):
        statuses = [client.post("/ask", json={"prompt": f"q{i}"}).status_code for i in range(limit + 1)]

    assert statuses[:limit] == [200] * limit
    assert statuses[limit] == 429


def test_upload_rate_limit_returns_429_past_the_limit(client, mock_vector_repo, db_session, override_current_user, sample_pdf_bytes):
    limit = int(config.RATE_LIMIT_UPLOAD.split("/")[0])

    statuses = []
    for _ in range(limit + 1):
        response = client.post("/upload", files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")})
        statuses.append(response.status_code)

    assert statuses[:limit] == [200] * limit
    assert statuses[limit] == 429


def test_cors_rejects_disallowed_origin(client):
    response = client.get("/", headers={"Origin": "http://evil.example.com"})

    assert "access-control-allow-origin" not in {k.lower() for k in response.headers}


def test_cors_allows_configured_origin(client):
    allowed = config.ALLOWED_ORIGINS[0]
    response = client.get("/", headers={"Origin": allowed})

    assert response.headers.get("access-control-allow-origin") == allowed


def test_upload_over_size_limit_returns_413(client, mock_vector_repo, db_session, override_current_user):
    oversized = b"%PDF-1.4\n" + b"0" * (config.MAX_UPLOAD_MB * 1024 * 1024 + 1)

    response = client.post("/upload", files={"file": ("big.pdf", oversized, "application/pdf")})

    assert response.status_code == 413


def test_ask_with_malformed_document_id_returns_422_not_a_uuid(client, mock_vector_repo, db_session, override_current_user, override_groq_ok):
    response = client.post("/ask", json={"prompt": "hi", "document_ids": ["not-a-uuid"]})

    assert response.status_code == 422


def test_interview_history_truncated_to_max_interview_history(client, db_session, override_current_user, override_groq_ok):
    session = chat_history.create_session(db_session, override_current_user.id, "interview")
    # Seed more turns than MAX_INTERVIEW_HISTORY so the truncation actually
    # has something to cut.
    total_seed_messages = config.MAX_INTERVIEW_HISTORY + 6
    for i in range(total_seed_messages):
        chat_history.append_message(db_session, session.id, "user" if i % 2 == 0 else "assistant", f"turn {i}")

    captured = {}

    def _stream(client, system_prompt, messages):
        captured["messages"] = messages
        return fake_chat_stream("reply")(client, system_prompt, messages)

    with patch("app.routers.copilot.chat_stream", _stream):
        client.post("/copilot/interview", json={"session_id": session.id, "message": "one more"})

    # Loaded prior history is capped at MAX_INTERVIEW_HISTORY, then the new
    # message from this call is appended on top of that.
    assert len(captured["messages"]) == config.MAX_INTERVIEW_HISTORY + 1
    assert captured["messages"][-1]["content"] == "one more"


def test_interview_history_disabled_when_max_interview_history_is_zero(
    client, db_session, override_current_user, override_groq_ok, monkeypatch
):
    # A bare `[-0:]` slice is a Python no-op (returns everything), not "no
    # prior history" -- MAX_INTERVIEW_HISTORY=0 must still drop all prior
    # turns and forward only the new message.
    monkeypatch.setattr(config, "MAX_INTERVIEW_HISTORY", 0)

    session = chat_history.create_session(db_session, override_current_user.id, "interview")
    for i in range(5):
        chat_history.append_message(db_session, session.id, "user" if i % 2 == 0 else "assistant", f"turn {i}")

    captured = {}

    def _stream(client, system_prompt, messages):
        captured["messages"] = messages
        return fake_chat_stream("reply")(client, system_prompt, messages)

    with patch("app.routers.copilot.chat_stream", _stream):
        client.post("/copilot/interview", json={"session_id": session.id, "message": "one more"})

    assert len(captured["messages"]) == 1
    assert captured["messages"][0]["content"] == "one more"

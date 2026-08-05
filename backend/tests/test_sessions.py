from app.services import chat_history


def test_list_sessions_scoped_to_current_user(client, db_session, override_current_user):
    chat_history.create_session(db_session, override_current_user.id, "learning", title="Q&A")

    response = client.get("/sessions")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["module"] == "learning"
    assert body[0]["title"] == "Q&A"


def test_list_sessions_filters_by_module(client, db_session, override_current_user):
    chat_history.create_session(db_session, override_current_user.id, "learning")
    chat_history.create_session(db_session, override_current_user.id, "interview")

    response = client.get("/sessions", params={"module": "interview"})

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["module"] == "interview"


def test_list_sessions_without_auth_returns_401(client):
    response = client.get("/sessions")

    assert response.status_code == 401


def test_get_session_returns_full_message_history(client, db_session, override_current_user):
    session = chat_history.create_session(db_session, override_current_user.id, "learning")
    chat_history.append_message(db_session, session.id, "user", "hello")
    chat_history.append_message(
        db_session, session.id, "assistant", "hi there", sources=[{"filename": "a.pdf", "page_number": 1}]
    )

    response = client.get(f"/sessions/{session.id}")

    assert response.status_code == 200
    body = response.json()
    assert len(body["messages"]) == 2
    assert body["messages"][0] == {
        "role": "user",
        "content": "hello",
        "sources": [],
        "created_at": body["messages"][0]["created_at"],
    }
    assert body["messages"][1]["sources"] == [{"filename": "a.pdf", "page_number": 1}]


def test_get_session_not_owned_returns_404(client, db_session, override_current_user):
    from app.repositories import user_repo

    other = user_repo.create(db_session, email="other@test.com", hashed_password="x")
    session = chat_history.create_session(db_session, other.id, "learning")

    response = client.get(f"/sessions/{session.id}")

    assert response.status_code == 404


def test_get_session_missing_returns_404(client, db_session, override_current_user):
    response = client.get("/sessions/999")

    assert response.status_code == 404


def test_delete_session_removes_it(client, db_session, override_current_user):
    session = chat_history.create_session(db_session, override_current_user.id, "learning")

    response = client.delete(f"/sessions/{session.id}")

    assert response.status_code == 204
    assert client.get(f"/sessions/{session.id}").status_code == 404


def test_delete_session_not_owned_returns_404(client, db_session, override_current_user):
    from app.repositories import user_repo

    other = user_repo.create(db_session, email="other2@test.com", hashed_password="x")
    session = chat_history.create_session(db_session, other.id, "learning")

    response = client.delete(f"/sessions/{session.id}")

    assert response.status_code == 404

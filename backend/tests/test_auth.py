def test_register_creates_user_and_returns_token(client, db_session):
    response = client.post("/auth/register", json={"email": "new@test.com", "password": "password123"})

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_register_duplicate_email_returns_409(client, db_session, test_user):
    response = client.post("/auth/register", json={"email": test_user.email, "password": "password123"})

    assert response.status_code == 409


def test_register_short_password_returns_422(client, db_session):
    response = client.post("/auth/register", json={"email": "new@test.com", "password": "short"})

    assert response.status_code == 422


def test_login_correct_credentials_returns_token(client, db_session):
    client.post("/auth/register", json={"email": "login@test.com", "password": "password123"})

    response = client.post("/auth/login", json={"email": "login@test.com", "password": "password123"})

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_wrong_password_returns_401(client, db_session):
    client.post("/auth/register", json={"email": "login2@test.com", "password": "password123"})

    response = client.post("/auth/login", json={"email": "login2@test.com", "password": "wrong-password"})

    assert response.status_code == 401


def test_login_unknown_email_returns_401(client, db_session):
    response = client.post("/auth/login", json={"email": "nobody@test.com", "password": "password123"})

    assert response.status_code == 401


def test_me_with_valid_token_returns_user(client, db_session):
    register = client.post("/auth/register", json={"email": "me@test.com", "password": "password123"})
    token = register.json()["access_token"]

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["email"] == "me@test.com"


def test_me_without_token_returns_401(client, db_session):
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_me_with_garbage_token_returns_401(client, db_session):
    response = client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-token"})

    assert response.status_code == 401

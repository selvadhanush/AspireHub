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


def test_register_password_without_digit_returns_422(client, db_session):
    response = client.post("/auth/register", json={"email": "new2@test.com", "password": "alllettersnodigits"})

    assert response.status_code == 422


def test_register_password_without_letter_returns_422(client, db_session):
    response = client.post("/auth/register", json={"email": "new3@test.com", "password": "12345678"})

    assert response.status_code == 422


def test_register_returns_refresh_token(client, db_session):
    response = client.post("/auth/register", json={"email": "refresh1@test.com", "password": "password123"})

    assert response.json()["refresh_token"]


def test_refresh_with_valid_refresh_token_returns_new_access_token(client, db_session):
    register = client.post("/auth/register", json={"email": "refresh2@test.com", "password": "password123"})
    refresh_token = register.json()["refresh_token"]

    response = client.post("/auth/refresh", json={"refresh_token": refresh_token})

    assert response.status_code == 200
    new_token = response.json()["access_token"]
    assert new_token

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {new_token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "refresh2@test.com"


def test_refresh_with_access_token_returns_401(client, db_session):
    register = client.post("/auth/register", json={"email": "refresh3@test.com", "password": "password123"})
    access_token = register.json()["access_token"]

    # An access token presented where a refresh token is expected must be
    # rejected -- otherwise the two are interchangeable, defeating the point
    # of separate token types/expiries.
    response = client.post("/auth/refresh", json={"refresh_token": access_token})

    assert response.status_code == 401


def test_access_token_used_where_refresh_expected_and_vice_versa_rejected(client, db_session):
    register = client.post("/auth/register", json={"email": "refresh4@test.com", "password": "password123"})
    refresh_token = register.json()["refresh_token"]

    # A refresh token presented as a Bearer access token must also be
    # rejected by protected routes.
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {refresh_token}"})

    assert response.status_code == 401

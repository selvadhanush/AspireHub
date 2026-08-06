import io
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.services.chat_history as chat_history_module
from app.db import Base
from app.dependencies import get_current_user, get_db, get_retrieval_cache, get_vector_store_repo, require_groq_api_key
from app.main import app
from app.rate_limit import limiter
from app.repositories import user_repo
from app.repositories.vector_store import VectorStoreRepository
from app.services.auth import create_access_token
from app.services.cache import RetrievalCache

# In-memory SQLite shared across connections within a test (StaticPool keeps
# the same connection alive instead of opening a fresh, empty DB per query),
# isolated from the real backend/aspirehub.db dev database.
_test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_test_engine)


@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=_test_engine)
    session = _TestSessionLocal()
    app.dependency_overrides[get_db] = lambda: session
    # chat_history.append_exchange() (used by the streaming routes) opens
    # its own DB session directly via app.db.SessionLocal rather than a
    # Depends(get_db) override, since it runs after the request-scoped
    # session has already been torn down (see its docstring). Redirect it
    # to the same in-memory test engine for the duration of the test.
    original_session_local = chat_history_module.SessionLocal
    chat_history_module.SessionLocal = _TestSessionLocal
    try:
        yield session
    finally:
        chat_history_module.SessionLocal = original_session_local
        session.close()
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=_test_engine)


@pytest.fixture
def test_user(db_session):
    return user_repo.create(db_session, email="user@test.com", hashed_password="not-a-real-hash")


@pytest.fixture
def auth_headers(test_user):
    token = create_access_token(test_user.id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def override_current_user(test_user):
    app.dependency_overrides[get_current_user] = lambda: test_user
    yield test_user
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def client():
    return TestClient(app)


def fake_chat_stream(*tokens):
    """Builds a chat_stream()-shaped async generator function that yields
    the given tokens, for patching app.routers.{learning,copilot}.chat_stream
    in streaming-route tests. Usage: patch(..., fake_chat_stream("a", "b"))."""

    async def _stream(client, system_prompt, messages):
        for token in tokens:
            yield token

    return _stream


def split_stream_response(text: str, sentinel: str) -> tuple[str, str | None]:
    """Splits a streamed response body into (answer_text, sentinel_payload).
    sentinel_payload is None if the marker never appears (e.g. an
    interview reply, which has no trailing sources block)."""
    if sentinel not in text:
        return text, None
    answer, _, payload = text.partition(sentinel)
    return answer, payload


@pytest.fixture
def mock_vector_repo():
    """A MagicMock standing in for VectorStoreRepository, installed via
    dependency_overrides so routes never touch a real Chroma/embedding model.
    Defaults: no context found (retrieve_context -> "") and add_texts is a
    no-op mock; individual tests override .return_value/.side_effect.
    """
    repo = MagicMock(spec=VectorStoreRepository)
    repo.retrieve_context.return_value = ("", [])
    app.dependency_overrides[get_vector_store_repo] = lambda: repo
    yield repo
    app.dependency_overrides.pop(get_vector_store_repo, None)


@pytest.fixture
def override_groq_ok():
    app.dependency_overrides[require_groq_api_key] = lambda: "test-key"
    yield
    app.dependency_overrides.pop(require_groq_api_key, None)


@pytest.fixture
def override_groq_missing():
    from app.exceptions import LLMConfigError

    def _raise():
        raise LLMConfigError("GROQ_API_KEY is not configured.")

    app.dependency_overrides[require_groq_api_key] = _raise
    yield
    app.dependency_overrides.pop(require_groq_api_key, None)


@pytest.fixture(autouse=True)
def _clear_overrides_after_test():
    yield
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    # The Limiter's in-memory storage persists across tests (same module-
    # level `limiter`, same TestClient-assigned remote address every call),
    # so without a reset, tests would start hitting real 429s once enough
    # of them have run against a shared rate-limited route.
    limiter.reset()
    yield


@pytest.fixture(autouse=True)
def _fresh_retrieval_cache():
    # app.state (and any real cache built there) persists across tests since
    # the FastAPI app instance is module-level -- give each test its own
    # empty cache so results from one test's mocked retrieve_context can't
    # leak into another test that reuses the same prompt. The same instance
    # is reused across requests *within* one test (closure, not a fresh
    # RetrievalCache() per call) so cache-hit behavior is still testable.
    cache = RetrievalCache()
    app.dependency_overrides[get_retrieval_cache] = lambda: cache
    yield cache


def _build_pdf(content_stream: bytes | None) -> bytes:
    """Hand-rolled minimal single-page PDF, built without any xref-writer
    dependency (pypdf can write PDFs but not easily add a raw text content
    stream to a page). If content_stream is None, the page has no /Contents
    at all, so pypdf's extract_text() returns "".
    """
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"]

    page_dict = b"<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> /MediaBox [0 0 612 792]"
    if content_stream is not None:
        page_dict += b" /Contents 5 0 R"
    page_dict += b" >>"
    objects.append(page_dict)
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    if content_stream is not None:
        objects.append(
            b"<< /Length " + str(len(content_stream)).encode() + b" >>\nstream\n" + content_stream + b"\nendstream"
        )

    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n".encode())
        out.write(obj)
        out.write(b"\nendobj\n")
    xref_offset = out.tell()
    n = len(objects) + 1
    out.write(f"xref\n0 {n}\n".encode())
    out.write(b"0000000000 65535 f \n")
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(b"trailer\n")
    out.write(f"<< /Size {n} /Root 1 0 R >>\n".encode())
    out.write(b"startxref\n")
    out.write(f"{xref_offset}\n".encode())
    out.write(b"%%EOF")
    return out.getvalue()


@pytest.fixture
def sample_pdf_bytes() -> bytes:
    """A minimal one-page PDF whose content stream contains extractable text."""
    return _build_pdf(b"BT /F1 24 Tf 100 700 Td (Hello World) Tj ET")


@pytest.fixture
def empty_text_pdf_bytes() -> bytes:
    """A minimal one-page PDF with no content stream, so extract_text() -> ""."""
    return _build_pdf(None)

import io
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_vector_store_repo, require_groq_api_key
from app.main import app
from app.repositories.vector_store import VectorStoreRepository


@pytest.fixture
def client():
    return TestClient(app)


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

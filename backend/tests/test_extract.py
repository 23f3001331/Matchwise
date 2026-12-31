from io import BytesIO

import httpx
import pytest
from pypdf import PdfWriter

from app.routers import extract


@pytest.mark.parametrize(
    "data,status", [(b"hello", 415), (b"%PDF-1.4 broken", 422), (b"%PDF" + b"0" * 4_000_000, 413)]
)
def test_bad_uploads_are_rejected(client, data, status):
    r = client.post("/extract-text", files={"file": ("cv.pdf", data, "application/pdf")})
    assert r.status_code == status and r.json()["detail"]


def test_scanned_pdf_is_read_by_gemini(client, monkeypatch):
    buf = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(200, 200)
    writer.write(buf)
    client.app.state.settings.gemini_api_key = "k"
    reply = {"candidates": [{"content": {"parts": [{"text": "python sql " * 10}]}}]}
    monkeypatch.setattr(
        extract.httpx,
        "post",
        lambda url, **kw: httpx.Response(200, json=reply, request=httpx.Request("POST", url)),
    )
    r = client.post("/extract-text", files={"file": ("cv.pdf", buf.getvalue(), "application/pdf")})
    assert r.status_code == 200 and r.json()["text"].startswith("python sql")

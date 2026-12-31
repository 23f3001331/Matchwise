from app.routers import auth
from app.services.privacy import redact


def test_contact_details_are_removed_but_years_are_kept():
    out = redact("a.b@x.co.in +91 98765 43210, worked 2019 - 2023")
    assert out == "[email] [phone], worked 2019 - 2023"


def test_pdf_uploads_are_limited_per_day(client):
    codes = [
        client.post("/extract-text", files={"file": ("a.pdf", b"x", "application/pdf")}).status_code
        for _ in range(11)
    ]
    assert codes == [415] * 10 + [429]


def test_google_is_the_only_way_in_once_configured(client, monkeypatch):
    body = {"email": "p@x.com", "password": "password123"}
    assert client.post("/auth/register", json=body).status_code == 201  # an older password account
    client.app.state.settings.google_client_id = "id"
    monkeypatch.setattr(auth.google, "verified_email", lambda credential, client_id: credential)
    assert client.post("/auth/register", json=body).status_code == 403
    assert client.post("/auth/login", json=body).status_code == 403
    assert client.post("/auth/google", json={"credential": "p@x.com"}).status_code == 200

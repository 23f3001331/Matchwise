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


def test_google_login_creates_an_account_but_never_takes_over_a_password_one(client, monkeypatch):
    client.app.state.settings.google_client_id = "id"
    monkeypatch.setattr(auth.google, "verified_email", lambda credential, client_id: credential)
    assert client.post("/auth/google", json={"credential": "g@x.com"}).status_code == 200
    body = {"email": "g@x.com", "password": "password123"}
    assert client.post("/auth/login", json=body).status_code == 401
    client.post("/auth/register", json={"email": "p@x.com", "password": "password123"})
    assert client.post("/auth/google", json={"credential": "p@x.com"}).status_code == 409

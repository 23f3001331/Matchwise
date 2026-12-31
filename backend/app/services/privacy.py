import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PHONE = re.compile(r"\+?\(?\d[\d ().-]{8,}\d")


def redact(text: str) -> str:
    """Remove emails and phone numbers before text leaves the server."""
    text = EMAIL.sub("[email]", text)
    return PHONE.sub(lambda m: "[phone]" if sum(c.isdigit() for c in m[0]) >= 10 else m[0], text)

import jwt

_keys = jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs")


def verified_email(credential: str, client_id: str) -> str:
    """Check Google's signature, audience and expiry. Raises jwt.PyJWTError if anything is off."""
    claims = jwt.decode(
        credential,
        _keys.get_signing_key_from_jwt(credential).key,
        algorithms=["RS256"],
        audience=client_id,
        issuer=["accounts.google.com", "https://accounts.google.com"],
        options={"require": ["exp", "email"]},
    )
    if claims.get("email_verified") is not True:
        raise jwt.InvalidTokenError("email not verified")
    return claims["email"].lower()

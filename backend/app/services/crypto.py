"""Encrypts users' API keys at rest (Fernet = AES-128-CBC + HMAC), key from the SECRETS_KEY setting."""

from cryptography.fernet import Fernet, InvalidToken


class VaultError(RuntimeError):
    """A stored secret could not be decrypted (wrong SECRETS_KEY or corrupted data)."""


class Vault:
    def __init__(self, key: str):
        self._fernet = Fernet(key.encode())  # raises ValueError if the key is not valid

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, token: str) -> str:
        try:
            return self._fernet.decrypt(token.encode()).decode()
        except InvalidToken as exc:
            raise VaultError("stored key cannot be decrypted") from exc

    @staticmethod
    def generate_key() -> str:
        return Fernet.generate_key().decode()

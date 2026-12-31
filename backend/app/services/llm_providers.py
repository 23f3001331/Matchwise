"""AI providers a user may connect with their own API key.

Only these allowlisted base URLs are called. A user-supplied URL would let anyone make the server
send requests to arbitrary addresses (including internal ones), so "custom" is off by default.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Provider:
    id: str
    label: str
    base_url: str
    default_model: str
    key_url: str  # where the user creates a key
    default_effort: str | None = None  # for reasoning models only


PROVIDERS: dict[str, Provider] = {
    p.id: p
    for p in (
        Provider(
            "groq",
            "Groq (free plan available)",
            "https://api.groq.com/openai/v1",
            "openai/gpt-oss-20b",
            "https://console.groq.com/keys",
            default_effort="low",
        ),
        Provider(
            "huggingface",
            "Hugging Face (paid credits)",
            "https://router.huggingface.co/v1",
            "meta-llama/Llama-3.1-8B-Instruct",
            "https://huggingface.co/settings/tokens",
        ),
        Provider(
            "openrouter",
            "OpenRouter",
            "https://openrouter.ai/api/v1",
            "",
            "https://openrouter.ai/keys",
        ),
    )
}

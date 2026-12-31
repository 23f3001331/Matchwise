"""Turns provider failures into messages a user can act on (the raw ones are cryptic)."""

import openai


def explain(exc: Exception, own_key: bool) -> str:
    whose = "your API key" if own_key else "the server's API key"
    if isinstance(exc, openai.APIStatusError):
        code = exc.status_code
        if code == 401:
            return f"The AI provider rejected {whose} (401). Check the key" + (
                " in Settings." if own_key else "."
            )
        if code == 402:
            return (
                "The AI provider says the account has no credits left (402). Add credits or switch provider."
            )
        if code == 403:
            return f"The AI provider refused access with {whose} (403). Check the key's permissions."
        if code in (400, 404):
            return f"The AI provider does not accept this model name ({code}). Check the model in Settings."
        if code == 429:
            return "The AI provider's rate limit was reached (429). Wait a minute and try again."
        if code >= 500:
            return f"The AI provider had an internal error ({code}). Try again shortly."
        return f"The AI provider returned an error ({code})."
    if isinstance(exc, openai.APIConnectionError):  # includes timeouts
        return "Could not reach the AI provider (network problem or timeout)."
    return "The AI provider failed unexpectedly."

"""Call the LLM. OpenAI is the main provider; Cohere is the fallback.

Environment variables (see .env.example):
  OPENAI_API_KEY, OPENAI_MODEL  (default: gpt-5-nano)
  COHERE_API_KEY, COHERE_MODEL  (default: command-a-03-2025)
"""

from __future__ import annotations

import os
import time

DEFAULT_OPENAI_MODEL = "gpt-5-nano"
DEFAULT_COHERE_MODEL = "command-a-03-2025"


class LLMError(Exception):
    """Every configured provider failed."""


def _call_openai(system: str, user: str) -> tuple[str, str]:
    from openai import OpenAI

    model = os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=120)
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
    )
    return resp.choices[0].message.content or "", model


def _call_cohere(system: str, user: str) -> tuple[str, str]:
    import cohere

    model = os.getenv("COHERE_MODEL", DEFAULT_COHERE_MODEL)
    client = cohere.ClientV2(api_key=os.environ["COHERE_API_KEY"], timeout=120)
    resp = client.chat(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    return resp.message.content[0].text, model


PROVIDERS = {
    "openai": ("OPENAI_API_KEY", _call_openai),
    "cohere": ("COHERE_API_KEY", _call_cohere),
}


def generate(system: str, user: str, provider: str = "auto", retries: int = 1) -> dict:
    """Send the prompt and return {"text", "provider", "model"}.

    provider="auto" tries OpenAI first and falls back to Cohere if OpenAI is not
    configured or fails. Each provider gets `retries` extra attempts.
    """
    order = ["openai", "cohere"] if provider == "auto" else [provider]
    errors = []

    for name in order:
        if name not in PROVIDERS:
            errors.append(f"{name}: unknown provider (use openai, cohere or auto)")
            continue
        key_var, call = PROVIDERS[name]
        if not os.getenv(key_var):
            errors.append(f"{name}: {key_var} is not set")
            continue
        for attempt in range(retries + 1):
            try:
                text, model = call(system, user)
                if not text.strip():
                    raise ValueError("empty response")
                return {"text": text, "provider": name, "model": model}
            except ImportError:
                errors.append(f"{name}: package not installed (pip install -r requirements.txt)")
                break
            except Exception as exc:  # network, auth, rate limit, bad model name...
                errors.append(f"{name} attempt {attempt + 1}: {type(exc).__name__}: {exc}")
                if attempt < retries:
                    time.sleep(2)

    raise LLMError("The LLM call failed.\n  " + "\n  ".join(errors))

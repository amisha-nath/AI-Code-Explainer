import json
import os
from typing import TypeVar
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
MAX_OUTPUT_CHARS = 80_000


def local_endpoint() -> str:
    parsed = urlsplit(OLLAMA_URL)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ModelUnavailable("Ollama must use a loopback HTTP address")
    return OLLAMA_URL.rstrip("/")


class ModelUnavailable(Exception):
    pass


def generate(prompt: str, schema: type[T], system: str, max_tokens: int = 900) -> T:
    """Send one constrained JSON request to the local Ollama service."""
    body = {"model": MODEL_NAME, "system": system, "prompt": prompt, "stream": False, "format": schema.model_json_schema(), "options": {"temperature": 0.2, "num_predict": max_tokens}}
    endpoint = local_endpoint()
    for attempt in range(2):
        output = ""
        try:
            with httpx.Client(timeout=httpx.Timeout(180.0, connect=2.0), trust_env=False) as client:
                response = client.post(f"{endpoint}/api/generate", json=body)
                response.raise_for_status()
            output = response.json().get("response", "")
            if len(output) > MAX_OUTPUT_CHARS:
                raise ValueError("Model response is too large")
            return schema.model_validate_json(output)
        except (httpx.HTTPError, ValueError, json.JSONDecodeError, ValidationError) as exc:
            if attempt == 0 and not isinstance(exc, httpx.HTTPError):
                body["prompt"] += f"\nThe previous response failed schema or JSON validation ({exc}). Correct it and return only valid JSON matching the requested schema. Previous response: {output[:12000]}"
                continue
            raise ModelUnavailable(f"Local Ollama request failed: {exc}") from exc
    raise ModelUnavailable("Local model returned an invalid response")


def readiness() -> tuple[bool, bool, str | None]:
    try:
        endpoint = local_endpoint()
        with httpx.Client(timeout=2.0, trust_env=False) as client:
            response = client.get(f"{endpoint}/api/tags")
            response.raise_for_status()
            tags = [model.get("name", "") for model in response.json().get("models", [])]
            available = any(tag == MODEL_NAME or tag.split(":")[0] == MODEL_NAME.split(":")[0] and MODEL_NAME.endswith(":latest") for tag in tags)
            return True, available, None
    except (httpx.HTTPError, ValueError, ModelUnavailable) as exc:
        return False, False, str(exc)


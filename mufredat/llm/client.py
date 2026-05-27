from __future__ import annotations
import json
import logging
from typing import Protocol, runtime_checkable

log = logging.getLogger("mufredat.llm")


def _parse_json(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    elif raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    return json.loads(raw.strip())


@runtime_checkable
class LLMClient(Protocol):
    name: str

    def chat(self, system: str, user: str, max_tokens: int = 2048) -> str: ...
    def chat_json(self, system: str, user: str, max_tokens: int = 2048) -> dict: ...


class MockClient:
    """API anahtarı olmadan çalışan geliştirme istemcisi."""

    name = "mock"

    def chat(self, system: str, user: str, max_tokens: int = 2048) -> str:
        return f"[Mock yanıt] Sistem: {system[:40]}... | Soru: {user[:60]}..."

    def chat_json(self, system: str, user: str, max_tokens: int = 2048) -> dict:
        return {"mock": True, "system": system[:40], "user": user[:60]}


class GroqClient:
    name = "groq"

    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile"):
        self._key = api_key
        self._model = model

    def _request(self, messages: list[dict], max_tokens: int) -> str:
        import httpx
        resp = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"},
            json={"model": self._model, "messages": messages, "max_tokens": max_tokens},
            timeout=90,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()

    def chat(self, system: str, user: str, max_tokens: int = 2048) -> str:
        return self._request([
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ], max_tokens)

    def chat_json(self, system: str, user: str, max_tokens: int = 2048) -> dict:
        raw = self.chat(system + "\n\nYanıtını düz JSON olarak ver, markdown kullanma.", user, max_tokens)
        return _parse_json(raw)


class GeminiClient:
    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        self._key = api_key
        self._model = model

    def _request(self, prompt: str, max_tokens: int) -> str:
        import httpx
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self._model}:generateContent"
        resp = httpx.post(
            url,
            params={"key": self._key},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"maxOutputTokens": max_tokens}},
            timeout=90,
        )
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

    def chat(self, system: str, user: str, max_tokens: int = 2048) -> str:
        return self._request(f"{system}\n\n{user}", max_tokens)

    def chat_json(self, system: str, user: str, max_tokens: int = 2048) -> dict:
        raw = self.chat(system + "\n\nYanıtını düz JSON olarak ver, markdown kullanma.", user, max_tokens)
        return _parse_json(raw)


def get_client() -> LLMClient:
    """Mevcut API anahtarına göre istemci döndür: Groq → Gemini → Mock."""
    from mufredat.config import settings
    if settings.groq_api_key:
        log.info("LLM: Groq")
        return GroqClient(settings.groq_api_key)
    if settings.gemini_api_key:
        log.info("LLM: Gemini")
        return GeminiClient(settings.gemini_api_key)
    log.warning("LLM: Mock — API anahtarı bulunamadı")
    return MockClient()

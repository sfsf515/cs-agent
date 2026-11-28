"""Thin OpenAI-compatible gateway: retries, JSON mode, token accounting, cache.

Deliberately uses httpx instead of a framework client so the request/response
envelope stays inspectable and matches the Flink project's hand-rolled client.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from threading import Lock
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import Settings, get_settings


class LlmError(RuntimeError):
    pass


@dataclass
class LlmResult:
    text: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
    cost_cny: float = 0.0
    cached: bool = False

    def usage(self) -> dict[str, float]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.prompt_tokens + self.completion_tokens,
            "cost_cny": round(self.cost_cny, 6),
        }


@dataclass
class _CacheEntry:
    value: str
    expires_at: float


class ResponseCache:
    """Small TTL+LRU cache for deterministic calls (router, policy answers)."""

    def __init__(self, max_entries: int = 512, ttl_s: float = 900.0) -> None:
        self.max_entries = max_entries
        self.ttl_s = ttl_s
        self._data: dict[str, _CacheEntry] = {}
        self._lock = Lock()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> str | None:
        now = time.time()
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                self.misses += 1
                return None
            if entry.expires_at < now:
                self._data.pop(key, None)
                self.misses += 1
                return None
            self.hits += 1
            self._data[key] = self._data.pop(key)
            return entry.value

    def put(self, key: str, value: str) -> None:
        now = time.time()
        with self._lock:
            if len(self._data) >= self.max_entries:
                oldest = min(self._data, key=lambda k: self._data[k].expires_at)
                self._data.pop(oldest, None)
            self._data[key] = _CacheEntry(value=value, expires_at=now + self.ttl_s)


class LlmGateway:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.cache = ResponseCache()

    @property
    def available(self) -> bool:
        return bool(self.settings.dashscope_api_key)

    def _key(self, model: str, messages: list[dict], json_mode: bool) -> str:
        payload = json.dumps([model, messages, json_mode], ensure_ascii=False, sort_keys=True)
        return hashlib.sha1(payload.encode("utf-8")).hexdigest()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        retry=retry_if_exception_type((httpx.HTTPError, LlmError)),
        reraise=True,
    )
    def _post(self, body: dict) -> dict:
        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.dashscope_api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=self.settings.llm_timeout_s) as client:
            resp = client.post(url, headers=headers, json=body)
        if resp.status_code >= 500 or resp.status_code == 429:
            raise LlmError(f"transient {resp.status_code}: {resp.text[:200]}")
        if resp.status_code >= 400:
            raise LlmError(f"{resp.status_code}: {resp.text[:400]}")
        data = resp.json()
        if "choices" not in data:
            raise LlmError(f"unexpected payload: {str(data)[:400]}")
        return data

    def chat(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 800,
        use_cache: bool = False,
    ) -> LlmResult:
        if not self.available:
            raise LlmError("DASHSCOPE_API_KEY is not set")

        model = model or self.settings.llm_model_chat
        key = self._key(model, messages, json_mode)
        if use_cache:
            cached = self.cache.get(key)
            if cached is not None:
                return LlmResult(text=cached, model=model, cached=True)

        body: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "enable_thinking": self.settings.llm_enable_thinking,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        started = time.perf_counter()
        data = self._post(body)
        latency_ms = int((time.perf_counter() - started) * 1000)

        text = (data["choices"][0].get("message") or {}).get("content") or ""
        usage = data.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)
        cost = (
            prompt_tokens / 1000 * self.settings.llm_price_in_cny_per_1k
            + completion_tokens / 1000 * self.settings.llm_price_out_cny_per_1k
        )

        if use_cache:
            self.cache.put(key, text)
        return LlmResult(
            text=text.strip(),
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_ms=latency_ms,
            cost_cny=cost,
        )


_gateway: LlmGateway | None = None


def get_gateway() -> LlmGateway:
    global _gateway
    if _gateway is None:
        _gateway = LlmGateway()
    return _gateway
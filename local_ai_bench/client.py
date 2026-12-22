"""OpenAI-compatible HTTP client for Ollama, LM Studio, and similar servers."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Iterable
from urllib.parse import urljoin

from local_ai_bench.metrics import estimate_tokens, generation_tokens_per_second


DEFAULT_PROVIDERS = (
    ("ollama", "http://localhost:11434/v1"),
    ("lmstudio", "http://localhost:1234/v1"),
)

SYSTEM_PROMPT = (
    "You are a careful assistant for IT operations and software work. "
    "Follow the requested output format exactly. Keep answers concise."
)


class ProviderError(RuntimeError):
    """Raised when a local model server cannot be reached or returns an error."""


@dataclass
class CompletionResult:
    text: str
    ttft_s: float
    total_latency_s: float
    prompt_tokens: int
    completion_tokens: int
    tokens_per_second: float
    token_count_source: str
    raw_finish_reason: str | None = None


def _normalize_base_url(base_url: str) -> str:
    url = base_url.strip().rstrip("/")
    if not url.endswith("/v1"):
        url = url + "/v1"
    return url


def _request(
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: float = 10.0,
    stream: bool = False,
):
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise ProviderError(f"HTTP {exc.code} from {url}: {body[:400]}") from exc
    except urllib.error.URLError as exc:
        raise ProviderError(f"Could not reach {url}: {exc.reason}") from exc


def ping_provider(base_url: str, timeout: float = 2.0) -> bool:
    url = urljoin(_normalize_base_url(base_url) + "/", "models")
    try:
        with _request(url, timeout=timeout) as response:
            return 200 <= response.status < 300
    except ProviderError:
        return False


def detect_providers(timeout: float = 2.0) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    for name, base_url in DEFAULT_PROVIDERS:
        if ping_provider(base_url, timeout=timeout):
            found.append({"name": name, "base_url": base_url})
    return found


def resolve_provider(
    provider: str,
    base_url: str | None,
    timeout: float = 2.0,
) -> dict[str, str]:
    if base_url:
        normalized = _normalize_base_url(base_url)
        if not ping_provider(normalized, timeout=timeout):
            raise ProviderError(
                f"No OpenAI-compatible server responded at {normalized}. "
                "Start Ollama or LM Studio, or run with --demo."
            )
        label = provider if provider not in {"auto", ""} else "custom"
        return {"name": label, "base_url": normalized}

    if provider in {"ollama", "lmstudio"}:
        mapping = dict(DEFAULT_PROVIDERS)
        url = mapping[provider]
        if not ping_provider(url, timeout=timeout):
            raise ProviderError(
                f"{provider} did not respond at {url}. Start the app, or run with --demo."
            )
        return {"name": provider, "base_url": url}

    found = detect_providers(timeout=timeout)
    if not found:
        raise ProviderError(
            "No local server found at http://localhost:11434/v1 (Ollama) or "
            "http://localhost:1234/v1 (LM Studio). Start one of them, or run with --demo."
        )
    return found[0]


def list_models(base_url: str, timeout: float = 10.0) -> list[str]:
    url = urljoin(_normalize_base_url(base_url) + "/", "models")
    with _request(url, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    models = payload.get("data") or payload.get("models") or []
    names: list[str] = []
    for item in models:
        if isinstance(item, str):
            names.append(item)
        elif isinstance(item, dict):
            name = item.get("id") or item.get("name") or item.get("model")
            if name:
                names.append(str(name))
    # Preserve order, drop duplicates.
    seen: set[str] = set()
    unique: list[str] = []
    for name in names:
        if name not in seen:
            seen.add(name)
            unique.append(name)
    return unique


def match_requested_models(available: list[str], requested: Iterable[str]) -> list[str]:
    resolved: list[str] = []
    missing: list[str] = []
    lower_map = {name.lower(): name for name in available}
    for want in requested:
        key = want.strip()
        if not key:
            continue
        if key in available:
            resolved.append(key)
            continue
        if key.lower() in lower_map:
            resolved.append(lower_map[key.lower()])
            continue
        prefix_hits = [name for name in available if name.lower().startswith(key.lower())]
        contains_hits = [name for name in available if key.lower() in name.lower()]
        hit = (prefix_hits or contains_hits)
        if hit:
            resolved.append(hit[0])
        else:
            missing.append(key)
    if missing:
        raise ProviderError(
            "These models were not found on the server: "
            + ", ".join(missing)
            + ". Available: "
            + (", ".join(available) if available else "(none)")
        )
    # Unique, original order
    seen: set[str] = set()
    unique: list[str] = []
    for name in resolved:
        if name not in seen:
            seen.add(name)
            unique.append(name)
    return unique


def select_default_models(available: list[str], recommended: Iterable[str], limit: int = 4) -> list[str]:
    picked: list[str] = []
    for rec in recommended:
        try:
            matched = match_requested_models(available, [rec])
        except ProviderError:
            continue
        for name in matched:
            if name not in picked:
                picked.append(name)
        if len(picked) >= limit:
            return picked
    if picked:
        return picked
    return available[:limit]


def _parse_sse_lines(raw_iter) -> Iterable[str]:
    for raw in raw_iter:
        if isinstance(raw, bytes):
            line = raw.decode("utf-8", errors="replace")
        else:
            line = str(raw)
        line = line.strip()
        if not line:
            continue
        if line.startswith("data:"):
            yield line[5:].strip()


def stream_chat(
    base_url: str,
    model: str,
    prompt: str,
    *,
    timeout: float = 120.0,
    max_tokens: int = 512,
    temperature: float = 0.0,
) -> CompletionResult:
    url = urljoin(_normalize_base_url(base_url) + "/", "chat/completions")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "stream": True,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream_options": {"include_usage": True},
    }
    started = time.perf_counter()
    ttft: float | None = None
    chunks: list[str] = []
    usage: dict[str, Any] = {}
    finish_reason = None

    with _request(url, method="POST", payload=payload, timeout=timeout, stream=True) as response:
        for data in _parse_sse_lines(response):
            if data == "[DONE]":
                break
            try:
                event = json.loads(data)
            except json.JSONDecodeError:
                continue
            if event.get("usage"):
                usage = event["usage"]
            choices = event.get("choices") or []
            if not choices:
                continue
            choice = choices[0]
            finish_reason = choice.get("finish_reason") or finish_reason
            delta = choice.get("delta") or {}
            piece = delta.get("content")
            if piece is None and isinstance(choice.get("message"), dict):
                piece = choice["message"].get("content")
            if piece:
                if ttft is None:
                    ttft = time.perf_counter() - started
                chunks.append(piece)

    total = time.perf_counter() - started
    text = "".join(chunks)
    if ttft is None:
        ttft = total

    prompt_tokens = int(usage.get("prompt_tokens") or 0)
    completion_tokens = int(usage.get("completion_tokens") or 0)
    source = "api"
    if completion_tokens <= 0:
        completion_tokens = estimate_tokens(text)
        source = "estimate"
    if prompt_tokens <= 0:
        prompt_tokens = estimate_tokens(prompt)
        if source == "api" and not usage:
            source = "estimate"

    return CompletionResult(
        text=text,
        ttft_s=ttft,
        total_latency_s=total,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        tokens_per_second=generation_tokens_per_second(completion_tokens, total, ttft),
        token_count_source=source,
        raw_finish_reason=finish_reason,
    )


def complete_chat(
    base_url: str,
    model: str,
    prompt: str,
    *,
    timeout: float = 120.0,
    max_tokens: int = 512,
    temperature: float = 0.0,
) -> CompletionResult:
    """Non-streaming fallback used if a server rejects stream=true."""
    url = urljoin(_normalize_base_url(base_url) + "/", "chat/completions")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    started = time.perf_counter()
    with _request(url, method="POST", payload=payload, timeout=timeout) as response:
        body = json.loads(response.read().decode("utf-8"))
    total = time.perf_counter() - started
    choices = body.get("choices") or []
    text = ""
    finish_reason = None
    if choices:
        message = choices[0].get("message") or {}
        text = message.get("content") or ""
        finish_reason = choices[0].get("finish_reason")
    usage = body.get("usage") or {}
    prompt_tokens = int(usage.get("prompt_tokens") or estimate_tokens(prompt))
    completion_tokens = int(usage.get("completion_tokens") or estimate_tokens(text))
    source = "api" if usage.get("completion_tokens") else "estimate"
    # Without streaming, TTFT cannot be observed separately; report full latency.
    return CompletionResult(
        text=text,
        ttft_s=total,
        total_latency_s=total,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        tokens_per_second=generation_tokens_per_second(completion_tokens, total, 0.0),
        token_count_source=source,
        raw_finish_reason=finish_reason,
    )


def run_completion(
    base_url: str,
    model: str,
    prompt: str,
    **kwargs: Any,
) -> CompletionResult:
    try:
        return stream_chat(base_url, model, prompt, **kwargs)
    except ProviderError as exc:
        message = str(exc).lower()
        if "stream" in message or "http 400" in message or "http 404" in message:
            return complete_chat(base_url, model, prompt, **kwargs)
        raise

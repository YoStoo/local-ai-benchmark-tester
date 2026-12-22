"""Run the benchmark suite against live servers or demo simulators."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Callable

from local_ai_bench import __version__
from local_ai_bench.client import CompletionResult, ProviderError, run_completion
from local_ai_bench.demo import simulate_completion
from local_ai_bench.grading import grade_response
from local_ai_bench.hardware import hardware_for_run
from local_ai_bench.metrics import (
    category_winners,
    overall_winner,
    summarize_by_category,
    summarize_prompt_metrics,
)
from local_ai_bench.prompts import CATEGORY_LABELS, PROMPTS, RECOMMENDED_MODELS


ProgressFn = Callable[[str], None]


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _warmup(base_url: str, model: str, timeout: float) -> None:
    try:
        run_completion(
            base_url,
            model,
            "Reply with the single word: ready",
            timeout=min(timeout, 60.0),
            max_tokens=8,
            temperature=0.0,
        )
    except ProviderError:
        # Warmup is best-effort; the timed prompts will surface a real failure.
        return


def _grade_row(
    model: str,
    prompt: dict[str, Any],
    completion: CompletionResult,
    error: str | None = None,
) -> dict[str, Any]:
    if error:
        grade = {"score": 0.0, "passed": False, "details": {"error": error}}
        text = ""
    else:
        graded = grade_response(prompt, completion.text)
        grade = graded.as_dict()
        text = completion.text
    return {
        "model": model,
        "prompt_id": prompt["id"],
        "category": prompt["category"],
        "category_label": CATEGORY_LABELS[prompt["category"]],
        "title": prompt["title"],
        "response": text,
        "error": error,
        "score": grade["score"],
        "passed": grade["passed"],
        "grade_details": grade["details"],
        "ttft_s": None if error else round(completion.ttft_s, 4),
        "total_latency_s": None if error else round(completion.total_latency_s, 4),
        "prompt_tokens": None if error else completion.prompt_tokens,
        "completion_tokens": None if error else completion.completion_tokens,
        "tokens_per_second": None if error else round(completion.tokens_per_second, 2),
        "token_count_source": None if error else completion.token_count_source,
    }


def run_benchmark(
    *,
    models: list[str],
    prompts: list[dict[str, Any]] | None = None,
    demo: bool = False,
    base_url: str | None = None,
    provider_name: str | None = None,
    timeout: float = 120.0,
    max_tokens: int | None = None,
    temperature: float = 0.0,
    warmup: bool = True,
    sample_hardware: bool = False,
    progress: ProgressFn | None = None,
) -> dict[str, Any]:
    selected = list(prompts or PROMPTS)
    log = progress or (lambda _message: None)
    started = time.perf_counter()
    rows: list[dict[str, Any]] = []

    for model in models:
        log(f"Model {model}")
        if not demo and warmup and base_url:
            log(f"  warmup {model}")
            _warmup(base_url, model, timeout)
        for prompt in selected:
            log(f"  {prompt['id']} {prompt['title']}")
            error = None
            completion: CompletionResult | None = None
            try:
                if demo:
                    completion = simulate_completion(model, prompt)
                else:
                    if not base_url:
                        raise ProviderError("base_url is required for a live run")
                    completion = run_completion(
                        base_url,
                        model,
                        prompt["prompt"],
                        timeout=timeout,
                        max_tokens=max_tokens or int(prompt.get("max_tokens") or 512),
                        temperature=temperature,
                    )
            except ProviderError as exc:
                error = str(exc)
                completion = CompletionResult(
                    text="",
                    ttft_s=0.0,
                    total_latency_s=0.0,
                    prompt_tokens=0,
                    completion_tokens=0,
                    tokens_per_second=0.0,
                    token_count_source="none",
                )
            row = _grade_row(model, prompt, completion, error=error)
            rows.append(row)
            status = "PASS" if row["passed"] else "FAIL"
            speed = row["tokens_per_second"] if row["tokens_per_second"] is not None else 0.0
            log(f"    {status}  {speed:.1f} tok/s  TTFT {row['ttft_s']}")

    model_summaries: dict[str, dict[str, Any]] = {}
    for model in models:
        model_rows = [row for row in rows if row["model"] == model]
        model_summaries[model] = {
            "overall": summarize_prompt_metrics(model_rows),
            "by_category": summarize_by_category(model_rows),
        }

    categories = []
    for prompt in selected:
        if prompt["category"] not in categories:
            categories.append(prompt["category"])

    hardware = hardware_for_run(demo=demo, sample_profile=sample_hardware or demo)
    result = {
        "tool": "local-ai-bench",
        "version": __version__,
        "generated_at": _utc_now(),
        "demo": demo,
        "provider": {
            "name": "demo" if demo else provider_name,
            "base_url": None if demo else base_url,
        },
        "settings": {
            "timeout_s": timeout,
            "temperature": temperature,
            "warmup": warmup and not demo,
            "max_tokens_override": max_tokens,
        },
        "hardware": hardware,
        "recommended_models": RECOMMENDED_MODELS,
        "models": models,
        "prompts": [
            {
                "id": prompt["id"],
                "category": prompt["category"],
                "title": prompt["title"],
                "grader_type": prompt["grader"]["type"],
            }
            for prompt in selected
        ],
        "category_labels": CATEGORY_LABELS,
        "results": rows,
        "summaries": model_summaries,
        "winners": {
            "overall": overall_winner(model_summaries),
            "by_category": category_winners(model_summaries, categories),
        },
        "elapsed_s": round(time.perf_counter() - started, 3),
    }
    return result

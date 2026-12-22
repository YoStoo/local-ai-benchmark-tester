"""Latency, throughput, and accuracy calculations."""

from __future__ import annotations

import math
import re
from statistics import mean, median
from typing import Any, Iterable


WORD_RE = re.compile(r"\S+")


def estimate_tokens(text: str) -> int:
    """Approximate token count when the API does not return usage."""
    if not text:
        return 0
    words = WORD_RE.findall(text)
    if not words:
        return max(1, math.ceil(len(text) / 4))
    # English + code: a bit more than one token per whitespace word.
    return max(1, int(round(len(words) * 1.3)))


def generation_tokens_per_second(
    completion_tokens: int,
    total_latency_s: float,
    ttft_s: float,
) -> float:
    """Tokens per second during the generation phase (after first token)."""
    if completion_tokens <= 0:
        return 0.0
    gen_time = total_latency_s - ttft_s
    if gen_time <= 1e-6:
        gen_time = max(total_latency_s, 1e-6)
    return completion_tokens / gen_time


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (pct / 100.0)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    weight = rank - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def _safe_mean(values: Iterable[float]) -> float | None:
    collected = list(values)
    if not collected:
        return None
    return float(mean(collected))


def summarize_prompt_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate per-prompt measurements for one model."""
    latencies = [float(row["total_latency_s"]) for row in rows if row.get("total_latency_s") is not None]
    ttfts = [float(row["ttft_s"]) for row in rows if row.get("ttft_s") is not None]
    speeds = [float(row["tokens_per_second"]) for row in rows if row.get("tokens_per_second") is not None]
    scores = [float(row["score"]) for row in rows if row.get("score") is not None]
    passed = sum(1 for row in rows if row.get("passed"))
    return {
        "prompt_count": len(rows),
        "passed": passed,
        "accuracy_pct": round((sum(scores) / len(scores)) * 100.0, 2) if scores else 0.0,
        "pass_rate_pct": round((passed / len(rows)) * 100.0, 2) if rows else 0.0,
        "avg_tokens_per_second": round(_safe_mean(speeds) or 0.0, 2),
        "median_tokens_per_second": round(median(speeds), 2) if speeds else 0.0,
        "avg_ttft_s": round(_safe_mean(ttfts) or 0.0, 4),
        "median_ttft_s": round(median(ttfts), 4) if ttfts else 0.0,
        "avg_latency_s": round(_safe_mean(latencies) or 0.0, 4),
        "median_latency_s": round(median(latencies), 4) if latencies else 0.0,
        "p95_latency_s": round(percentile(latencies, 95) or 0.0, 4) if latencies else 0.0,
        "total_completion_tokens": int(sum(int(row.get("completion_tokens") or 0) for row in rows)),
    }


def summarize_by_category(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["category"], []).append(row)
    summary: dict[str, dict[str, Any]] = {}
    for category, items in grouped.items():
        scores = [float(item["score"]) for item in items]
        summary[category] = {
            "prompt_count": len(items),
            "passed": sum(1 for item in items if item.get("passed")),
            "accuracy_pct": round((sum(scores) / len(scores)) * 100.0, 2) if scores else 0.0,
            "avg_tokens_per_second": round(
                _safe_mean(float(item["tokens_per_second"]) for item in items) or 0.0,
                2,
            ),
            "avg_ttft_s": round(_safe_mean(float(item["ttft_s"]) for item in items) or 0.0, 4),
            "avg_latency_s": round(
                _safe_mean(float(item["total_latency_s"]) for item in items) or 0.0,
                4,
            ),
        }
    return summary


def category_winners(
    model_summaries: dict[str, dict[str, Any]],
    category_ids: list[str],
) -> dict[str, dict[str, Any]]:
    """Pick the winner per category: highest accuracy, then higher tok/s."""
    winners: dict[str, dict[str, Any]] = {}
    for category in category_ids:
        ranked: list[tuple[float, float, str]] = []
        for model, summary in model_summaries.items():
            cat = summary.get("by_category", {}).get(category)
            if not cat:
                continue
            ranked.append((float(cat["accuracy_pct"]), float(cat["avg_tokens_per_second"]), model))
        if not ranked:
            continue
        ranked.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
        best_acc, best_speed, best_model = ranked[0]
        winners[category] = {
            "model": best_model,
            "accuracy_pct": best_acc,
            "avg_tokens_per_second": best_speed,
        }
    return winners


def overall_winner(model_summaries: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    ranked: list[tuple[float, float, str]] = []
    for model, summary in model_summaries.items():
        overall = summary.get("overall", {})
        ranked.append(
            (
                float(overall.get("accuracy_pct") or 0.0),
                float(overall.get("avg_tokens_per_second") or 0.0),
                model,
            )
        )
    if not ranked:
        return None
    ranked.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    acc, speed, model = ranked[0]
    return {"model": model, "accuracy_pct": acc, "avg_tokens_per_second": speed}

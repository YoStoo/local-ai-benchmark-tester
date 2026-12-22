from local_ai_bench.metrics import (
    category_winners,
    estimate_tokens,
    generation_tokens_per_second,
    overall_winner,
    percentile,
    summarize_by_category,
    summarize_prompt_metrics,
)


def test_estimate_tokens_empty_and_text():
    assert estimate_tokens("") == 0
    assert estimate_tokens("one two three") >= 3


def test_tokens_per_second_uses_generation_window():
    # 50 tokens in 2.0s total with 0.5s TTFT => 50 / 1.5
    speed = generation_tokens_per_second(50, 2.0, 0.5)
    assert abs(speed - (50 / 1.5)) < 1e-9


def test_tokens_per_second_zero_tokens():
    assert generation_tokens_per_second(0, 1.2, 0.2) == 0.0


def test_percentile_interpolates():
    values = [1.0, 2.0, 3.0, 4.0]
    assert percentile(values, 0) == 1.0
    assert percentile(values, 100) == 4.0
    mid = percentile(values, 50)
    assert mid is not None
    assert 2.0 <= mid <= 3.0


def test_summaries_and_winners():
    rows = [
        {
            "category": "coding",
            "score": 1.0,
            "passed": True,
            "tokens_per_second": 100.0,
            "ttft_s": 0.1,
            "total_latency_s": 1.0,
            "completion_tokens": 40,
        },
        {
            "category": "coding",
            "score": 0.0,
            "passed": False,
            "tokens_per_second": 80.0,
            "ttft_s": 0.2,
            "total_latency_s": 1.4,
            "completion_tokens": 30,
        },
        {
            "category": "logic_reasoning",
            "score": 1.0,
            "passed": True,
            "tokens_per_second": 90.0,
            "ttft_s": 0.1,
            "total_latency_s": 0.8,
            "completion_tokens": 20,
        },
    ]
    overall = summarize_prompt_metrics(rows)
    assert overall["prompt_count"] == 3
    assert overall["passed"] == 2
    assert overall["accuracy_pct"] == 66.67
    by_cat = summarize_by_category(rows)
    assert by_cat["coding"]["accuracy_pct"] == 50.0
    assert by_cat["logic_reasoning"]["accuracy_pct"] == 100.0

    summaries = {
        "fast-but-wrong": {
            "overall": {"accuracy_pct": 50.0, "avg_tokens_per_second": 140.0},
            "by_category": {
                "coding": {"accuracy_pct": 40.0, "avg_tokens_per_second": 140.0},
                "logic_reasoning": {"accuracy_pct": 60.0, "avg_tokens_per_second": 140.0},
            },
        },
        "slower-but-right": {
            "overall": {"accuracy_pct": 90.0, "avg_tokens_per_second": 60.0},
            "by_category": {
                "coding": {"accuracy_pct": 90.0, "avg_tokens_per_second": 60.0},
                "logic_reasoning": {"accuracy_pct": 90.0, "avg_tokens_per_second": 60.0},
            },
        },
    }
    winners = category_winners(summaries, ["coding", "logic_reasoning"])
    assert winners["coding"]["model"] == "slower-but-right"
    overall_best = overall_winner(summaries)
    assert overall_best is not None
    assert overall_best["model"] == "slower-but-right"

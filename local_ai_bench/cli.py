"""Command-line interface for the local benchmark."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from local_ai_bench import __version__
from local_ai_bench.client import (
    ProviderError,
    detect_providers,
    list_models,
    match_requested_models,
    resolve_provider,
    select_default_models,
)
from local_ai_bench.demo import DEMO_MODELS
from local_ai_bench.prompts import RECOMMENDED_MODELS, filter_prompts
from local_ai_bench.reports import write_reports
from local_ai_bench.runner import run_benchmark


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="local-ai-bench",
        description=(
            "Benchmark local LLMs through Ollama, LM Studio, or any OpenAI-compatible server. "
            "Measures tokens/sec, time-to-first-token, latency, and objective accuracy."
        ),
    )
    parser.add_argument("--demo", action="store_true", help="Run the full pipeline with simulated model replies.")
    parser.add_argument(
        "--provider",
        choices=["auto", "ollama", "lmstudio"],
        default="auto",
        help="Which local server to use. Default: auto-detect Ollama, then LM Studio.",
    )
    parser.add_argument("--base-url", help="Override the OpenAI-compatible base URL, e.g. http://localhost:11434/v1")
    parser.add_argument("--models", help="Comma-separated model names. Default: recommended models that are installed.")
    parser.add_argument("--list-models", action="store_true", help="List models on the detected server and exit.")
    parser.add_argument("--categories", help="Comma-separated category ids to run.")
    parser.add_argument("--prompts", help="Comma-separated prompt ids to run.")
    parser.add_argument("--timeout", type=float, default=120.0, help="Per-request timeout in seconds.")
    parser.add_argument("--max-tokens", type=int, default=None, help="Override max tokens for every prompt.")
    parser.add_argument("--temperature", type=float, default=0.0, help="Sampling temperature. Default 0 for repeatability.")
    parser.add_argument("--no-warmup", action="store_true", help="Skip the untimed warmup request for each model.")
    parser.add_argument("--output-dir", default=".", help="Where to write BENCHMARK_RESULTS.md and report.html.")
    parser.add_argument("--results-dir", default="results", help="Where to write raw JSON results.")
    parser.add_argument(
        "--live-hardware",
        action="store_true",
        help="In demo mode, stamp the current machine instead of the RTX 5080 sample profile.",
    )
    parser.add_argument("--version", action="version", version=f"local-ai-bench {__version__}")
    return parser


def _split_csv(value: str | None) -> list[str] | None:
    if not value:
        return None
    return [item.strip() for item in value.split(",") if item.strip()]


def _print(message: str) -> None:
    print(message, flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    output_dir = Path(args.output_dir)
    results_dir = Path(args.results_dir)
    prompts = filter_prompts(_split_csv(args.categories), _split_csv(args.prompts))
    if not prompts:
        _print("No prompts matched the given --categories / --prompts filters.")
        return 2

    recommended_ids = [item["id"] for item in RECOMMENDED_MODELS]
    requested = _split_csv(args.models)

    try:
        if args.demo:
            models = requested or list(DEMO_MODELS)
            provider_name = "demo"
            base_url = None
            if args.list_models:
                for name in models:
                    _print(name)
                return 0
            _print("Demo mode: simulating model replies, grading, metrics, and reports.")
        else:
            provider = resolve_provider(args.provider, args.base_url)
            provider_name = provider["name"]
            base_url = provider["base_url"]
            available = list_models(base_url)
            _print(f"Connected to {provider_name} at {base_url}")
            if args.list_models:
                if not available:
                    _print("No models are installed on this server.")
                    return 1
                for name in available:
                    _print(name)
                return 0
            if not available:
                _print("The server is running, but no models are installed.")
                _print("Pull a starter model, for example: ollama pull llama3.1:8b")
                return 1
            if requested:
                models = match_requested_models(available, requested)
            else:
                models = select_default_models(available, recommended_ids)
            _print("Models: " + ", ".join(models))

        result = run_benchmark(
            models=models,
            prompts=prompts,
            demo=args.demo,
            base_url=base_url,
            provider_name=provider_name,
            timeout=args.timeout,
            max_tokens=args.max_tokens,
            temperature=args.temperature,
            warmup=not args.no_warmup,
            sample_hardware=args.demo and not args.live_hardware,
            progress=_print,
        )
        paths = write_reports(result, output_dir=output_dir, results_dir=results_dir)
    except ProviderError as exc:
        _print(str(exc))
        if not args.demo:
            found = detect_providers()
            if not found:
                _print("Tip: start Ollama or LM Studio, or run: python -m local_ai_bench --demo")
        return 1

    _print("")
    _print("Wrote:")
    _print(f"  {paths['markdown']}")
    _print(f"  {paths['html']}")
    _print(f"  {paths['json']}")
    winner = (result.get("winners") or {}).get("overall") or {}
    if winner:
        _print(
            f"Winner: {winner.get('model')} "
            f"({winner.get('accuracy_pct')}% accuracy, {winner.get('avg_tokens_per_second')} tok/s)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

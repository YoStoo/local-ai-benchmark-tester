from pathlib import Path

from local_ai_bench.reports import render_html, render_markdown, write_reports
from local_ai_bench.runner import run_benchmark


def _demo_result():
    return run_benchmark(
        models=["llama3.1:8b", "qwen2.5:14b"],
        demo=True,
        sample_hardware=True,
        warmup=False,
    )


def test_markdown_report_contains_tables_and_hardware():
    result = _demo_result()
    markdown = render_markdown(result)
    assert "# Local AI Speed & Accuracy Benchmark" in markdown
    assert "Demo run" in markdown
    assert "AMD Ryzen 7 9800X3D" in markdown
    assert "RTX 5080" in markdown
    assert "| Model | Accuracy % |" in markdown
    assert "Category winners" in markdown
    assert "llama3.1:8b" in markdown
    assert "qwen2.5:14b" in markdown


def test_html_report_is_self_contained_with_charts():
    result = _demo_result()
    html = render_html(result)
    assert "<svg" in html
    assert "Speed vs accuracy" in html
    assert "llama3.1:8b" in html
    assert "cdn." not in html.lower()
    assert "<script src=" not in html.lower()


def test_html_report_includes_theme_toggle_and_persistence():
    result = _demo_result()
    html = render_html(result)
    assert 'id="theme-toggle"' in html
    assert "icon-sun" in html
    assert "icon-moon" in html
    assert 'localStorage.getItem("local-ai-bench-theme")' in html
    assert 'localStorage.setItem(storageKey, theme)' in html
    assert "prefers-color-scheme: light" in html
    assert 'html[data-theme="light"]' in html
    assert 'html[data-theme="dark"]' in html
    assert "chart-bg" in html
    assert "series-0" in html


def test_write_reports_creates_markdown_html_and_json(tmp_path: Path):
    result = _demo_result()
    paths = write_reports(result, output_dir=tmp_path, results_dir=tmp_path / "results")
    assert paths["markdown"].exists()
    assert paths["html"].exists()
    assert paths["json"].exists()
    assert paths["latest_json"].exists()
    text = paths["markdown"].read_text(encoding="utf-8")
    assert "Leaderboard" in text

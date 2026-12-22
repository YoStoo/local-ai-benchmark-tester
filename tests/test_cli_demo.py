from pathlib import Path

from local_ai_bench.cli import main
from local_ai_bench.hardware import capture_hardware


def test_hardware_capture_has_core_fields():
    snapshot = capture_hardware()
    for key in ("cpu", "os", "python", "hardware_source"):
        assert key in snapshot
    assert snapshot["hardware_source"] == "live_capture"


def test_demo_cli_writes_reports(tmp_path: Path):
    output_dir = tmp_path / "out"
    results_dir = tmp_path / "results"
    code = main(
        [
            "--demo",
            "--models",
            "llama3.1:8b,mistral:7b",
            "--prompts",
            "it-02,logic-02,json-01,code-02",
            "--output-dir",
            str(output_dir),
            "--results-dir",
            str(results_dir),
        ]
    )
    assert code == 0
    assert (output_dir / "BENCHMARK_RESULTS.md").exists()
    assert (output_dir / "report.html").exists()
    assert (results_dir / "latest.json").exists()
    markdown = (output_dir / "BENCHMARK_RESULTS.md").read_text(encoding="utf-8")
    assert "Leaderboard" in markdown
    html = (output_dir / "report.html").read_text(encoding="utf-8")
    assert "Local AI Speed" in html

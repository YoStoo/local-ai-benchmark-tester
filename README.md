# Local AI Speed & Accuracy Tester

A Python command-line tool that benchmarks **local AI models** running in **Ollama** or **LM Studio** (or any OpenAI-compatible local server). It measures how **fast** each model is and automatically grades how **accurate** it is, then builds clean comparison reports you can open in a browser or share on GitHub.

> This is a local tool, not a hosted website. It runs on your own computer so the results reflect your real hardware, for example an NVIDIA RTX 5080 (16 GB VRAM), AMD Ryzen 7 9800X3D, and 32 GB DDR5.

## What it does

- **Auto-detects** Ollama (`http://localhost:11434/v1`) or LM Studio (`http://localhost:1234/v1`) and lists the models installed there.
- **Runs the same 20-prompt test on every model**, across 4 categories:
  1. **IT Troubleshooting**: Kernel-Power reboots, DNS failures, inode exhaustion, Docker exits, VPN routing
  2. **Python/Bash Coding**: log parsing, duplicate IPs, ERROR counts, secret redaction, listening PIDs
  3. **Structured JSON Extraction**: tickets, GPU inventory, CVEs, change windows, error bursts
  4. **Logic/Reasoning**: SLA math, subnet hosts, backup windows, failing layers, deploy order
- **Grades answers automatically** with objective, repeatable checks: keyword groups, regular expressions, JSON schema and field checks, Python unit tests run in a sandbox subprocess, and exact `ANSWER:` checks for logic questions.
- **Times every answer**:
  - **Time to first token (TTFT)**: how long before the model starts responding
  - **Tokens per second**: how fast it generates text
  - **Total and p95 latency**
- **Records accuracy** overall and per category.
- **Stamps the hardware** into every report (GPU via `nvidia-smi` when available, plus CPU, RAM, and OS).

## Reports it generates

| File | What it is |
| --- | --- |
| [`BENCHMARK_RESULTS.md`](BENCHMARK_RESULTS.md) | GitHub-ready Markdown tables: leaderboard, category winners, accuracy by category, and per-prompt results |
| [`report.html`](report.html) | Self-contained, interactive browser report with speed-vs-accuracy charts and a **Dark / Light mode** toggle |
| `results/latest.json` | Raw graded results for reproducibility |

**Sample output:** open [`examples/report.html`](examples/report.html) in any browser to see the interactive report (use the sun/moon button to switch themes), or view [`examples/BENCHMARK_RESULTS.md`](examples/BENCHMARK_RESULTS.md). The files at the repo root are the same sample. These are **demo results with simulated replies and timings**, included so you can see the output format right away. Run a live benchmark on your own machine to replace them with real numbers.

## Quick start

### 1. Install Python and a local model server

- Install **Python 3.10 or newer** from [python.org](https://www.python.org/downloads/) (on Windows, tick **Add python.exe to PATH**).
- Install **[Ollama](https://ollama.com/download)** or **[LM Studio](https://lmstudio.ai)** and download a few models. You only need one of these servers.
- Clone this repository and open a terminal in the project folder.

Starter models that fit comfortably in 16 GB of VRAM:

| Model | Why it is on the list | Ollama pull command |
| --- | --- | --- |
| `llama3.1:8b` | Fast daily driver | `ollama pull llama3.1:8b` |
| `qwen2.5:14b` | Stronger coding and JSON; still fits 16 GB | `ollama pull qwen2.5:14b` |
| `mistral:7b` | Small speed baseline | `ollama pull mistral:7b` |
| `gemma2:9b` | Solid structured output | `ollama pull gemma2:9b` |

With Ollama, leave the app running. With LM Studio, open the **Local Server** tab and start the server on port **1234**.

### 2. Run the benchmark

**Windows (PowerShell):**

```powershell
./run_benchmark.ps1
```

If PowerShell blocks the script, run `powershell -ExecutionPolicy Bypass -File .\run_benchmark.ps1` instead. The launcher creates a `.venv`, installs the tool, finds Ollama or LM Studio, picks the recommended models that are installed, runs all 20 prompts, and writes the reports.

**macOS / Linux:**

```bash
python3 -m pip install -e .
python3 -m local_ai_bench
```

Or use the bash launcher: `chmod +x run_benchmark.sh && ./run_benchmark.sh`

When it finishes, open `report.html` in your browser and check `BENCHMARK_RESULTS.md` for the tables.

### Demo mode (no GPU or model server required)

Demo mode runs the full pipeline (grading, metrics, Markdown, HTML, and JSON reports) with simulated model replies and timings, so you can try it on any machine:

```powershell
./run_benchmark.ps1 --demo
```

```bash
python3 -m local_ai_bench --demo
```

### Useful flags

```bash
# See which models the server currently has
python -m local_ai_bench --list-models

# Force Ollama or LM Studio
python -m local_ai_bench --provider ollama
python -m local_ai_bench --provider lmstudio

# Choose models yourself
python -m local_ai_bench --models llama3.1:8b,qwen2.5:14b

# Custom OpenAI-compatible URL
python -m local_ai_bench --base-url http://localhost:11434/v1 --models llama3.1:8b
```

Flags also work after the launcher name, for example `./run_benchmark.ps1 --models llama3.1:8b,mistral:7b`.

## How a live run works

1. Auto-detect Ollama at `http://localhost:11434/v1`, then LM Studio at `http://localhost:1234/v1`.
2. List installed models, or use the names you pass with `--models`.
3. Capture CPU, RAM, OS, and GPU (`nvidia-smi` when available).
4. Send each prompt at temperature 0 and stream the reply so TTFT is measured for real.
5. Grade the reply with that prompt's objective checker.
6. Write `BENCHMARK_RESULTS.md`, `report.html`, and `results/latest.json`.

Close other GPU-heavy apps before a live run so tokens/sec stays comparable.

## Publish results on GitHub

After a live run on your PC:

```bash
git add BENCHMARK_RESULTS.md report.html results/latest.json
git commit -m "Add local LLM benchmark results"
git push
```

Keep `results/latest.json` if you want the raw numbers in the repo. Timestamped JSON files stay local unless you choose to add them.

## Project layout

```
local_ai_bench/     CLI, model client, graders, metrics, report generator
tests/              Automated tests for grading, metrics, reports, and the CLI
examples/           Sample demo reports (report.html, BENCHMARK_RESULTS.md, latest.json)
results/            Raw JSON from each run
run_benchmark.ps1   Windows launcher
run_benchmark.sh    Bash launcher
```

Running the tool needs only Python 3.10+. Tests use pytest:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Notes

- Python coding answers are executed in a short-lived subprocess with a timeout. Run this tool only on models and prompts you trust.
- If a server does not stream, the tool falls back to a normal completion and records TTFT as the full latency.
- Token counts use the API `usage` block when the server provides it. Otherwise a deterministic estimator is used and marked in the JSON.

## License

MIT

# Local AI Speed & Accuracy Benchmark

Generated: `2026-12-22T23:34:29+00:00`  
Tool: `local-ai-bench 1.0.0`  
Provider: `demo`

> **Demo run.** Model replies and timings in this file are simulated so the
> report pipeline can be checked without a local GPU. Re-run on the target PC
> for live Ollama or LM Studio numbers.

## Hardware

- **CPU:** AMD Ryzen 7 9800X3D
- **RAM:** 32 GB DDR5
- **GPU:** NVIDIA GeForce RTX 5080 (16.0 GB VRAM)
- **OS:** Windows 11 Pro
- **Python:** 3.12.3
- **Hardware source:** sample_profile

## Overall winner

**qwen2.5:14b** — accuracy 100.0%, 62.22 tok/s.

## Leaderboard

| Model | Accuracy % | Pass rate % | Avg tok/s | Avg TTFT (s) | Avg latency (s) | p95 latency (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| qwen2.5:14b | 100.00 | 100.00 | 62.22 | 0.149 | 0.636 | 1.678 |
| llama3.1:8b | 86.25 | 85.00 | 118.70 | 0.094 | 0.342 | 0.913 |
| gemma2:9b | 84.07 | 80.00 | 98.39 | 0.107 | 0.382 | 1.065 |
| mistral:7b | 67.30 | 60.00 | 133.62 | 0.084 | 0.225 | 0.437 |

## Category winners

| Category | Winner | Accuracy % | Avg tok/s |
| --- | --- | ---: | ---: |
| IT Troubleshooting | qwen2.5:14b | 100.00 | 60.82 |
| Python/Bash Coding | qwen2.5:14b | 100.00 | 62.72 |
| Structured JSON Extraction | llama3.1:8b | 100.00 | 118.76 |
| Logic/Reasoning | qwen2.5:14b | 100.00 | 63.50 |

## Accuracy by category

| Model | IT Troubleshooting | Python/Bash Coding | Structured JSON Extraction | Logic/Reasoning |
| --- | ---: | ---: | ---: | ---: |
| qwen2.5:14b | 100.00 | 100.00 | 100.00 | 100.00 |
| llama3.1:8b | 80.00 | 85.00 | 100.00 | 80.00 |
| gemma2:9b | 80.00 | 86.67 | 89.60 | 80.00 |
| mistral:7b | 64.00 | 70.00 | 75.20 | 60.00 |

## Per-prompt results

| Model | Prompt | Category | Result | Score | tok/s | TTFT (s) | Latency (s) |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| llama3.1:8b | `it-01` Kernel-Power Event ID 41 under GPU load | IT Troubleshooting | PASS | 1.00 | 120.53 | 0.084 | 0.989 |
| llama3.1:8b | `it-02` IP works, hostnames fail | IT Troubleshooting | PASS | 1.00 | 119.05 | 0.080 | 0.483 |
| llama3.1:8b | `it-03` Disk writes fail while df -h looks fine | IT Troubleshooting | FAIL | 0.00 | 113.11 | 0.103 | 0.386 |
| llama3.1:8b | `it-04` Docker container exits immediately | IT Troubleshooting | PASS | 1.00 | 120.16 | 0.099 | 0.632 |
| llama3.1:8b | `it-05` VPN connected, internal host unreachable | IT Troubleshooting | PASS | 1.00 | 123.92 | 0.084 | 0.512 |
| llama3.1:8b | `code-01` Parse an auth log line | Python/Bash Coding | PASS | 1.00 | 116.40 | 0.085 | 0.909 |
| llama3.1:8b | `code-02` Find duplicate IP addresses | Python/Bash Coding | PASS | 1.00 | 120.39 | 0.092 | 0.424 |
| llama3.1:8b | `code-03` Count ERROR lines in a log | Python/Bash Coding | PASS | 1.00 | 117.48 | 0.078 | 0.146 |
| llama3.1:8b | `code-04` Redact API-style secrets | Python/Bash Coding | FAIL | 0.25 | 118.29 | 0.109 | 0.219 |
| llama3.1:8b | `code-05` Find the PID listening on port 8080 | Python/Bash Coding | PASS | 1.00 | 117.96 | 0.074 | 0.270 |
| llama3.1:8b | `json-01` Extract an incident ticket from email | Structured JSON Extraction | PASS | 1.00 | 113.81 | 0.099 | 0.178 |
| llama3.1:8b | `json-02` Normalize a GPU inventory blurb | Structured JSON Extraction | PASS | 1.00 | 120.92 | 0.103 | 0.177 |
| llama3.1:8b | `json-03` Extract CVE advisory fields | Structured JSON Extraction | PASS | 1.00 | 120.55 | 0.112 | 0.120 |
| llama3.1:8b | `json-04` Parse a change-window request | Structured JSON Extraction | PASS | 1.00 | 114.69 | 0.095 | 0.121 |
| llama3.1:8b | `json-05` Summarize a short error burst | Structured JSON Extraction | PASS | 1.00 | 123.85 | 0.096 | 0.129 |
| llama3.1:8b | `logic-01` 99.9% monthly downtime budget | Logic/Reasoning | FAIL | 0.00 | 118.17 | 0.095 | 0.205 |
| llama3.1:8b | `logic-02` Usable hosts in a /27 | Logic/Reasoning | PASS | 1.00 | 112.55 | 0.093 | 0.218 |
| llama3.1:8b | `logic-03` Pick the valid backup window | Logic/Reasoning | PASS | 1.00 | 123.44 | 0.095 | 0.233 |
| llama3.1:8b | `logic-04` Isolate the failing layer | Logic/Reasoning | PASS | 1.00 | 118.92 | 0.111 | 0.262 |
| llama3.1:8b | `logic-05` Valid deploy order | Logic/Reasoning | PASS | 1.00 | 119.74 | 0.101 | 0.235 |
| qwen2.5:14b | `it-01` Kernel-Power Event ID 41 under GPU load | IT Troubleshooting | PASS | 1.00 | 65.59 | 0.147 | 1.809 |
| qwen2.5:14b | `it-02` IP works, hostnames fail | IT Troubleshooting | PASS | 1.00 | 57.19 | 0.155 | 0.994 |
| qwen2.5:14b | `it-03` Disk writes fail while df -h looks fine | IT Troubleshooting | PASS | 1.00 | 57.33 | 0.148 | 0.846 |
| qwen2.5:14b | `it-04` Docker container exits immediately | IT Troubleshooting | PASS | 1.00 | 62.08 | 0.160 | 1.191 |
| qwen2.5:14b | `it-05` VPN connected, internal host unreachable | IT Troubleshooting | PASS | 1.00 | 61.90 | 0.157 | 1.013 |
| qwen2.5:14b | `code-01` Parse an auth log line | Python/Bash Coding | PASS | 1.00 | 63.31 | 0.155 | 1.671 |
| qwen2.5:14b | `code-02` Find duplicate IP addresses | Python/Bash Coding | PASS | 1.00 | 67.69 | 0.147 | 0.738 |
| qwen2.5:14b | `code-03` Count ERROR lines in a log | Python/Bash Coding | PASS | 1.00 | 62.32 | 0.161 | 0.322 |
| qwen2.5:14b | `code-04` Redact API-style secrets | Python/Bash Coding | PASS | 1.00 | 60.38 | 0.160 | 0.441 |
| qwen2.5:14b | `code-05` Find the PID listening on port 8080 | Python/Bash Coding | PASS | 1.00 | 59.91 | 0.156 | 0.539 |
| qwen2.5:14b | `json-01` Extract an incident ticket from email | Structured JSON Extraction | PASS | 1.00 | 65.41 | 0.140 | 0.277 |
| qwen2.5:14b | `json-02` Normalize a GPU inventory blurb | Structured JSON Extraction | PASS | 1.00 | 61.96 | 0.133 | 0.279 |
| qwen2.5:14b | `json-03` Extract CVE advisory fields | Structured JSON Extraction | PASS | 1.00 | 60.28 | 0.153 | 0.170 |
| qwen2.5:14b | `json-04` Parse a change-window request | Structured JSON Extraction | PASS | 1.00 | 56.31 | 0.160 | 0.214 |
| qwen2.5:14b | `json-05` Summarize a short error burst | Structured JSON Extraction | PASS | 1.00 | 65.34 | 0.162 | 0.224 |
| qwen2.5:14b | `logic-01` 99.9% monthly downtime budget | Logic/Reasoning | PASS | 1.00 | 63.82 | 0.134 | 0.416 |
| qwen2.5:14b | `logic-02` Usable hosts in a /27 | Logic/Reasoning | PASS | 1.00 | 56.55 | 0.162 | 0.409 |
| qwen2.5:14b | `logic-03` Pick the valid backup window | Logic/Reasoning | PASS | 1.00 | 67.48 | 0.129 | 0.381 |
| qwen2.5:14b | `logic-04` Isolate the failing layer | Logic/Reasoning | PASS | 1.00 | 64.31 | 0.130 | 0.410 |
| qwen2.5:14b | `logic-05` Valid deploy order | Logic/Reasoning | PASS | 1.00 | 65.33 | 0.142 | 0.387 |
| mistral:7b | `it-01` Kernel-Power Event ID 41 under GPU load | IT Troubleshooting | FAIL | 0.20 | 135.46 | 0.098 | 0.230 |
| mistral:7b | `it-02` IP works, hostnames fail | IT Troubleshooting | PASS | 1.00 | 137.66 | 0.082 | 0.430 |
| mistral:7b | `it-03` Disk writes fail while df -h looks fine | IT Troubleshooting | PASS | 1.00 | 137.99 | 0.076 | 0.366 |
| mistral:7b | `it-04` Docker container exits immediately | IT Troubleshooting | PASS | 1.00 | 129.59 | 0.070 | 0.564 |
| mistral:7b | `it-05` VPN connected, internal host unreachable | IT Troubleshooting | FAIL | 0.00 | 128.44 | 0.089 | 0.230 |
| mistral:7b | `code-01` Parse an auth log line | Python/Bash Coding | FAIL | 0.00 | 130.83 | 0.093 | 0.192 |
| mistral:7b | `code-02` Find duplicate IP addresses | Python/Bash Coding | PASS | 1.00 | 137.39 | 0.080 | 0.371 |
| mistral:7b | `code-03` Count ERROR lines in a log | Python/Bash Coding | FAIL | 0.50 | 132.30 | 0.081 | 0.126 |
| mistral:7b | `code-04` Redact API-style secrets | Python/Bash Coding | PASS | 1.00 | 132.96 | 0.098 | 0.226 |
| mistral:7b | `code-05` Find the PID listening on port 8080 | Python/Bash Coding | PASS | 1.00 | 135.63 | 0.090 | 0.259 |
| mistral:7b | `json-01` Extract an incident ticket from email | Structured JSON Extraction | PASS | 1.00 | 127.63 | 0.100 | 0.170 |
| mistral:7b | `json-02` Normalize a GPU inventory blurb | Structured JSON Extraction | FAIL | 0.00 | 134.80 | 0.062 | 0.085 |
| mistral:7b | `json-03` Extract CVE advisory fields | Structured JSON Extraction | PASS | 1.00 | 131.44 | 0.096 | 0.104 |
| mistral:7b | `json-04` Parse a change-window request | Structured JSON Extraction | PASS | 1.00 | 136.24 | 0.085 | 0.107 |
| mistral:7b | `json-05` Summarize a short error burst | Structured JSON Extraction | FAIL | 0.76 | 136.78 | 0.086 | 0.115 |
| mistral:7b | `logic-01` 99.9% monthly downtime budget | Logic/Reasoning | PASS | 1.00 | 136.76 | 0.086 | 0.218 |
| mistral:7b | `logic-02` Usable hosts in a /27 | Logic/Reasoning | PASS | 1.00 | 137.21 | 0.085 | 0.187 |
| mistral:7b | `logic-03` Pick the valid backup window | Logic/Reasoning | FAIL | 0.00 | 126.22 | 0.067 | 0.162 |
| mistral:7b | `logic-04` Isolate the failing layer | Logic/Reasoning | FAIL | 0.00 | 136.85 | 0.076 | 0.171 |
| mistral:7b | `logic-05` Valid deploy order | Logic/Reasoning | PASS | 1.00 | 130.17 | 0.072 | 0.195 |
| gemma2:9b | `it-01` Kernel-Power Event ID 41 under GPU load | IT Troubleshooting | PASS | 1.00 | 95.15 | 0.095 | 1.241 |
| gemma2:9b | `it-02` IP works, hostnames fail | IT Troubleshooting | PASS | 1.00 | 100.26 | 0.111 | 0.590 |
| gemma2:9b | `it-03` Disk writes fail while df -h looks fine | IT Troubleshooting | PASS | 1.00 | 101.17 | 0.114 | 0.509 |
| gemma2:9b | `it-04` Docker container exits immediately | IT Troubleshooting | FAIL | 0.00 | 100.76 | 0.107 | 0.316 |
| gemma2:9b | `it-05` VPN connected, internal host unreachable | IT Troubleshooting | PASS | 1.00 | 101.93 | 0.098 | 0.618 |
| gemma2:9b | `code-01` Parse an auth log line | Python/Bash Coding | PASS | 1.00 | 101.91 | 0.114 | 1.056 |
| gemma2:9b | `code-02` Find duplicate IP addresses | Python/Bash Coding | PASS | 1.00 | 96.86 | 0.099 | 0.511 |
| gemma2:9b | `code-03` Count ERROR lines in a log | Python/Bash Coding | PASS | 1.00 | 91.32 | 0.123 | 0.211 |
| gemma2:9b | `code-04` Redact API-style secrets | Python/Bash Coding | PASS | 1.00 | 98.26 | 0.094 | 0.267 |
| gemma2:9b | `code-05` Find the PID listening on port 8080 | Python/Bash Coding | FAIL | 0.33 | 99.18 | 0.097 | 0.187 |
| gemma2:9b | `json-01` Extract an incident ticket from email | Structured JSON Extraction | PASS | 1.00 | 95.90 | 0.102 | 0.195 |
| gemma2:9b | `json-02` Normalize a GPU inventory blurb | Structured JSON Extraction | PASS | 1.00 | 100.11 | 0.117 | 0.207 |
| gemma2:9b | `json-03` Extract CVE advisory fields | Structured JSON Extraction | FAIL | 0.48 | 93.04 | 0.114 | 0.125 |
| gemma2:9b | `json-04` Parse a change-window request | Structured JSON Extraction | PASS | 1.00 | 96.21 | 0.102 | 0.133 |
| gemma2:9b | `json-05` Summarize a short error burst | Structured JSON Extraction | PASS | 1.00 | 99.45 | 0.101 | 0.141 |
| gemma2:9b | `logic-01` 99.9% monthly downtime budget | Logic/Reasoning | PASS | 1.00 | 94.96 | 0.114 | 0.303 |
| gemma2:9b | `logic-02` Usable hosts in a /27 | Logic/Reasoning | PASS | 1.00 | 102.20 | 0.126 | 0.263 |
| gemma2:9b | `logic-03` Pick the valid backup window | Logic/Reasoning | PASS | 1.00 | 100.39 | 0.110 | 0.279 |
| gemma2:9b | `logic-04` Isolate the failing layer | Logic/Reasoning | PASS | 1.00 | 102.99 | 0.095 | 0.270 |
| gemma2:9b | `logic-05` Valid deploy order | Logic/Reasoning | FAIL | 0.00 | 95.68 | 0.104 | 0.208 |

## Methodology

- Each prompt is sent at temperature 0 to a local OpenAI-compatible `/v1/chat/completions` endpoint.
- Time-to-first-token (TTFT) is measured from request start to the first streamed content token.
- Tokens/sec uses completion tokens divided by generation time after TTFT.
- Token counts come from API `usage` when present; otherwise a deterministic estimator is used.
- Accuracy is the mean grader score. A prompt passes when the objective checks succeed.
- Graders use keyword groups, regular expressions, JSON schema + field checks, Python unit tests, or exact final answers.
- Category and overall winners rank by accuracy, then by tokens/sec.

Raw JSON for this run is stored under `results/`.

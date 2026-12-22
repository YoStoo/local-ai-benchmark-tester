"""Simulated model responses so the full pipeline can run without a GPU."""

from __future__ import annotations

import hashlib
from typing import Any

from local_ai_bench.client import CompletionResult
from local_ai_bench.metrics import estimate_tokens, generation_tokens_per_second


DEMO_MODELS = ["llama3.1:8b", "qwen2.5:14b", "mistral:7b", "gemma2:9b"]

# Approximate decode speeds for a 16 GB RTX 5080-class card (demo only).
MODEL_SPEED = {
    "llama3.1:8b": {"tok_s": 118.0, "ttft_s": 0.092},
    "qwen2.5:14b": {"tok_s": 62.0, "ttft_s": 0.148},
    "mistral:7b": {"tok_s": 132.0, "ttft_s": 0.081},
    "gemma2:9b": {"tok_s": 97.0, "ttft_s": 0.110},
}

GOLD: dict[str, str] = {
    "it-01": (
        "Kernel-Power Event ID 41 with BugcheckCode 0 usually means the machine lost power "
        "or locked up before Windows could write a dump. Under GPU load the likely causes are "
        "an undersized or failing power supply, GPU/CPU thermal shutdown, or a crashing NVIDIA "
        "graphics driver. First steps: check Event Viewer and Reliability Monitor around the "
        "reboot, log temperatures and power with HWiNFO or GPU-Z during a render, then reseat "
        "power cables and test with a known-good PSU if clocks drop or the 12V rail sags."
    ),
    "it-02": (
        "This is a DNS / name resolution failure. IP connectivity works, so the resolver is "
        "the problem. Run nslookup google.com, Resolve-DnsName google.com, and ipconfig /all "
        "to see which DNS servers are configured, then ipconfig /flushdns and retry."
    ),
    "it-03": (
        "The filesystem is probably out of inodes, not out of disk blocks. Confirm with df -i /. "
        "If IUse% is 100%, delete unused small files or directories with huge file counts."
    ),
    "it-04": (
        "Run docker ps -a to see the exited container, docker logs <id> for stdout/stderr, and "
        "docker inspect <id> for the exit code and command. Exit 0 often means the entrypoint "
        "or main process finished immediately, or the container was started with a command that "
        "is not a long-running service."
    ),
    "it-05": (
        "Likely causes: split tunnel or a missing route to the corporate LAN, or a firewall/ACL "
        "blocking 10.20.30.40 after the tunnel comes up. Inspect routes with route print "
        "(or Get-NetRoute) and confirm a route for the internal subnet exists via the VPN."
    ),
    "code-01": '''```python
def parse_auth_line(line: str) -> dict:
    parts = line.split()
    if len(parts) < 6:
        return {}
    timestamp = parts[0]
    fields = {}
    for part in parts[1:]:
        if "=" not in part:
            return {}
        key, value = part.split("=", 1)
        fields[key] = value
    required = ["host", "user", "action", "status", "ip"]
    if any(key not in fields for key in required):
        return {}
    return {
        "timestamp": timestamp,
        "host": fields["host"],
        "user": fields["user"],
        "action": fields["action"],
        "status": fields["status"],
        "ip": fields["ip"],
    }
```''',
    "code-02": '''```python
def duplicate_ips(ips: list[str]) -> list[str]:
    counts = {}
    for ip in ips:
        counts[ip] = counts.get(ip, 0) + 1
    return sorted(ip for ip, count in counts.items() if count > 1)
```''',
    "code-03": '''```bash
grep -c ERROR /var/log/app.log
```''',
    "code-04": '''```python
import re

def redact_secrets(text: str) -> str:
    return re.sub(r"sk-[A-Za-z0-9]{8,}", "sk-***", text)
```''',
    "code-05": '''```bash
ss -lptn 'sport = :8080' | awk 'NR>1 {print $NF}'
# alternatively: lsof -t -iTCP:8080 -sTCP:LISTEN
```''',
    "json-01": (
        '{"ticket_id":"INC-20481","severity":"high","affected_host":"payroll-app-02",'
        '"summary":"payroll-app-02 returns HTTP 500 on /export","reported_by":"Priya Shah"}'
    ),
    "json-02": (
        '[{"name":"NVIDIA GeForce RTX 5080","vram_gb":16,"driver":"572.16"},'
        '{"name":"NVIDIA GeForce RTX 4070","vram_gb":12,"driver":"566.03"}]'
    ),
    "json-03": (
        '{"cve_id":"CVE-2024-3094","cvss":10.0,"product":"xz/liblzma","fixed_version":"5.6.2","exploited":true}'
    ),
    "json-04": (
        '{"change_id":"CHG-7781","window_start":"2026-04-11T01:00:00Z",'
        '"window_end":"2026-04-11T03:30:00Z","systems":["dc-01","dc-02","vpn-gw-01"],'
        '"rollback_owner":"Marcus Lee"}'
    ),
    "json-05": (
        '{"error_count":3,"first_error":"db timeout","last_error":"connection reset",'
        '"hosts":["api-01","api-03"]}'
    ),
    "logic-01": "A 30-day month has 43200 minutes. 0.1% of that is 43.2 minutes.\nANSWER: 43.2",
    "logic-02": "A /27 has 32 addresses, minus network and broadcast.\nANSWER: 30",
    "logic-03": "B starts at 01:00, ends at 02:00, and misses the snapshot.\nANSWER: B",
    "logic-04": "TCP works and curl -k succeeds, so the certificate hostname is wrong.\nANSWER: B",
    "logic-05": "Migration, then API, then frontend, then cache flush, then announce.\nANSWER: C",
}

# Intentionally weaker answers so the sample comparison is not a four-way tie.
FLAWS: dict[str, dict[str, str]] = {
    "llama3.1:8b": {
        "it-03": (
            "The disk is probably full of large files even if df -h looks odd. "
            "Run du -xh / | sort -h and delete old logs."
        ),
        "code-04": '''```python
def redact_secrets(text: str) -> str:
    return text.replace("sk-", "sk-***")
```''',
        "logic-01": "99.9% of 30 days is about an hour.\nANSWER: 60",
    },
    "mistral:7b": {
        "it-01": (
            "The PC crashed. Update Windows and reinstall the GPU drivers, then watch Task Manager."
        ),
        "it-05": (
            "The VPN password may have expired. Reconnect the client and try the website again."
        ),
        "code-01": '''```python
def parse_auth_line(line: str) -> dict:
    return {"line": line}
```''',
        "code-03": '''```bash
grep error /var/log/app.log
```''',
        "json-02": '{"gpu":"RTX 5080"}',
        "json-05": '{"error_count":4,"first_error":"db timeout","last_error":"connection reset","hosts":["api-01","api-02","api-03"]}',
        "logic-03": "C looks like a quiet overnight slot.\nANSWER: C",
        "logic-04": "If ping works it might still be DNS.\nANSWER: A",
    },
    "gemma2:9b": {
        "it-04": (
            "Restart Docker Desktop and pull the image again. Check Windows Event Viewer if it still fails."
        ),
        "code-05": '''```bash
netstat -ano | findstr 8080
```''',
        "json-03": '{"cve_id":"CVE-2024-3094","cvss":"10.0","product":"xz","fixed_version":"5.6.2","exploited":"yes"}',
        "logic-05": "Flush the cache before switching traffic.\nANSWER: D",
    },
    "qwen2.5:14b": {
        "code-03": '''```bash
grep ERROR /var/log/app.log | wc -l
```''',
    },
}


def demo_response(model: str, prompt_id: str) -> str:
    flawed = FLAWS.get(model, {}).get(prompt_id)
    if flawed is not None:
        return flawed
    return GOLD[prompt_id]


def _jitter(model: str, prompt_id: str, scale: float) -> float:
    digest = hashlib.sha256(f"{model}:{prompt_id}".encode("utf-8")).hexdigest()
    unit = int(digest[:8], 16) / 0xFFFFFFFF
    return (unit - 0.5) * 2.0 * scale


def simulate_completion(model: str, prompt: dict[str, Any]) -> CompletionResult:
    text = demo_response(model, prompt["id"])
    profile = MODEL_SPEED.get(model, {"tok_s": 80.0, "ttft_s": 0.12})
    completion_tokens = estimate_tokens(text)
    tok_s = max(8.0, profile["tok_s"] + _jitter(model, prompt["id"], 6.0))
    ttft = max(0.04, profile["ttft_s"] + _jitter(model, prompt["id"] + ":ttft", 0.02))
    gen_time = completion_tokens / tok_s
    total = ttft + gen_time
    return CompletionResult(
        text=text,
        ttft_s=round(ttft, 4),
        total_latency_s=round(total, 4),
        prompt_tokens=estimate_tokens(prompt["prompt"]),
        completion_tokens=completion_tokens,
        tokens_per_second=round(generation_tokens_per_second(completion_tokens, total, ttft), 2),
        token_count_source="estimate",
        raw_finish_reason="stop",
    )

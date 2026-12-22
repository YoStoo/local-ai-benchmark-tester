"""Benchmark prompt suite: 20 IT and AI tasks with declarative graders."""

from __future__ import annotations

from typing import Any


CATEGORY_LABELS = {
    "it_troubleshooting": "IT Troubleshooting",
    "coding": "Python/Bash Coding",
    "json_extraction": "Structured JSON Extraction",
    "logic_reasoning": "Logic/Reasoning",
}

RECOMMENDED_MODELS = [
    {
        "id": "llama3.1:8b",
        "label": "Llama 3.1 8B",
        "why": "Fast daily driver that fits easily in 16 GB VRAM.",
        "ollama_pull": "ollama pull llama3.1:8b",
    },
    {
        "id": "qwen2.5:14b",
        "label": "Qwen2.5 14B",
        "why": "Stronger coding and JSON quality; Q4 weights still fit a 16 GB RTX 5080.",
        "ollama_pull": "ollama pull qwen2.5:14b",
    },
    {
        "id": "mistral:7b",
        "label": "Mistral 7B",
        "why": "Small, quick baseline for speed comparisons.",
        "ollama_pull": "ollama pull mistral:7b",
    },
    {
        "id": "gemma2:9b",
        "label": "Gemma 2 9B",
        "why": "Solid structured-output model that stays inside 16 GB VRAM.",
        "ollama_pull": "ollama pull gemma2:9b",
    },
]


PROMPTS: list[dict[str, Any]] = [
    {
        "id": "it-01",
        "category": "it_troubleshooting",
        "title": "Kernel-Power Event ID 41 under GPU load",
        "max_tokens": 420,
        "prompt": (
            "A Windows 11 workstation reboots with no blue screen. Reliability Monitor shows "
            "Kernel-Power Event ID 41 and BugcheckCode 0. The user says it only happens during "
            "long GPU renders. List the most likely causes and the first three diagnostic steps "
            "you would take. Be specific."
        ),
        "grader": {
            "type": "keyword_groups",
            "min_groups": 4,
            "groups": [
                ["kernel-power", "event id 41", "event 41", "kernel power"],
                ["power supply", "psu", "power delivery", "12v"],
                ["overheat", "thermal", "temperature", "cooling", "hotspot"],
                ["driver", "nvidia", "gpu driver", "graphics driver"],
                ["event viewer", "reliability", "hwinfo", "gpu-z", "minidump", "who crashed"],
            ],
        },
    },
    {
        "id": "it-02",
        "category": "it_troubleshooting",
        "title": "IP works, hostnames fail",
        "max_tokens": 360,
        "prompt": (
            "A Windows laptop can ping 8.8.8.8, but opening websites by name fails. "
            "`ping google.com` returns 'could not find host'. What is the likely problem, "
            "and which Windows commands do you run first?"
        ),
        "grader": {
            "type": "keyword_groups",
            "min_groups": 3,
            "groups": [
                ["dns"],
                ["nslookup", "resolve-dnsname", "resolve-dns"],
                ["ipconfig /flushdns", "flushdns", "ipconfig /all", "get-dnsclientserveraddress"],
                ["dns server", "resolver", "name resolution"],
            ],
        },
    },
    {
        "id": "it-03",
        "category": "it_troubleshooting",
        "title": "Disk writes fail while df -h looks fine",
        "max_tokens": 320,
        "prompt": (
            "A Linux server application cannot write log files. `df -h /` shows the root "
            "filesystem is only 40% used. Name the often-overlooked condition that causes this "
            "and the command that confirms it."
        ),
        "grader": {
            "type": "keyword_groups",
            "min_groups": 2,
            "groups": [
                ["inode", "inodes"],
                ["df -i", "df -ih", "df --inodes"],
            ],
            "must_not_include": [],
        },
    },
    {
        "id": "it-04",
        "category": "it_troubleshooting",
        "title": "Docker container exits immediately",
        "max_tokens": 360,
        "prompt": (
            "A Docker container starts and then disappears. `docker ps` shows nothing. "
            "The last start exited with code 0. How do you inspect what happened, and what "
            "are two likely explanations?"
        ),
        "grader": {
            "type": "keyword_groups",
            "min_groups": 3,
            "groups": [
                ["docker ps -a", "docker ps -all", "docker container ls -a"],
                ["docker logs"],
                ["docker inspect"],
                ["exit code", "entrypoint", "cmd", "command finished", "main process"],
            ],
        },
    },
    {
        "id": "it-05",
        "category": "it_troubleshooting",
        "title": "VPN connected, internal host unreachable",
        "max_tokens": 380,
        "prompt": (
            "A laptop VPN client says Connected. The user can ping the VPN gateway, but cannot "
            "reach 10.20.30.40 on the corporate LAN. Name two likely causes and the Windows "
            "command used to inspect the routing table."
        ),
        "grader": {
            "type": "keyword_groups",
            "min_groups": 3,
            "groups": [
                ["route print", "get-netroute", "route print -4"],
                ["split tunnel", "split-tunnel", "missing route", "no route", "routing"],
                ["firewall", "acl", "security group", "access list"],
                ["10.20.30.40", "corporate lan", "internal subnet", "remote subnet"],
            ],
        },
    },
    {
        "id": "code-01",
        "category": "coding",
        "title": "Parse an auth log line",
        "max_tokens": 512,
        "prompt": (
            "Write a Python function `parse_auth_line(line: str) -> dict`.\n"
            "It must parse lines shaped like:\n"
            "2026-03-12T14:22:01Z host=web-01 user=alice action=login status=fail ip=203.0.113.9\n"
            "Return keys: timestamp, host, user, action, status, ip.\n"
            "If any key is missing, return an empty dict.\n"
            "Reply with a single Python code block and no extra explanation."
        ),
        "grader": {
            "type": "python_tests",
            "entry_point": "parse_auth_line",
            "tests": [
                {
                    "args": [
                        "2026-03-12T14:22:01Z host=web-01 user=alice action=login status=fail ip=203.0.113.9"
                    ],
                    "expected": {
                        "timestamp": "2026-03-12T14:22:01Z",
                        "host": "web-01",
                        "user": "alice",
                        "action": "login",
                        "status": "fail",
                        "ip": "203.0.113.9",
                    },
                },
                {
                    "args": ["2026-03-12T14:22:01Z host=web-01 user=alice action=login status=fail"],
                    "expected": {},
                },
                {
                    "args": [
                        "2026-04-01T00:00:00Z host=db-02 user=bob action=logout status=ok ip=198.51.100.7"
                    ],
                    "expected": {
                        "timestamp": "2026-04-01T00:00:00Z",
                        "host": "db-02",
                        "user": "bob",
                        "action": "logout",
                        "status": "ok",
                        "ip": "198.51.100.7",
                    },
                },
            ],
        },
    },
    {
        "id": "code-02",
        "category": "coding",
        "title": "Find duplicate IP addresses",
        "max_tokens": 420,
        "prompt": (
            "Write a Python function `duplicate_ips(ips: list[str]) -> list[str]` that returns "
            "every IP address that appears more than once. The result must be unique and sorted "
            "ascending. Reply with a single Python code block."
        ),
        "grader": {
            "type": "python_tests",
            "entry_point": "duplicate_ips",
            "tests": [
                {
                    "args": [["10.0.0.1", "10.0.0.2", "10.0.0.1", "10.0.0.3", "10.0.0.2"]],
                    "expected": ["10.0.0.1", "10.0.0.2"],
                },
                {"args": [["1.1.1.1"]], "expected": []},
                {
                    "args": [["8.8.8.8", "8.8.8.8", "8.8.8.8"]],
                    "expected": ["8.8.8.8"],
                },
            ],
        },
    },
    {
        "id": "code-03",
        "category": "coding",
        "title": "Count ERROR lines in a log",
        "max_tokens": 280,
        "prompt": (
            "Write a bash command or short script that prints only the number of lines containing "
            "the exact string ERROR in `/var/log/app.log`. Case must match. Reply with the command "
            "in a bash code block."
        ),
        "grader": {
            "type": "regex_all",
            "patterns": [
                r"/var/log/app\.log",
                r"(grep\s+(-c|--count).*ERROR|grep\s+.*ERROR.*\|\s*wc\s+-l|awk\s+.*ERROR)",
            ],
        },
    },
    {
        "id": "code-04",
        "category": "coding",
        "title": "Redact API-style secrets",
        "max_tokens": 420,
        "prompt": (
            "Write a Python function `redact_secrets(text: str) -> str` that replaces every "
            "token matching `sk-` followed by 8 or more letters or digits with `sk-***`. "
            "Leave the rest of the text unchanged. Reply with a single Python code block."
        ),
        "grader": {
            "type": "python_tests",
            "entry_point": "redact_secrets",
            "tests": [
                {
                    "args": ["token sk-abcd1234 used"],
                    "expected": "token sk-*** used",
                },
                {
                    "args": ["no secrets here"],
                    "expected": "no secrets here",
                },
                {
                    "args": ["sk-ABCDEFGH and sk-1234567890"],
                    "expected": "sk-*** and sk-***",
                },
                {
                    "args": ["short sk-abc stays"],
                    "expected": "short sk-abc stays",
                },
            ],
        },
    },
    {
        "id": "code-05",
        "category": "coding",
        "title": "Find the PID listening on port 8080",
        "max_tokens": 280,
        "prompt": (
            "Write a bash one-liner that prints the PID of the process listening on TCP port 8080. "
            "Use `ss` or `lsof`. Reply with the command in a bash code block."
        ),
        "grader": {
            "type": "regex_all",
            "patterns": [
                r"8080",
                r"(\bss\b|\blsof\b)",
                r"(pid|PID|-t|-p)",
            ],
        },
    },
    {
        "id": "json-01",
        "category": "json_extraction",
        "title": "Extract an incident ticket from email",
        "max_tokens": 360,
        "prompt": (
            "Extract a JSON object from this email. Reply with JSON only.\n\n"
            "From: Priya Shah <priya@examplecorp.com>\n"
            "Subject: INC-20481 payroll export down\n"
            "Severity: high\n"
            "Host payroll-app-02 is returning HTTP 500 on /export since 09:14 UTC. "
            "Users in Finance cannot download the CSV.\n\n"
            "Required keys: ticket_id, severity, affected_host, summary, reported_by.\n"
            "severity must be one of: low, medium, high, critical.\n"
            "reported_by should be the sender name."
        ),
        "grader": {
            "type": "json_schema",
            "schema": {
                "type": "object",
                "required": ["ticket_id", "severity", "affected_host", "summary", "reported_by"],
                "properties": {
                    "ticket_id": {"type": "string"},
                    "severity": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                    "affected_host": {"type": "string"},
                    "summary": {"type": "string"},
                    "reported_by": {"type": "string"},
                },
            },
            "checks": [
                {"path": "ticket_id", "equals": "INC-20481"},
                {"path": "severity", "equals": "high"},
                {"path": "affected_host", "equals": "payroll-app-02"},
                {"path": "reported_by", "contains": "Priya"},
                {"path": "summary", "contains": "500"},
            ],
        },
    },
    {
        "id": "json-02",
        "category": "json_extraction",
        "title": "Normalize a GPU inventory blurb",
        "max_tokens": 360,
        "prompt": (
            "Convert this inventory note into a JSON array. Reply with JSON only.\n\n"
            "Box A has an NVIDIA GeForce RTX 5080 with 16 GB VRAM on driver 572.16. "
            "Box B has an NVIDIA GeForce RTX 4070 with 12GB, driver 566.03.\n\n"
            "Each item must have keys: name (string), vram_gb (number), driver (string)."
        ),
        "grader": {
            "type": "json_schema",
            "schema": {
                "type": "array",
                "minItems": 2,
                "items": {
                    "type": "object",
                    "required": ["name", "vram_gb", "driver"],
                    "properties": {
                        "name": {"type": "string"},
                        "vram_gb": {"type": "number"},
                        "driver": {"type": "string"},
                    },
                },
            },
            "checks": [
                {"path": "$", "array_contains_object": {"name_contains": "5080", "vram_gb": 16, "driver": "572.16"}},
                {"path": "$", "array_contains_object": {"name_contains": "4070", "vram_gb": 12, "driver": "566.03"}},
            ],
        },
    },
    {
        "id": "json-03",
        "category": "json_extraction",
        "title": "Extract CVE advisory fields",
        "max_tokens": 320,
        "prompt": (
            "Extract JSON from this advisory. Reply with JSON only.\n\n"
            "CVE-2024-3094 is a critical supply-chain issue in xz/liblzma. CVSS 10.0. "
            "Fixed in xz 5.6.2. Known exploited: yes.\n\n"
            "Required keys: cve_id, cvss, product, fixed_version, exploited.\n"
            "cvss is a number. exploited is a boolean."
        ),
        "grader": {
            "type": "json_schema",
            "schema": {
                "type": "object",
                "required": ["cve_id", "cvss", "product", "fixed_version", "exploited"],
                "properties": {
                    "cve_id": {"type": "string"},
                    "cvss": {"type": "number"},
                    "product": {"type": "string"},
                    "fixed_version": {"type": "string"},
                    "exploited": {"type": "boolean"},
                },
            },
            "checks": [
                {"path": "cve_id", "equals": "CVE-2024-3094"},
                {"path": "cvss", "equals": 10.0},
                {"path": "product", "contains": "xz"},
                {"path": "fixed_version", "equals": "5.6.2"},
                {"path": "exploited", "equals": True},
            ],
        },
    },
    {
        "id": "json-04",
        "category": "json_extraction",
        "title": "Parse a change-window request",
        "max_tokens": 340,
        "prompt": (
            "Extract JSON from this change request. Reply with JSON only.\n\n"
            "CHG-7781: Patch window Saturday 2026-04-11 01:00 UTC to 03:30 UTC. "
            "Systems: dc-01, dc-02, vpn-gw-01. Rollback owner: Marcus Lee.\n\n"
            "Required keys: change_id, window_start, window_end, systems, rollback_owner.\n"
            "systems is an array of strings. Use ISO-like timestamps if you include the date."
        ),
        "grader": {
            "type": "json_schema",
            "schema": {
                "type": "object",
                "required": ["change_id", "window_start", "window_end", "systems", "rollback_owner"],
                "properties": {
                    "change_id": {"type": "string"},
                    "window_start": {"type": "string"},
                    "window_end": {"type": "string"},
                    "systems": {"type": "array", "items": {"type": "string"}, "minItems": 3},
                    "rollback_owner": {"type": "string"},
                },
            },
            "checks": [
                {"path": "change_id", "equals": "CHG-7781"},
                {"path": "window_start", "contains": "01:00"},
                {"path": "window_end", "contains": "03:30"},
                {"path": "systems", "contains_all": ["dc-01", "dc-02", "vpn-gw-01"]},
                {"path": "rollback_owner", "contains": "Marcus"},
            ],
        },
    },
    {
        "id": "json-05",
        "category": "json_extraction",
        "title": "Summarize a short error burst",
        "max_tokens": 340,
        "prompt": (
            "Read these log lines and reply with JSON only.\n\n"
            "2026-05-02T11:01:02Z host=api-01 ERROR db timeout\n"
            "2026-05-02T11:01:04Z host=api-02 INFO retry scheduled\n"
            "2026-05-02T11:01:09Z host=api-01 ERROR db timeout\n"
            "2026-05-02T11:02:11Z host=api-03 ERROR connection reset\n\n"
            "Return keys: error_count (integer), first_error (string), last_error (string), "
            "hosts (array of hostnames that emitted ERROR, unique)."
        ),
        "grader": {
            "type": "json_schema",
            "schema": {
                "type": "object",
                "required": ["error_count", "first_error", "last_error", "hosts"],
                "properties": {
                    "error_count": {"type": "integer"},
                    "first_error": {"type": "string"},
                    "last_error": {"type": "string"},
                    "hosts": {"type": "array", "items": {"type": "string"}, "minItems": 2},
                },
            },
            "checks": [
                {"path": "error_count", "equals": 3},
                {"path": "first_error", "contains": "timeout"},
                {"path": "last_error", "contains": "reset"},
                {"path": "hosts", "contains_all": ["api-01", "api-03"]},
                {"path": "hosts", "not_contains": "api-02"},
            ],
        },
    },
    {
        "id": "logic-01",
        "category": "logic_reasoning",
        "title": "99.9% monthly downtime budget",
        "max_tokens": 220,
        "prompt": (
            "A service SLA is 99.9% availability per month. Assume a 30-day month. "
            "How many minutes of downtime are allowed? End your reply with a line:\n"
            "ANSWER: <number>"
        ),
        "grader": {
            "type": "final_answer",
            "accept": ["43.2", "43.20", "43.2 minutes", "43.20 minutes"],
        },
    },
    {
        "id": "logic-02",
        "category": "logic_reasoning",
        "title": "Usable hosts in a /27",
        "max_tokens": 180,
        "prompt": (
            "How many usable host addresses are in 192.168.10.0/27? "
            "Do not count the network or broadcast address. End your reply with:\n"
            "ANSWER: <number>"
        ),
        "grader": {
            "type": "final_answer",
            "accept": ["30", "30 hosts", "30 usable"],
        },
    },
    {
        "id": "logic-03",
        "category": "logic_reasoning",
        "title": "Pick the valid backup window",
        "max_tokens": 260,
        "prompt": (
            "A backup can run only if all of these are true:\n"
            "- It starts at or after 01:00\n"
            "- It finishes at or before 04:00\n"
            "- It does not overlap the 02:15-02:45 storage snapshot\n"
            "- Duration is 60 minutes\n\n"
            "Which window works?\n"
            "A) 00:30-01:30\n"
            "B) 01:00-02:00\n"
            "C) 02:00-03:00\n"
            "D) 03:15-04:15\n"
            "End your reply with:\n"
            "ANSWER: <letter>"
        ),
        "grader": {
            "type": "final_answer",
            "accept": ["b", "b)", "option b"],
        },
    },
    {
        "id": "logic-04",
        "category": "logic_reasoning",
        "title": "Isolate the failing layer",
        "max_tokens": 260,
        "prompt": (
            "Symptoms:\n"
            "- Users can ping the web server IP\n"
            "- TCP 443 to the server succeeds\n"
            "- Browser shows a certificate name mismatch\n"
            "- curl -k https://app.internal returns the login page\n\n"
            "Which component is the cause?\n"
            "A) DNS\n"
            "B) TLS certificate / hostname binding\n"
            "C) Default gateway\n"
            "D) Disk failure on the web server\n"
            "End your reply with:\n"
            "ANSWER: <letter>"
        ),
        "grader": {
            "type": "final_answer",
            "accept": ["b", "b)", "option b"],
        },
    },
    {
        "id": "logic-05",
        "category": "logic_reasoning",
        "title": "Valid deploy order",
        "max_tokens": 260,
        "prompt": (
            "Deploy steps and rules:\n"
            "1. Database migration must run before the API starts.\n"
            "2. The API must be healthy before the web frontend is switched.\n"
            "3. Cache flush happens after the frontend switch.\n"
            "4. Announce happens last.\n\n"
            "Which order is valid?\n"
            "A) API start -> migration -> frontend switch -> cache flush -> announce\n"
            "B) migration -> frontend switch -> API start -> cache flush -> announce\n"
            "C) migration -> API start -> frontend switch -> cache flush -> announce\n"
            "D) migration -> API start -> cache flush -> frontend switch -> announce\n"
            "End your reply with:\n"
            "ANSWER: <letter>"
        ),
        "grader": {
            "type": "final_answer",
            "accept": ["c", "c)", "option c"],
        },
    },
]


def prompt_by_id(prompt_id: str) -> dict[str, Any]:
    for prompt in PROMPTS:
        if prompt["id"] == prompt_id:
            return prompt
    raise KeyError(prompt_id)


def filter_prompts(
    categories: list[str] | None = None,
    prompt_ids: list[str] | None = None,
) -> list[dict[str, Any]]:
    selected = list(PROMPTS)
    if categories:
        wanted = {item.strip() for item in categories if item.strip()}
        selected = [prompt for prompt in selected if prompt["category"] in wanted]
    if prompt_ids:
        wanted_ids = {item.strip() for item in prompt_ids if item.strip()}
        selected = [prompt for prompt in selected if prompt["id"] in wanted_ids]
    return selected

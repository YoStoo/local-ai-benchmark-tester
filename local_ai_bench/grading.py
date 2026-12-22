"""Objective, reproducible graders for the benchmark suite."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


PASS_THRESHOLD = 0.7

FENCE_RE = re.compile(r"```(?:[a-zA-Z0-9_+-]*)\s*\n(.*?)```", re.DOTALL)
JSON_FENCE_RE = re.compile(r"```(?:json)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
ANSWER_RE = re.compile(r"ANSWER:\s*(.+)$", re.IGNORECASE | re.MULTILINE)


@dataclass
class GradeResult:
    score: float
    passed: bool
    details: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"score": round(self.score, 4), "passed": self.passed, "details": self.details}


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def extract_fenced_blocks(text: str) -> list[str]:
    return [block.strip() for block in FENCE_RE.findall(text or "") if block.strip()]


def extract_json_value(text: str) -> Any:
    """Parse a JSON object or array from a model reply, including fenced blocks."""
    raw = (text or "").strip()
    if not raw:
        raise ValueError("empty response")

    candidates: list[str] = []
    for block in JSON_FENCE_RE.findall(raw):
        candidates.append(block.strip())
    candidates.append(raw)

    decoder = json.JSONDecoder()
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass
        for index, char in enumerate(candidate):
            if char not in "{[":
                continue
            try:
                value, _end = decoder.raw_decode(candidate[index:])
                return value
            except json.JSONDecodeError:
                continue
    raise ValueError("no JSON object or array found")


def extract_python_code(text: str, entry_point: str) -> str:
    blocks = extract_fenced_blocks(text)
    for block in blocks:
        if f"def {entry_point}" in block:
            return block
    if blocks:
        return blocks[0]
    marker = f"def {entry_point}"
    if marker in (text or ""):
        return text[text.index(marker) :]
    return text or ""


def _json_type_ok(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def validate_schema(value: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    """Validate a small JSON Schema subset used by this benchmark."""
    errors: list[str] = []
    expected_type = schema.get("type")
    if expected_type and not _json_type_ok(value, expected_type):
        errors.append(f"{path}: expected {expected_type}, got {type(value).__name__}")
        return errors

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} not in enum {schema['enum']}")

    if expected_type == "object" and isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing required key {key}")
        properties = schema.get("properties") or {}
        for key, child in properties.items():
            if key in value:
                errors.extend(validate_schema(value[key], child, f"{path}.{key}"))
        if schema.get("additionalProperties") is False:
            extra = set(value) - set(properties)
            for key in sorted(extra):
                errors.append(f"{path}: unexpected key {key}")

    if expected_type == "array" and isinstance(value, list):
        min_items = schema.get("minItems")
        if min_items is not None and len(value) < min_items:
            errors.append(f"{path}: expected at least {min_items} items")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                errors.extend(validate_schema(item, item_schema, f"{path}[{index}]"))
    return errors


def _get_path(value: Any, path: str) -> Any:
    if path in {"$", "", None}:
        return value
    current = value
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            raise KeyError(path)
    return current


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def _check_equals(actual: Any, expected: Any) -> bool:
    if isinstance(expected, bool) or isinstance(actual, bool):
        return actual is expected or actual == expected
    expected_num = _as_number(expected)
    actual_num = _as_number(actual)
    if expected_num is not None and actual_num is not None:
        return abs(actual_num - expected_num) < 1e-9
    if isinstance(actual, str) and isinstance(expected, str):
        return actual.strip().lower() == expected.strip().lower()
    return actual == expected


def _run_field_check(document: Any, check: dict[str, Any]) -> tuple[bool, str]:
    path = check.get("path", "$")
    try:
        actual = _get_path(document, path)
    except KeyError:
        return False, f"missing path {path}"

    if "equals" in check:
        ok = _check_equals(actual, check["equals"])
        return ok, f"{path} equals {check['equals']!r}" if ok else f"{path}={actual!r} != {check['equals']!r}"

    if "contains" in check:
        needle = str(check["contains"]).lower()
        hay = str(actual).lower()
        ok = needle in hay
        return ok, f"{path} contains {check['contains']!r}" if ok else f"{path} missing {check['contains']!r}"

    if "contains_all" in check:
        if not isinstance(actual, list):
            return False, f"{path} is not an array"
        lowered = [str(item).lower() for item in actual]
        missing = [item for item in check["contains_all"] if str(item).lower() not in lowered]
        ok = not missing
        return ok, f"{path} contains all required items" if ok else f"{path} missing {missing}"

    if "not_contains" in check:
        if isinstance(actual, list):
            lowered = [str(item).lower() for item in actual]
            ok = str(check["not_contains"]).lower() not in lowered
        else:
            ok = str(check["not_contains"]).lower() not in str(actual).lower()
        return ok, f"{path} excludes {check['not_contains']!r}" if ok else f"{path} unexpectedly contains {check['not_contains']!r}"

    if "array_contains_object" in check:
        if not isinstance(actual, list):
            return False, f"{path} is not an array"
        spec = check["array_contains_object"]
        for item in actual:
            if not isinstance(item, dict):
                continue
            name_ok = True
            if "name_contains" in spec:
                name_ok = str(spec["name_contains"]).lower() in str(item.get("name", "")).lower()
            vram_ok = True
            if "vram_gb" in spec:
                vram_ok = _check_equals(item.get("vram_gb"), spec["vram_gb"])
            driver_ok = True
            if "driver" in spec:
                driver_ok = _check_equals(item.get("driver"), spec["driver"])
            if name_ok and vram_ok and driver_ok:
                return True, f"{path} contains matching object {spec}"
        return False, f"{path} missing object {spec}"

    return False, f"unknown check {check}"


def grade_keyword_groups(response: str, grader: dict[str, Any]) -> GradeResult:
    text = _normalize_text(response)
    groups = grader.get("groups") or []
    matched: list[int] = []
    missed: list[int] = []
    for index, group in enumerate(groups):
        hit = any(_normalize_text(keyword) in text for keyword in group)
        (matched if hit else missed).append(index)
    forbidden = [
        word for word in grader.get("must_not_include") or [] if _normalize_text(word) in text
    ]
    min_groups = int(grader.get("min_groups") or len(groups) or 1)
    group_score = (len(matched) / len(groups)) if groups else 0.0
    if forbidden:
        group_score = 0.0
    passed = len(matched) >= min_groups and not forbidden
    # Keep score aligned with pass/fail while still showing partial coverage.
    score = group_score if not forbidden else 0.0
    if passed:
        score = max(score, PASS_THRESHOLD)
        if len(matched) == len(groups):
            score = 1.0
    return GradeResult(
        score=min(score, 1.0),
        passed=passed,
        details={
            "matched_groups": matched,
            "missed_groups": missed,
            "min_groups": min_groups,
            "forbidden_hits": forbidden,
        },
    )


def grade_regex_all(response: str, grader: dict[str, Any]) -> GradeResult:
    patterns = grader.get("patterns") or []
    hits = []
    misses = []
    for pattern in patterns:
        if re.search(pattern, response or "", re.IGNORECASE | re.DOTALL):
            hits.append(pattern)
        else:
            misses.append(pattern)
    score = (len(hits) / len(patterns)) if patterns else 0.0
    passed = not misses
    return GradeResult(
        score=1.0 if passed else score,
        passed=passed,
        details={"matched_patterns": hits, "missed_patterns": misses},
    )


def grade_json_schema(response: str, grader: dict[str, Any]) -> GradeResult:
    try:
        document = extract_json_value(response)
    except ValueError as exc:
        return GradeResult(score=0.0, passed=False, details={"error": str(exc)})

    schema_errors = validate_schema(document, grader.get("schema") or {})
    checks = grader.get("checks") or []
    check_results = []
    passed_checks = 0
    for check in checks:
        ok, message = _run_field_check(document, check)
        check_results.append({"ok": ok, "message": message})
        if ok:
            passed_checks += 1

    schema_ok = not schema_errors
    checks_ok = passed_checks == len(checks)
    schema_weight = 0.4
    check_weight = 0.6 if checks else 0.0
    if not checks:
        schema_weight = 1.0
    check_score = (passed_checks / len(checks)) if checks else 1.0
    score = (schema_weight if schema_ok else 0.0) + (check_weight * check_score)
    passed = schema_ok and checks_ok
    if passed:
        score = 1.0
    return GradeResult(
        score=score,
        passed=passed,
        details={
            "schema_ok": schema_ok,
            "schema_errors": schema_errors,
            "checks": check_results,
        },
    )


_PYTHON_HARNESS = r"""
import json
import sys
import traceback

entry = sys.argv[1]
code_path = sys.argv[2]
tests_path = sys.argv[3]

with open(code_path, encoding="utf-8") as handle:
    source = handle.read()
with open(tests_path, encoding="utf-8") as handle:
    tests = json.load(handle)

namespace = {}
try:
    exec(compile(source, "<model>", "exec"), namespace, namespace)
except Exception as exc:
    print(json.dumps({"ok": False, "error": f"exec failed: {exc}", "trace": traceback.format_exc()}))
    raise SystemExit(0)

fn = namespace.get(entry)
if not callable(fn):
    print(json.dumps({"ok": False, "error": f"missing function {entry}"}))
    raise SystemExit(0)

results = []
for index, test in enumerate(tests):
    try:
        got = fn(*test.get("args", []))
        expected = test.get("expected")
        ok = got == expected
        results.append({"index": index, "ok": ok, "got": got, "expected": expected})
    except Exception as exc:
        results.append({"index": index, "ok": False, "error": str(exc), "expected": test.get("expected")})

print(json.dumps({"ok": all(item["ok"] for item in results), "results": results}))
"""


def grade_python_tests(response: str, grader: dict[str, Any], timeout: float = 5.0) -> GradeResult:
    entry = grader["entry_point"]
    tests = grader.get("tests") or []
    code = extract_python_code(response, entry)
    if f"def {entry}" not in code:
        return GradeResult(
            score=0.0,
            passed=False,
            details={"error": f"function {entry} not found"},
        )

    with tempfile.TemporaryDirectory(prefix="local-ai-bench-") as tmp:
        tmp_path = Path(tmp)
        code_path = tmp_path / "model_code.py"
        tests_path = tmp_path / "tests.json"
        harness_path = tmp_path / "harness.py"
        code_path.write_text(code, encoding="utf-8")
        tests_path.write_text(json.dumps(tests), encoding="utf-8")
        harness_path.write_text(_PYTHON_HARNESS, encoding="utf-8")
        try:
            completed = subprocess.run(
                [sys.executable, str(harness_path), entry, str(code_path), str(tests_path)],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return GradeResult(score=0.0, passed=False, details={"error": "python tests timed out"})

    stdout = (completed.stdout or "").strip()
    if not stdout:
        return GradeResult(
            score=0.0,
            passed=False,
            details={"error": "no harness output", "stderr": (completed.stderr or "")[:400]},
        )
    try:
        payload = json.loads(stdout.splitlines()[-1])
    except json.JSONDecodeError:
        return GradeResult(score=0.0, passed=False, details={"error": "invalid harness output", "stdout": stdout[:400]})

    if payload.get("error") and "results" not in payload:
        return GradeResult(score=0.0, passed=False, details=payload)

    results = payload.get("results") or []
    passed_count = sum(1 for item in results if item.get("ok"))
    score = (passed_count / len(results)) if results else 0.0
    passed = bool(results) and passed_count == len(results)
    return GradeResult(score=score, passed=passed, details={"results": results, "passed_count": passed_count})


def _normalize_answer(value: str) -> str:
    text = (value or "").strip().lower()
    text = text.replace("minutes", "").replace("minute", "")
    text = text.replace("hosts", "").replace("usable", "")
    text = text.replace("option", "")
    text = re.sub(r"[^a-z0-9.]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_final_answer(response: str) -> str | None:
    matches = ANSWER_RE.findall(response or "")
    if matches:
        return matches[-1].strip()
    lines = [line.strip() for line in (response or "").splitlines() if line.strip()]
    if lines:
        return lines[-1]
    return None


def grade_final_answer(response: str, grader: dict[str, Any]) -> GradeResult:
    extracted = extract_final_answer(response)
    accepted = [_normalize_answer(item) for item in grader.get("accept") or []]
    normalized = _normalize_answer(extracted or "")
    # Also accept if the normalized extracted answer starts with an accepted token.
    passed = normalized in accepted or any(
        normalized == item or normalized.startswith(item + " ") for item in accepted
    )
    if not passed:
        # Last-chance: the accepted token appears as a whole word in the final answer line.
        for item in accepted:
            if item and re.search(rf"(^|\s){re.escape(item)}(\s|$)", normalized):
                passed = True
                break
    return GradeResult(
        score=1.0 if passed else 0.0,
        passed=passed,
        details={"extracted": extracted, "normalized": normalized, "accepted": accepted},
    )


def grade_response(prompt: dict[str, Any], response: str) -> GradeResult:
    grader = prompt.get("grader") or {}
    grader_type = grader.get("type")
    if grader_type == "keyword_groups":
        return grade_keyword_groups(response, grader)
    if grader_type == "regex_all":
        return grade_regex_all(response, grader)
    if grader_type == "json_schema":
        return grade_json_schema(response, grader)
    if grader_type == "python_tests":
        return grade_python_tests(response, grader)
    if grader_type == "final_answer":
        return grade_final_answer(response, grader)
    return GradeResult(score=0.0, passed=False, details={"error": f"unknown grader {grader_type}"})

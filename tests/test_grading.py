from local_ai_bench.demo import GOLD, demo_response
from local_ai_bench.grading import (
    extract_json_value,
    grade_response,
    validate_schema,
)
from local_ai_bench.prompts import PROMPTS, prompt_by_id


def test_suite_has_twenty_prompts_across_four_categories():
    assert 16 <= len(PROMPTS) <= 20
    categories = {prompt["category"] for prompt in PROMPTS}
    assert categories == {
        "it_troubleshooting",
        "coding",
        "json_extraction",
        "logic_reasoning",
    }
    ids = [prompt["id"] for prompt in PROMPTS]
    assert len(ids) == len(set(ids))


def test_gold_answers_pass_every_prompt():
    for prompt in PROMPTS:
        result = grade_response(prompt, GOLD[prompt["id"]])
        assert result.passed, f"{prompt['id']} failed gold grading: {result.details}"
        assert result.score == 1.0


def test_empty_response_fails():
    result = grade_response(prompt_by_id("it-02"), "")
    assert result.passed is False
    assert result.score == 0.0


def test_inode_prompt_requires_df_i():
    weak = "The disk is full. Delete large files and run df -h."
    result = grade_response(prompt_by_id("it-03"), weak)
    assert result.passed is False


def test_json_extraction_from_markdown_fence():
    payload = extract_json_value("Here you go:\n```json\n{\"a\": 1}\n```\n")
    assert payload == {"a": 1}


def test_json_schema_rejects_wrong_types():
    errors = validate_schema(
        {"cvss": "10.0", "exploited": "yes"},
        {
            "type": "object",
            "required": ["cvss", "exploited"],
            "properties": {
                "cvss": {"type": "number"},
                "exploited": {"type": "boolean"},
            },
        },
    )
    assert errors


def test_json_prompt_fails_when_fields_are_wrong():
    bad = '{"cve_id":"CVE-2024-3094","cvss":10.0,"product":"xz","fixed_version":"5.6.1","exploited":true}'
    result = grade_response(prompt_by_id("json-03"), bad)
    assert result.passed is False


def test_python_grader_runs_unit_tests():
    good = GOLD["code-02"]
    bad = "```python\ndef duplicate_ips(ips):\n    return ips\n```"
    assert grade_response(prompt_by_id("code-02"), good).passed is True
    assert grade_response(prompt_by_id("code-02"), bad).passed is False


def test_logic_answer_accepts_answer_line():
    result = grade_response(prompt_by_id("logic-02"), "Scratch work...\nANSWER: 30")
    assert result.passed is True
    miss = grade_response(prompt_by_id("logic-02"), "ANSWER: 32")
    assert miss.passed is False


def test_demo_flaws_are_detectable():
    failed = grade_response(prompt_by_id("it-03"), demo_response("llama3.1:8b", "it-03"))
    assert failed.passed is False
    still_good = grade_response(prompt_by_id("code-03"), demo_response("qwen2.5:14b", "code-03"))
    assert still_good.passed is True

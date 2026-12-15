"""Tests de los evaluadores."""

from __future__ import annotations

import pytest

from llm_evals.evaluators import (
    ContainsEvaluator,
    ExactMatchEvaluator,
    JSONValidEvaluator,
    RegexEvaluator,
    get_evaluator,
)


class TestExactMatch:
    def test_exact_match_success(self):
        assert ExactMatchEvaluator().evaluate("Paris", expected="Paris").success

    def test_exact_match_with_strip(self):
        assert ExactMatchEvaluator(strip=True).evaluate("  Paris\n", expected="Paris").success

    def test_exact_match_case_sensitive_by_default(self):
        assert not ExactMatchEvaluator().evaluate("paris", expected="Paris").success

    def test_exact_match_case_insensitive(self):
        assert ExactMatchEvaluator(case_insensitive=True, strip=True).evaluate("PARIS", expected="paris").success

    def test_embedded_expected_wins(self):
        assert ExactMatchEvaluator(expected="A").evaluate("A", expected="B").success

    def test_no_expected_at_all_fails(self):
        assert not ExactMatchEvaluator().evaluate("hola").success


class TestContains:
    def test_contains_success(self):
        assert ContainsEvaluator(substring="SELECT").evaluate("SELECT * FROM t").success

    def test_contains_fails(self):
        assert not ContainsEvaluator(substring="INSERT").evaluate("SELECT * FROM t").success

    def test_contains_case_insensitive(self):
        assert ContainsEvaluator(substring="select", case_insensitive=True).evaluate("SELECT * FROM t").success

    def test_empty_substring_raises(self):
        with pytest.raises(ValueError):
            ContainsEvaluator(substring="")


class TestRegex:
    def test_regex_search(self):
        assert RegexEvaluator(pattern=r"^SELECT\b", flags=["IGNORECASE"]).evaluate("select * from t").success

    def test_regex_fullmatch(self):
        e = RegexEvaluator(pattern=r"^\d+$", mode="fullmatch")
        assert e.evaluate("12345").success
        assert not e.evaluate("12345 abc").success

    def test_bad_pattern_raises(self):
        with pytest.raises(ValueError):
            RegexEvaluator(pattern="[unclosed")

    def test_bad_flag_raises(self):
        with pytest.raises(ValueError):
            RegexEvaluator(pattern="a", flags=["INVALID_FLAG"])

    def test_bad_mode_raises(self):
        with pytest.raises(ValueError):
            RegexEvaluator(pattern="a", mode="nonsense")


class TestJSONValid:
    def test_plain_json_ok(self):
        assert JSONValidEvaluator().evaluate('{"a": 1}').success

    def test_invalid_json_fails(self):
        r = JSONValidEvaluator().evaluate("{a: 1}")
        assert not r.success
        assert "JSON" in r.reason

    def test_required_keys_present(self):
        assert JSONValidEvaluator(required_keys=["name", "age"]).evaluate('{"name": "Ana", "age": 30}').success

    def test_missing_keys_fails(self):
        r = JSONValidEvaluator(required_keys=["name", "age"]).evaluate('{"name": "Ana"}')
        assert not r.success
        assert "age" in r.reason

    def test_extracts_from_json_fence(self):
        assert JSONValidEvaluator(allow_wrapping=True).evaluate('```json\n{"a": 1}\n```').success

    def test_extracts_from_plain_fence(self):
        assert JSONValidEvaluator(allow_wrapping=True).evaluate('```\n{"a": 1}\n```').success


class TestGetEvaluator:
    def test_registry_contains_all_four(self):
        assert isinstance(get_evaluator("exact_match"), ExactMatchEvaluator)
        assert isinstance(get_evaluator("contains", substring="x"), ContainsEvaluator)
        assert isinstance(get_evaluator("regex", pattern="a"), RegexEvaluator)
        assert isinstance(get_evaluator("json_valid"), JSONValidEvaluator)

    def test_unknown_raises(self):
        with pytest.raises(ValueError):
            get_evaluator("nonexistent_evaluator")

"""Tests for AI JSON extraction and Codex strict schema helper."""
from __future__ import annotations

from app.services.ai_providers.base import extract_json_object
from app.services.ai_providers.codex_cli import _make_openai_strict_schema


def test_extract_json_object_from_fenced_markdown():
    raw = 'Aqui está:\n```json\n{"ok": true, "value": 42}\n```'
    assert extract_json_object(raw) == {"ok": True, "value": 42}


def test_make_openai_strict_schema_sets_required_and_additional_properties():
    schema = {
        "type": "object",
        "properties": {
            "a": {"type": "string"},
            "nested": {
                "type": "object",
                "properties": {"x": {"type": "integer"}},
            },
        },
    }
    strict = _make_openai_strict_schema(schema)
    assert strict["additionalProperties"] is False
    assert set(strict["required"]) == {"a", "nested"}
    assert strict["properties"]["nested"]["additionalProperties"] is False
    assert strict["properties"]["nested"]["required"] == ["x"]

"""Tests for LLMClient using httpx.MockTransport (no network)."""

from __future__ import annotations

import json

import httpx
import pytest

from studypilot.llm import (
    LLMClient,
    LLMError,
    LLMNotConfigured,
    extract_json_object,
    load_prompt,
)


def _ok(content: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_not_configured_raises():
    client = LLMClient(base_url="https://api.openai.com/v1", api_key=None, model="gpt-4o-mini")
    assert client.configured is False
    with pytest.raises(LLMNotConfigured):
        client.complete([{"role": "user", "content": "ciao"}])
    with pytest.raises(LLMNotConfigured):
        client.complete_json([{"role": "user", "content": "ciao"}])
    empty = LLMClient(base_url="", api_key=None, model="x")
    assert empty.configured is False


def test_ollama_configured_without_key_and_no_auth_header():
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return _ok("risposta")

    client = LLMClient(
        base_url="http://localhost:11434/v1",
        api_key=None,
        model="llama3.1",
        transport=httpx.MockTransport(handler),
        retry_backoff=0,
    )
    assert client.configured is True
    assert client.provider == "ollama"
    assert client.complete([{"role": "user", "content": "ciao"}]) == "risposta"
    assert len(requests) == 1
    assert "authorization" not in {key.lower() for key in requests[0].headers}


def test_complete_request_payload_and_json_mode():
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return _ok("contenuto")

    client = LLMClient(
        base_url="https://api.example.com/v1/",
        api_key="sk-secret",
        model="my-model",
        transport=httpx.MockTransport(handler),
        retry_backoff=0,
    )
    result = client.complete(
        [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}],
        json_mode=True,
        temperature=0.2,
        max_tokens=321,
    )
    assert result == "contenuto"
    request = requests[0]
    assert str(request.url) == "https://api.example.com/v1/chat/completions"
    assert request.headers["Authorization"] == "Bearer sk-secret"
    payload = json.loads(request.content)
    assert payload["model"] == "my-model"
    assert payload["temperature"] == 0.2
    assert payload["max_tokens"] == 321
    assert payload["response_format"] == {"type": "json_object"}
    assert payload["messages"][0]["role"] == "system"
    assert "stream" not in payload


def test_complete_without_json_mode_omits_response_format():
    payloads = []

    def handler(request: httpx.Request) -> httpx.Response:
        payloads.append(json.loads(request.content))
        return _ok("ok")

    client = LLMClient(
        base_url="https://api.example.com/v1",
        api_key="k",
        transport=httpx.MockTransport(handler),
        retry_backoff=0,
    )
    client.complete([{"role": "user", "content": "x"}])
    assert "response_format" not in payloads[0]


def test_retry_on_429_then_success():
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(429, text="rate limit")
        return _ok("finale")

    client = LLMClient(
        base_url="https://api.example.com/v1",
        api_key="k",
        transport=httpx.MockTransport(handler),
        retry_backoff=0,
    )
    assert client.complete([{"role": "user", "content": "x"}]) == "finale"
    assert attempts["count"] == 2


def test_retry_on_5xx_then_failure_raises():
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        return httpx.Response(503, text="unavailable")

    client = LLMClient(
        base_url="https://api.example.com/v1",
        api_key="k",
        transport=httpx.MockTransport(handler),
        retry_backoff=0,
    )
    with pytest.raises(LLMError):
        client.complete([{"role": "user", "content": "x"}])
    assert attempts["count"] == 2


def test_4xx_error_is_not_retried():
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        return httpx.Response(400, text="bad request")

    client = LLMClient(
        base_url="https://api.example.com/v1",
        api_key="k",
        transport=httpx.MockTransport(handler),
        retry_backoff=0,
    )
    with pytest.raises(LLMError):
        client.complete([{"role": "user", "content": "x"}])
    assert attempts["count"] == 1


def test_transport_error_raises_llm_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    client = LLMClient(
        base_url="https://api.example.com/v1",
        api_key="k",
        transport=httpx.MockTransport(handler),
        retry_backoff=0,
    )
    with pytest.raises(LLMError):
        client.complete([{"role": "user", "content": "x"}])


def test_invalid_response_payload_raises():
    def handler_bad_json(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not json")

    def handler_missing(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"nope": True})

    def handler_non_string(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": None}}]})

    for handler in (handler_bad_json, handler_missing, handler_non_string):
        client = LLMClient(
            base_url="https://api.example.com/v1",
            api_key="k",
            transport=httpx.MockTransport(handler),
            retry_backoff=0,
        )
        with pytest.raises(LLMError):
            client.complete([{"role": "user", "content": "x"}])


def test_complete_json_parses_fenced_and_prose_json():
    client = LLMClient(
        base_url="https://api.example.com/v1",
        api_key="k",
        transport=httpx.MockTransport(
            lambda request: _ok('Ecco il JSON:\n```json\n{"a": 1, "b": {"c": 2}}\n```')
        ),
        retry_backoff=0,
    )
    assert client.complete_json([{"role": "user", "content": "x"}]) == {"a": 1, "b": {"c": 2}}


def test_complete_json_repairs_once_with_repair_message():
    requests: list[dict] = []
    responses = ["non è JSON", '{"ok": true}']

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return _ok(responses[len(requests) - 1])

    client = LLMClient(
        base_url="https://api.example.com/v1",
        api_key="k",
        transport=httpx.MockTransport(handler),
        retry_backoff=0,
    )
    assert client.complete_json([{"role": "user", "content": "dammi json"}]) == {"ok": True}
    assert len(requests) == 2
    repair_messages = requests[1]["messages"]
    assert repair_messages[-2] == {"role": "assistant", "content": "non è JSON"}
    assert repair_messages[-1]["role"] == "user"
    assert "La risposta precedente non era JSON valido" in repair_messages[-1]["content"]
    assert "Rispondi SOLO con il JSON richiesto." in repair_messages[-1]["content"]


def test_complete_json_raises_after_failed_repair():
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return _ok("ancora non JSON")

    client = LLMClient(
        base_url="https://api.example.com/v1",
        api_key="k",
        transport=httpx.MockTransport(handler),
        retry_backoff=0,
    )
    with pytest.raises(LLMError):
        client.complete_json([{"role": "user", "content": "x"}])
    assert calls["count"] == 2


def test_extract_json_object_variants():
    assert extract_json_object('testo {"x": 1} altro') == {"x": 1}
    assert extract_json_object('{"outer": {"inner": [1, 2]}}') == {"outer": {"inner": [1, 2]}}
    with pytest.raises(ValueError):
        extract_json_object("nessun oggetto")
    with pytest.raises(ValueError):
        extract_json_object("[1, 2, 3]")
    with pytest.raises(ValueError):
        extract_json_object("")


def test_load_prompt_contains_expected_placeholders():
    assert "$goal" in load_prompt("plan_from_goal.md")
    lesson_prompt = load_prompt("lesson_content.md")
    for placeholder in ("$path_title", "$module_title", "$lesson_title", "$objective", "$notes", "$sources"):
        assert placeholder in lesson_prompt
    chat_prompt = load_prompt("tutor_chat.md")
    assert "[fonte:" in chat_prompt
    assert "$sources" in chat_prompt
    quiz_prompt = load_prompt("quiz.md")
    assert "$num_questions" in quiz_prompt
    assert "answer_index" in quiz_prompt

"""Tests for loopback guards, local runtimes, and the runtime factory."""

from __future__ import annotations

import json
import sys

import pytest

from manumint.core.config import ModelConfig
from manumint.inference.runtime import (
    CommandRuntime,
    LocalRuntimeUnavailable,
    ModelGenerationError,
    OfflineGuardError,
    OllamaRuntime,
    build_local_runtime,
    ensure_loopback_endpoint,
)


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *args: object) -> bool:
        return False


def test_loopback_endpoint_guard_accepts_local_hosts() -> None:
    assert ensure_loopback_endpoint("http://127.0.0.1:11434") == "http://127.0.0.1:11434"
    assert ensure_loopback_endpoint("http://localhost:11434/") == "http://localhost:11434"
    assert ensure_loopback_endpoint("http://[::1]:11434") == "http://[::1]:11434"


@pytest.mark.parametrize(
    "endpoint",
    [
        "https://127.0.0.1:11434",
        "http://192.168.1.20:11434",
        "http://example.com:11434",
        "http://user:secret@127.0.0.1:11434",
        "http://127.0.0.1:11434/api",
        "http://127.0.0.1:11434?x=1",
    ],
)
def test_loopback_endpoint_guard_rejects_non_local(endpoint: str) -> None:
    with pytest.raises(OfflineGuardError):
        ensure_loopback_endpoint(endpoint)


def test_ollama_runtime_uses_loopback_api(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []

    def fake_urlopen(request: object, timeout: float | None = None) -> _FakeResponse:
        calls.append(request)
        method = request.get_method()
        if method == "GET":
            return _FakeResponse({"models": [{"name": "llama3.2:latest"}]})
        payload = json.loads(request.data.decode("utf-8"))
        assert payload["stream"] is False
        assert payload["model"] == "llama3.2:latest"
        return _FakeResponse({"response": "  The result is clear. \n"})

    monkeypatch.setattr("manumint.inference.runtime.urlopen", fake_urlopen)

    runtime = OllamaRuntime("llama3.2:latest")
    assert runtime.is_available() is True
    assert runtime.generate("Revise this.") == "The result is clear."
    assert calls[0].get_full_url() == "http://127.0.0.1:11434/api/tags"
    assert calls[1].get_full_url() == "http://127.0.0.1:11434/api/generate"


def test_ollama_runtime_reports_missing_model(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_urlopen(request: object, timeout: float | None = None) -> _FakeResponse:
        return _FakeResponse({"models": [{"name": "other-model:latest"}]})

    monkeypatch.setattr("manumint.inference.runtime.urlopen", fake_urlopen)
    assert OllamaRuntime("llama3.2:latest").is_available() is False


def test_ollama_runtime_degrades_when_daemon_is_down(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_urlopen(request: object, timeout: float | None = None) -> _FakeResponse:
        raise OSError("connection refused")

    monkeypatch.setattr("manumint.inference.runtime.urlopen", fake_urlopen)
    runtime = OllamaRuntime("llama3.2:latest")
    assert runtime.is_available() is False
    with pytest.raises(LocalRuntimeUnavailable):
        runtime.generate("Hello")


def test_ollama_runtime_rejects_invalid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    class BadResponse(_FakeResponse):
        def __init__(self) -> None:
            self._body = b"not-json"

    def fake_urlopen(request: object, timeout: float | None = None) -> BadResponse:
        return BadResponse()

    monkeypatch.setattr("manumint.inference.runtime.urlopen", fake_urlopen)
    with pytest.raises(ModelGenerationError):
        OllamaRuntime("llama3.2:latest").generate("Hello")


def test_ollama_runtime_rejects_remote_host_at_construction() -> None:
    with pytest.raises(OfflineGuardError):
        OllamaRuntime("llama3.2:latest", host="http://example.com:11434")


def test_command_runtime_runs_local_executable() -> None:
    runtime = CommandRuntime(
        (sys.executable, "-c", "import sys; print(sys.stdin.read().upper())")
    )
    assert runtime.is_available() is True
    assert runtime.generate("hello local runtime") == "HELLO LOCAL RUNTIME"


def test_command_runtime_handles_missing_executable() -> None:
    runtime = CommandRuntime(("manumint-command-that-does-not-exist",))
    assert runtime.is_available() is False
    with pytest.raises(LocalRuntimeUnavailable):
        runtime.generate("Hello")


def test_command_runtime_rejects_network_helpers_and_urls() -> None:
    with pytest.raises(OfflineGuardError):
        CommandRuntime(("curl", "http://example.com"))
    with pytest.raises(OfflineGuardError):
        CommandRuntime((sys.executable, "http://example.com"))


def test_command_runtime_reports_nonzero_exit() -> None:
    runtime = CommandRuntime((sys.executable, "-c", "import sys; sys.exit(3)"))
    with pytest.raises(ModelGenerationError):
        runtime.generate("Hello")


def test_build_local_runtime() -> None:
    assert build_local_runtime(None) is None
    assert build_local_runtime(ModelConfig()) is None
    assert isinstance(
        build_local_runtime(ModelConfig(runtime="ollama", model_name="llama3.2:latest")),
        OllamaRuntime,
    )
    assert isinstance(
        build_local_runtime(
            ModelConfig(runtime="command", command=(sys.executable, "-c", "print(1)"))
        ),
        CommandRuntime,
    )
    with pytest.raises(ValueError):
        build_local_runtime(ModelConfig(runtime="ollama"))
    with pytest.raises(ValueError):
        build_local_runtime(ModelConfig(runtime="command", model_name="local"))
    with pytest.raises(ValueError):
        build_local_runtime(ModelConfig(runtime="unknown", model_name="local"))

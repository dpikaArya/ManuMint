"""Local inference runtimes with a strict loopback/offline guard.

Two adapters are provided:

* :class:`OllamaRuntime` talks to a local Ollama daemon over loopback only.
* :class:`CommandRuntime` runs a local executable (for example a llama.cpp CLI)
  and passes the prompt on standard input.

Both adapters refuse remote endpoints and network helper executables. No model
is downloaded, and no manuscript content leaves the machine.
"""

from __future__ import annotations

import ipaddress
import json
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from manumint.core.config import ModelConfig

_LOOPBACK_HOSTS = {"localhost"}
_NETWORK_EXECUTABLES = {
    "curl",
    "wget",
    "ssh",
    "scp",
    "sftp",
    "ftp",
    "nc",
    "ncat",
    "netcat",
    "telnet",
    "invoke-webrequest",
    "iwr",
    "start-bitstransfer",
}


class LocalRuntimeError(RuntimeError):
    """Base class for local inference errors."""


class OfflineGuardError(LocalRuntimeError):
    """Raised when a runtime or endpoint is not provably local."""


class LocalRuntimeUnavailable(LocalRuntimeError):
    """Raised when the local runtime or requested model is unavailable."""


class ModelGenerationError(LocalRuntimeError):
    """Raised when local generation fails or returns empty output."""


class LocalRuntime(Protocol):
    """Minimal contract for a local text-generation runtime."""

    name: str

    def is_available(self) -> bool:
        """Return True when the runtime and model are ready locally."""

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> str:
        """Generate text locally from a prompt."""


def ensure_loopback_endpoint(endpoint: str) -> str:
    """Validate that ``endpoint`` points only at the local machine."""
    candidate = endpoint.strip()
    parts = urlsplit(candidate)
    if parts.scheme != "http":
        raise OfflineGuardError("Only http loopback endpoints are permitted.")
    if parts.username or parts.password:
        raise OfflineGuardError("Credentials are not permitted in local endpoints.")
    if parts.query or parts.fragment:
        raise OfflineGuardError("Query strings and fragments are not permitted.")
    if parts.path not in {"", "/"}:
        raise OfflineGuardError("Local inference endpoints must not include a path.")
    host = parts.hostname
    if not host:
        raise OfflineGuardError("Local endpoint is missing a host.")
    lowered = host.lower()
    if lowered not in _LOOPBACK_HOSTS:
        try:
            if not ipaddress.ip_address(lowered).is_loopback:
                raise OfflineGuardError(f"Non-loopback host rejected: {host}")
        except ValueError as exc:
            raise OfflineGuardError(f"Non-loopback host rejected: {host}") from exc
    try:
        port = parts.port
    except ValueError as exc:
        raise OfflineGuardError(f"Invalid port in local endpoint: {endpoint}") from exc
    if port is not None and not 1 <= port <= 65535:
        raise OfflineGuardError(f"Invalid port in local endpoint: {endpoint}")
    return candidate.rstrip("/")


def _check_command(command: Sequence[str]) -> tuple[str, ...]:
    parts = tuple(str(part) for part in command)
    if not parts:
        raise OfflineGuardError("A local command is required.")
    executable = Path(parts[0]).name.lower()
    if executable in _NETWORK_EXECUTABLES:
        raise OfflineGuardError(f"Network helper executables are not permitted: {parts[0]}")
    for part in parts:
        if "://" in part:
            raise OfflineGuardError("Commands must not contain remote URLs.")
    return parts


@dataclass(frozen=True)
class OllamaRuntime:
    """Generate text with a model served by a local Ollama daemon."""

    model: str
    host: str = "http://127.0.0.1:11434"
    timeout_s: float = 120.0
    name: str = "ollama"

    def __post_init__(self) -> None:
        if not self.model.strip():
            raise OfflineGuardError("An Ollama model name is required.")
        object.__setattr__(self, "model", self.model.strip())
        object.__setattr__(self, "host", ensure_loopback_endpoint(self.host))
        if self.timeout_s <= 0:
            raise ValueError("timeout_s must be positive.")

    def _request(self, method: str, path: str, payload: dict[str, object] | None) -> dict:
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = Request(
            f"{self.host}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urlopen(request, timeout=self.timeout_s) as response:
                body = response.read().decode("utf-8")
        except (OSError, TimeoutError) as exc:
            raise LocalRuntimeUnavailable(
                f"Local Ollama endpoint is unavailable at {self.host}."
            ) from exc
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError as exc:
            raise ModelGenerationError("Local runtime returned invalid JSON.") from exc
        if not isinstance(parsed, dict):
            raise ModelGenerationError("Local runtime returned an unexpected response.")
        return parsed

    def list_models(self) -> tuple[str, ...]:
        """Return model names installed in the local Ollama runtime."""
        payload = self._request("GET", "/api/tags", None)
        entries = payload.get("models", [])
        if not isinstance(entries, list):
            raise ModelGenerationError("Local runtime returned an invalid model list.")
        names: list[str] = []
        for entry in entries:
            if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                names.append(entry["name"])
        return tuple(names)

    def _model_present(self, names: Sequence[str]) -> bool:
        if self.model in names:
            return True
        base = self.model.split(":", 1)[0]
        return any(name.split(":", 1)[0] == base for name in names)

    def is_available(self) -> bool:
        try:
            names = self.list_models()
        except LocalRuntimeError:
            return False
        return self._model_present(names)

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> str:
        payload: dict[str, object] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": max(0.0, min(temperature, 2.0)),
                "num_predict": max(1, int(max_tokens)),
            },
        }
        if system:
            payload["system"] = system
        response = self._request("POST", "/api/generate", payload)
        text = response.get("response")
        if not isinstance(text, str) or not text.strip():
            raise ModelGenerationError("Local runtime returned an empty response.")
        return text.strip()


@dataclass(frozen=True)
class CommandRuntime:
    """Run a local text-generation executable with the prompt on stdin."""

    command: tuple[str, ...]
    timeout_s: float = 120.0
    name: str = "command"

    def __post_init__(self) -> None:
        object.__setattr__(self, "command", _check_command(self.command))
        if self.timeout_s <= 0:
            raise ValueError("timeout_s must be positive.")

    def _executable(self) -> str:
        executable = self.command[0]
        resolved = shutil.which(executable)
        if resolved:
            return resolved
        candidate = Path(executable)
        if candidate.is_file():
            return str(candidate)
        raise LocalRuntimeUnavailable(f"Local executable not found: {executable}")

    def is_available(self) -> bool:
        try:
            self._executable()
        except LocalRuntimeUnavailable:
            return False
        return True

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> str:
        del max_tokens, temperature
        executable = self._executable()
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        try:
            result = subprocess.run(
                [executable, *self.command[1:]],
                input=full_prompt,
                capture_output=True,
                text=True,
                timeout=self.timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ModelGenerationError("Local command timed out.") from exc
        except OSError as exc:
            raise LocalRuntimeUnavailable(f"Could not run local command: {executable}") from exc
        if result.returncode != 0:
            detail = (result.stderr or "").strip().splitlines()
            suffix = f" ({detail[-1]})" if detail else ""
            raise ModelGenerationError(
                f"Local command exited with status {result.returncode}{suffix}."
            )
        text = result.stdout.strip()
        if not text:
            raise ModelGenerationError("Local command returned an empty response.")
        return text


def build_local_runtime(config: ModelConfig | None) -> LocalRuntime | None:
    """Build a configured local runtime, or return None when none is configured."""
    if config is None or not config.runtime:
        return None
    runtime = config.runtime.strip().lower()
    if runtime == "ollama":
        if not config.model_name:
            raise ValueError("Ollama runtime requires a model name.")
        return OllamaRuntime(
            model=config.model_name,
            host=config.host,
            timeout_s=config.timeout_s,
        )
    if runtime in {"command", "llama.cpp", "llamacpp"}:
        if not config.command:
            raise ValueError("Command runtime requires a command tuple.")
        return CommandRuntime(command=config.command, timeout_s=config.timeout_s)
    raise ValueError(f"Unsupported local runtime: {config.runtime}")

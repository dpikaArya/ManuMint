"""Hardware detection and lightweight local-model recommendations.

This module performs only local inspection (CPU count, memory, optional
``nvidia-smi``). It never downloads models and never contacts a remote service.
"""

from __future__ import annotations

import ctypes
import os
import platform
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class GpuInfo:
    """A locally detected GPU."""

    name: str
    memory_gb: float


@dataclass(frozen=True)
class HardwareProfile:
    """A compact snapshot of the machine used for local inference."""

    cpu_count: int
    memory_gb: float
    gpus: tuple[GpuInfo, ...] = ()
    system: str = ""

    @property
    def gpu_memory_gb(self) -> float:
        return max((gpu.memory_gb for gpu in self.gpus), default=0.0)


@dataclass(frozen=True)
class ModelRecommendation:
    """A conservative model-size recommendation for the detected hardware."""

    tier: str
    max_parameters_b: float
    preferred_runtimes: tuple[str, ...]
    rationale: str


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _total_memory_gb() -> float:
    if sys.platform == "win32":
        status = _MemoryStatusEx()
        status.dwLength = ctypes.sizeof(_MemoryStatusEx)
        try:
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return round(status.ullTotalPhys / (1024**3), 1)
        except (AttributeError, OSError):
            return 0.0

    meminfo = "/proc/meminfo"
    if os.path.exists(meminfo):
        try:
            with open(meminfo, encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("MemTotal:"):
                        kib = float(line.split()[1])
                        return round(kib / (1024**2), 1)
        except (OSError, ValueError, IndexError):
            return 0.0

    if sys.platform == "darwin":
        try:
            result = subprocess.run(
                ["sysctl", "-n", "hw.memsize"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            return round(int(result.stdout.strip()) / (1024**3), 1)
        except (OSError, ValueError, subprocess.SubprocessError):
            return 0.0

    return 0.0


def _detect_gpus() -> tuple[GpuInfo, ...]:
    executable = shutil.which("nvidia-smi")
    if executable is None:
        return ()
    try:
        result = subprocess.run(
            [
                executable,
                "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ()
    if result.returncode != 0:
        return ()
    gpus: list[GpuInfo] = []
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        name, _, memory = line.rpartition(",")
        if not name:
            continue
        try:
            memory_gb = round(float(memory.strip()) / 1024, 1)
        except ValueError:
            memory_gb = 0.0
        gpus.append(GpuInfo(name=name.strip(), memory_gb=memory_gb))
    return tuple(gpus)


def detect_hardware() -> HardwareProfile:
    """Inspect the local machine without any network access."""
    return HardwareProfile(
        cpu_count=os.cpu_count() or 1,
        memory_gb=_total_memory_gb(),
        gpus=_detect_gpus(),
        system=platform.system(),
    )


def _memory_tier(memory_gb: float) -> tuple[str, float]:
    if memory_gb <= 8:
        return "small", 3.0
    if memory_gb <= 16:
        return "medium", 8.0
    if memory_gb <= 32:
        return "large", 14.0
    return "extra-large", 34.0


def recommend_model(profile: HardwareProfile) -> ModelRecommendation:
    """Recommend a parameter budget that should run comfortably on this machine."""
    tier, memory_budget = _memory_tier(profile.memory_gb)
    gpu_tier, gpu_budget = _memory_tier(profile.gpu_memory_gb) if profile.gpus else ("none", 0.0)
    budget = max(memory_budget, gpu_budget)
    if gpu_budget > memory_budget:
        tier = f"{gpu_tier} (GPU)"
    rationales = [
        f"{profile.cpu_count} CPU core(s)",
        f"{profile.memory_gb:.1f} GB system memory",
    ]
    if profile.gpus:
        rationales.append(
            "GPU: "
            + ", ".join(f"{gpu.name} ({gpu.memory_gb:.1f} GB)" for gpu in profile.gpus)
        )
    else:
        rationales.append("no GPU detected")
    return ModelRecommendation(
        tier=tier,
        max_parameters_b=budget,
        preferred_runtimes=("ollama", "command"),
        rationale="; ".join(rationales),
    )


_PARAMETER_RE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*[bB](?![\w])")


def _parameter_billions(model_name: str) -> float | None:
    matches = _PARAMETER_RE.findall(model_name.replace(":", " "))
    if not matches:
        return None
    return max(float(value) for value in matches)


def select_model_for_hardware(
    recommendation: ModelRecommendation,
    available_models: tuple[str, ...] | list[str],
) -> str | None:
    """Pick the largest installed model that fits the recommended budget."""
    if not available_models:
        return None
    scored: list[tuple[float, str]] = []
    for model in available_models:
        parameters = _parameter_billions(model)
        if parameters is not None and parameters <= recommendation.max_parameters_b:
            scored.append((parameters, model))
    if scored:
        return max(scored)[1]
    return sorted(available_models)[0]


def format_hardware_summary(profile: HardwareProfile) -> str:
    """Render a human-readable hardware summary."""
    lines = [
        f"Platform: {profile.system or 'unknown'}",
        f"CPU cores: {profile.cpu_count}",
        f"System memory: {profile.memory_gb:.1f} GB",
    ]
    if profile.gpus:
        lines.append(
            "GPU: " + ", ".join(f"{gpu.name} ({gpu.memory_gb:.1f} GB)" for gpu in profile.gpus)
        )
    else:
        lines.append("GPU: none detected")
    return "\n".join(lines)

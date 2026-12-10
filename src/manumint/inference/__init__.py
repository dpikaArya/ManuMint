"""Local-only model discovery, hardware assessment, and inference adapters."""

from manumint.inference.hardware import (
    GpuInfo,
    HardwareProfile,
    ModelRecommendation,
    detect_hardware,
    format_hardware_summary,
    recommend_model,
    select_model_for_hardware,
)
from manumint.inference.runtime import (
    CommandRuntime,
    LocalRuntime,
    LocalRuntimeError,
    LocalRuntimeUnavailable,
    ModelGenerationError,
    OfflineGuardError,
    OllamaRuntime,
    build_local_runtime,
    ensure_loopback_endpoint,
)

__all__ = [
    "CommandRuntime",
    "GpuInfo",
    "HardwareProfile",
    "LocalRuntime",
    "LocalRuntimeError",
    "LocalRuntimeUnavailable",
    "ModelGenerationError",
    "ModelRecommendation",
    "OfflineGuardError",
    "OllamaRuntime",
    "build_local_runtime",
    "detect_hardware",
    "ensure_loopback_endpoint",
    "format_hardware_summary",
    "recommend_model",
    "select_model_for_hardware",
]

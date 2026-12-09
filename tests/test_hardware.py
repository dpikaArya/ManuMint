"""Tests for hardware assessment and model recommendations."""

from __future__ import annotations

from manumint.inference.hardware import (
    GpuInfo,
    HardwareProfile,
    format_hardware_summary,
    recommend_model,
    select_model_for_hardware,
)


def test_memory_tiers() -> None:
    assert recommend_model(HardwareProfile(4, 7.5)).max_parameters_b == 3.0
    assert recommend_model(HardwareProfile(8, 16.0)).max_parameters_b == 8.0
    assert recommend_model(HardwareProfile(8, 32.0)).max_parameters_b == 14.0
    assert recommend_model(HardwareProfile(16, 64.0)).max_parameters_b == 34.0


def test_gpu_can_increase_the_recommended_budget() -> None:
    profile = HardwareProfile(
        cpu_count=8,
        memory_gb=8.0,
        gpus=(GpuInfo("Example GPU", 12.0),),
    )
    recommendation = recommend_model(profile)
    assert recommendation.max_parameters_b == 8.0
    assert "GPU" in recommendation.tier


def test_select_model_prefers_largest_that_fits() -> None:
    recommendation = recommend_model(HardwareProfile(8, 16.0))
    selected = select_model_for_hardware(
        recommendation,
        ["llama3.2:latest", "qwen2.5-coder:7b", "llama3.1:13b"],
    )
    assert selected == "qwen2.5-coder:7b"


def test_select_model_falls_back_to_first_candidate() -> None:
    recommendation = recommend_model(HardwareProfile(4, 4.0))
    assert select_model_for_hardware(recommendation, ["local-a", "local-b"]) == "local-a"
    assert select_model_for_hardware(recommendation, []) is None


def test_hardware_summary_mentions_cpu_memory_and_gpu_state() -> None:
    summary = format_hardware_summary(HardwareProfile(4, 16.0, system="TestOS"))
    assert "TestOS" in summary
    assert "CPU cores: 4" in summary
    assert "System memory: 16.0 GB" in summary
    assert "GPU: none detected" in summary

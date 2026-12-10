"""Tests for configuration and the privacy contract."""

from __future__ import annotations

import pytest

from manumint.core.config import EditingMode, ManuMintConfig, ModelConfig, PrivacyConfig


def test_default_config_is_minimal_intervention_and_proofreading() -> None:
    config = ManuMintConfig()
    assert config.editing_mode is EditingMode.PROOFREADING
    assert config.minimal_intervention is True
    assert config.privacy.allow_network is False


def test_network_access_is_forbidden() -> None:
    with pytest.raises(ValueError):
        PrivacyConfig(allow_network=True)


@pytest.mark.parametrize("mode", list(EditingMode))
def test_all_editing_modes_supported(mode: EditingMode) -> None:
    config = ManuMintConfig(editing_mode=mode)
    assert config.editing_mode is mode


def test_local_model_is_opt_in_and_command_is_normalized() -> None:
    assert ManuMintConfig().use_local_model is False
    model = ModelConfig(runtime="command", command=["python", "-c", "print(1)"])
    assert model.command == ("python", "-c", "print(1)")
    assert model.host == "http://127.0.0.1:11434"


def test_model_config_rejects_remote_or_key_like_metadata() -> None:
    with pytest.raises(ValueError):
        ModelConfig(runtime="http://example.com")
    with pytest.raises(ValueError):
        ModelConfig(model_name="model-api_key")
    with pytest.raises(ValueError):
        ModelConfig(timeout_s=0)

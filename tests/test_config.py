"""Tests for configuration and the privacy contract."""

from __future__ import annotations

import pytest

from manumint.core.config import EditingMode, ManuMintConfig, PrivacyConfig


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

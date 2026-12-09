"""Tests for the optional local-model agent and session integration."""

from __future__ import annotations

from manumint.agents.local_model import LocalModelAgent
from manumint.core.config import EditingMode, ManuMintConfig
from manumint.core.models import Block, BlockKind, Document, SuggestionKind
from manumint.core.session import EditingSession
from manumint.inference.runtime import LocalRuntimeUnavailable


class FakeRuntime:
    name = "fake"

    def __init__(
        self,
        *,
        available: bool = True,
        output: str = "",
        error: Exception | None = None,
    ) -> None:
        self._available = available
        self.output = output
        self.error = error
        self.prompts: list[str] = []
        self.systems: list[str | None] = []

    def is_available(self) -> bool:
        return self._available

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> str:
        del max_tokens, temperature
        self.prompts.append(prompt)
        self.systems.append(system)
        if self.error is not None:
            raise self.error
        return self.output


def _block(text: str = "teh results shows a clear trend.") -> Block:
    return Block(BlockKind.PARAGRAPH, text, 0)


def _document(text: str = "teh results shows a clear trend.") -> Document:
    return Document(blocks=[_block(text)])


def test_local_model_agent_returns_cleaned_suggestion() -> None:
    runtime = FakeRuntime(output="```text\nThe results show a clear trend.\n```")
    result = LocalModelAgent(runtime).review("teh results shows a clear trend.", _block())

    assert result.text == "The results show a clear trend."
    assert result.kind is SuggestionKind.CLARITY
    assert "fake" in result.reasons[0]
    assert "<manuscript>" in runtime.prompts[0]
    assert runtime.systems[0] is not None


def test_local_model_agent_strips_unwanted_prefix() -> None:
    runtime = FakeRuntime(output="Revised text: The results show a clear trend.")
    result = LocalModelAgent(runtime).review("teh results shows a clear trend.", _block())
    assert result.text == "The results show a clear trend."


def test_local_model_agent_unwraps_manuscript_tags() -> None:
    runtime = FakeRuntime(
        output="<manuscript>The results show a clear trend.</manuscript>"
    )
    result = LocalModelAgent(runtime).review("teh results shows a clear trend.", _block())
    assert result.text == "The results show a clear trend."


def test_local_model_agent_skips_unavailable_runtime() -> None:
    runtime = FakeRuntime(available=False, output="Changed text.")
    result = LocalModelAgent(runtime).review("Original text.", _block("Original text."))
    assert result.text == "Original text."
    assert runtime.prompts == []


def test_local_model_agent_degrades_on_runtime_error() -> None:
    runtime = FakeRuntime(error=LocalRuntimeUnavailable("down"))
    result = LocalModelAgent(runtime).review("Original text.", _block("Original text."))
    assert result.text == "Original text."


def test_local_model_agent_ignores_empty_or_identical_output() -> None:
    empty = FakeRuntime(output="   ")
    identical = FakeRuntime(output="Same text.")
    assert LocalModelAgent(empty).review("Same text.", _block("Same text.")).text == "Same text."
    assert (
        LocalModelAgent(identical).review("Same text.", _block("Same text.")).text
        == "Same text."
    )


def test_session_adds_local_model_after_deterministic_agents() -> None:
    runtime = FakeRuntime(output="The results show a clear pattern.")
    session = EditingSession(
        ManuMintConfig(editing_mode=EditingMode.ACADEMIC_POLISHING),
        local_runtime=runtime,
    )
    result = session.propose(_document())

    assert result.agents == ("proofreading", "polishing", "local_model")
    assert len(result.suggestions) == 1
    suggestion = result.suggestions[0]
    assert suggestion.kind is SuggestionKind.CLARITY
    assert suggestion.proposed == "The results show a clear pattern."
    assert "local_model" in suggestion.agent
    assert any("Local model enabled" in note for note in result.notes)


def test_session_skips_unavailable_local_model_gracefully() -> None:
    runtime = FakeRuntime(available=False)
    session = EditingSession(
        ManuMintConfig(editing_mode=EditingMode.PROOFREADING),
        local_runtime=runtime,
    )
    result = session.propose(_document())

    assert result.agents == ("proofreading",)
    assert any("skipped" in note.lower() for note in result.notes)
    assert result.suggestions


def test_session_skips_when_local_model_requested_but_not_configured() -> None:
    config = ManuMintConfig(
        editing_mode=EditingMode.PROOFREADING,
        use_local_model=True,
    )
    result = EditingSession(config).propose(_document())

    assert result.agents == ("proofreading",)
    assert any("no local runtime configured" in note for note in result.notes)


def test_local_model_edit_that_changes_numbers_is_blocked() -> None:
    runtime = FakeRuntime(output="We used 43 samples.")
    session = EditingSession(
        ManuMintConfig(editing_mode=EditingMode.PROOFREADING),
        local_runtime=runtime,
    )
    result = session.propose(_document("We used 42 samples."))

    assert result.suggestions == ()
    assert result.rejected
    assert any(issue.code.value == "numeric_changed" for issue in result.rejected)


def test_local_model_edit_that_changes_units_is_blocked() -> None:
    runtime = FakeRuntime(output="We added 10 g NaCl.")
    session = EditingSession(
        ManuMintConfig(editing_mode=EditingMode.PROOFREADING),
        local_runtime=runtime,
    )
    result = session.propose(_document("We added 10 mg NaCl."))

    assert result.suggestions == ()
    assert any(issue.code.value == "unit_changed" for issue in result.rejected)

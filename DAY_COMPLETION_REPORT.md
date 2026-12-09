# Day 7 & Day 8 Completion Report — ManuMint

_Date: 2026-12-09_ · _Phases: Day 7 (Journal Compliance Agent) + Day 8 (Author Review &
Minimal-Intervention Validation)_ · _Status: COMPLETE_

## Part A — Day 7: Journal Compliance Agent

### What Was Created
- `src/manumint/compliance/models.py`
  - `RequirementCategory` (`abstract`, `headings`, `keywords`, `spelling`, `references`,
    `word_limit`, `unknown`).
  - `CheckStatus` (`pass`, `fail`, `unverifiable`).
  - `Requirement`, `ChecklistItem`, and `ComplianceReport` with `failures`, `unverifiable`,
    `ok`, and `needs_attention` helpers.
- `src/manumint/compliance/parser.py`
  - Local guideline ingestion for `.txt`, `.md`, and `.docx`.
  - Conservative statement extraction: only explicit requirement-like sentences become rows.
  - Category-specific parsing for abstract limits/structure, headings, keyword counts,
    spelling style, reference style, and word limits.
  - Requirement-like statements outside recognized categories become `UNKNOWN`; purely
    descriptive text is ignored. No rules are inferred from the journal name.
- `src/manumint/compliance/checklist.py`
  - `build_checklist(document, requirements)`, `format_report`, and report summaries.
  - Checks abstract presence/word limit/structure, required headings, keyword presence/counts,
    US/UK spelling variants, numbered vs author-year references, and total word count.
  - Every row carries the supplied guideline source.
- `src/manumint/agents/compliance.py`
  - `ComplianceAgent.from_guideline_file`, `.from_text`, `.check`, and `.requirements`.
  - `propose()` deliberately returns no suggestions: compliance is a read-only checklist.
- `src/manumint/core/session.py`
  - Optional `compliance_agent`; `EditingResult.compliance` carries the report.
- `scripts/compliance_check.py`
  - Prints the guideline checklist; exits `1` when checkable requirements fail.

### Tests (Day 7)
- `tests/test_compliance.py` (23): guideline parsing from text/Markdown/DOCX, category
  extraction, unknown requirements, abstract limit/structure, keywords, headings, spelling,
  reference style, word limit, report formatting, agent integration, and session attachment.
- `tests/docx_builder.py`: `build_guideline_docx` fixture helper.

### Day 7 Manual Validation
Synthetic `guidelines.txt` contained abstract, keyword, heading, spelling, reference, word-limit,
and blinded-review requirements. `scripts/compliance_check.py` reported:
- `FAIL` abstract maximum (limit intentionally exceeded), with source line.
- `PASS` keywords (3 present), headings, American spelling, author-year references, and total
  word limit.
- `UNVERIFIABLE` blinded review (recognized as requirement-like, not locally checkable).
- Exit status `1` because at least one checkable requirement failed.

Bug found and fixed during validation: the abstract limit regex originally required a
multi-digit number, so a 5-word limit was missed; it now accepts 1–5 digits. Abstract body
extraction also now stops before a `Keywords:` line.

---

## Part B — Day 8: Author Review & Minimal-Intervention Validation

### What Was Created
- `src/manumint/review/models.py`
  - `RewriteFlag` (`large_rewrite`, `content_added`, `content_removed`,
    `sentence_structure_changed`).
  - `RewriteAssessment`, `ReviewItem`, `ReviewSummary`, and `Decision`.
- `src/manumint/review/validator.py`
  - `assess_suggestion(original, proposed)` with word-change ratio and content/sentence flags.
- `src/manumint/review/session.py`
  - `ReviewError`; `ReviewSession` with immutable accept/reject decisions, `accept_all`,
    `reject_all`, `render`, `render_all`, and `accepted_document`.
  - Accepted edits are applied to a fresh `Document`; the source document is never mutated.
  - `export_accepted` writes through the preservation-aware DOCX exporter.
- `src/manumint/review/__init__.py`: public exports.
- `scripts/review.py`
  - Non-interactive or `--interactive` review; `--accept-all`, `--reject-all`, `--accept N`,
    `--reject N`; optional `--guidelines`; accepted-only `--output` with `--overwrite` guard.
  - Prints word-level diffs, rewrite flags, and decision counts.

### Tests (Day 8)
- `tests/test_review.py` (14): diff rendering, accept/reject/all, 1-based CLI indices,
  duplicate-block rejection, source immutability, rewrite flags, stale decisions, summary
  counts, and DOCX export/re-ingestion.

### Day 8 Manual Validation
- `scripts/review.py` on the synthetic manuscript produced one proofreading suggestion:
  `teh results shows...` -> `The results show...`.
- Word diff and `minimal (22% word change)` assessment rendered correctly.
- `--accept-all --output reviewed_check.docx` exported the accepted edit.
- SHA-256 of `manuscript.docx` was identical before and after export (`source_unchanged=True`).
- Re-ingesting `reviewed_check.docx` confirmed the accepted text was applied.

---

## Overall Test Results
Tooling: local venv, editable install, `pytest`, `ruff`.

```
179 passed in ~3s
ruff check src tests scripts -> All checks passed.

backup 4 · cli 3 · compare 3 · compliance 23 · config 7 · docx_ingest 8
docx_roundtrip 10 · guards 2 · hardware 5 · integrity 17 · local_model 11
models 3 · polishing 9 · proofreading 28 · review 14 · runtime 17 · session 9
validate 6
```

## What Remains Incomplete
Day 9–10 (by design): reporting/evaluation/benchmarking, audit history, and final
integration/validation/release.

## Estimated Free-Model Capacity Used
- Usage quotas are not exposed by the CLI; 0 provider credentials configured.
- Day 7/8 implementation used local commands, local Python libraries, and local tests only.
- No paid service, remote inference, or journal website access was used.
- Repository fixtures are synthetic and non-confidential.

## Resume Instructions (Day 9)
Paste this to continue:

> Proceed with DAY 9 only. Implement reporting/evaluation/benchmarking and audit history for
> the local-only ManuMint pipeline: summarize suggestions, decisions, integrity/compliance
> findings, and measurable editing metrics; persist an audit trail without manuscript content
> leaving the machine. Use synthetic fixtures. Do not invent journal requirements, do not use
> remote/paid services, and do not start Day 10. Run tests and update CHANGELOG.md,
> PROJECT_STATUS.md, and DAY_COMPLETION_REPORT.md.

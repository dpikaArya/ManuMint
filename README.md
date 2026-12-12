<div align="center">

# ManuMint

**A local, browser-based manuscript language improvement application with human review of every change.**

Version 0.1.0 | Local only | Python + Streamlit | Apache-2.0

Repository: https://github.com/dpikaArya/ManuMint<br>
Local web application: **http://localhost:8501** (no hosted public instance)

</div>

ManuMint helps authors improve scientific English without sending unpublished manuscripts to a
cloud service. It proposes small, reviewable edits, checks that numbers, units, statistics and
citations are preserved, and lets the author accept or reject every suggestion before exporting
a corrected DOCX.

This README follows the **AI System Documentation and Reproducibility Standard (ASDRS), version
1.1**, supplied by the project owner at https://github.com/dpikaArya/README.

## Contents

1. [System identity and overview](#1-system-identity-and-overview)
2. [Why ManuMint was developed](#2-why-manumint-was-developed)
3. [Research and operational gap addressed](#3-research-and-operational-gap-addressed)
4. [System architecture and agentic configuration](#4-system-architecture-and-agentic-configuration)
5. [Tasks and functional capabilities](#5-tasks-and-functional-capabilities)
6. [Input requirements](#6-input-requirements)
7. [Expected output](#7-expected-output)
8. [Performance evaluation and quality validation](#8-performance-evaluation-and-quality-validation)
9. [Limitations and known issues](#9-limitations-and-known-issues)
10. [Installation, access and usage](#10-installation-access-and-usage)
11. [Data privacy and security](#11-data-privacy-and-security)
12. [Reproducibility and version information](#12-reproducibility-and-version-information)
13. [Future development](#13-future-development)
14. [Licence and terms of use](#14-licence-and-terms-of-use)
15. [How to cite ManuMint](#15-how-to-cite-manumint)
16. [Acknowledgements and contact](#16-acknowledgements-and-contact)

## 1. System identity and overview

| Item | Details |
|---|---|
| System name | **ManuMint** |
| Logo | No logo file is supplied; the project name is used as text. |
| One-line description | Local, human-in-the-loop language improvement for scientific manuscripts, with reviewable edits and integrity checks. |
| Version | **0.1.0** in `pyproject.toml`. The local Streamlit interface was added after the `v0.1.0` tag and is on `main`. |
| AI classification | Agentic AI application: deterministic specialist text agents, an integrity gate, a guideline-compliance checker, and optional loopback-only local language model. Human decisions control every edit. |
| Development status | Working local application and v0.1.0 pipeline. Maintained on `main`; no hosted production service. |
| Operating environment | **Local only.** The browser connects to a Streamlit server on `localhost`; manuscript processing stays on the user's computer. |
| Main technologies | Python 3.11+, Streamlit, `python-docx`, `pytest`, `ruff`; optional local Ollama or command-line model runtime. |
| Repository | https://github.com/dpikaArya/ManuMint |
| Web application link | Local address only: **http://localhost:8501** after starting the app. There is no public cloud deployment. |
| Licence | Apache License 2.0; see [`LICENSE`](LICENSE). |

### What the application looks like

When ManuMint opens, the first screen shows two equally prominent choices:

- **QUICK TEXT MODE** — paste text and check grammar instantly (no upload needed).
- **DOCUMENT MODE** — upload and evaluate a complete DOCX manuscript.

The app sections are:

| Section | Purpose |
|---|---|
| **Home** | First screen with Quick Text Mode and Document Mode choices. |
| **Quick Text** | Paste text, check grammar locally, review suggestions, copy/download corrected text. |
| **New Manuscript** | Upload a DOCX, choose an editing mode, and run the local analysis. |
| **Manuscript Editor** | Compare original and corrected text side by side, review each highlighted change, accept or reject it, and export. |
| **Journal Guidelines** | Upload journal guidelines and optional `SOURCE=TARGET` terminology pairs. |
| **Quality Assessment** | Inspect integrity findings, change metrics, guideline outcomes, and run the offline benchmark. |
| **Reports & History** | Download reports and reviewed DOCX files, inspect local storage, and delete individual entries or all app-managed data. |

No programming knowledge is needed to operate the five sections once the application has been
started. Starting the local server requires a one-time terminal command; see
[Installation](#10-installation-access-and-usage).

## 2. Why ManuMint was developed

Scientific manuscripts need language editing, but authors face a difficult trade-off:

- General-purpose grammar tools can rewrite correct scientific prose, alter meaning, or change
  numbers, units, statistics and citations.
- Cloud editing services require uploading unpublished research to a third party.
- Journal-specific language and formatting requirements are often checked manually, repeatedly,
  and without a traceable record.
- Commercial editing can be expensive and slow, especially across multiple revision rounds.
- Existing tools rarely give the author a complete before/after review with an export that
  contains only accepted changes.
- Non-programmers need a graphical workflow rather than command-line scripts alone.

ManuMint was developed to provide a free, local, review-first workflow for scientific language
improvement. It combines small deterministic rule agents with an integrity gate, guideline
compliance checks, an explicit accept/reject review, a preservation-aware DOCX exporter, and a
local editing report.

### Intended users and use cases

| User group | Need | How ManuMint helps |
|---|---|---|
| Researchers and authors | Improve scientific English before submission without cloud upload. | Local analysis, reviewable edits, integrity checks and an accepted-only DOCX export. |
| Students and early-career writers | Learn from visible before/after changes. | Side-by-side review with reasons for every suggestion. |
| Non-technical users | Use a guided workflow rather than a command-line tool. | Five-section browser interface after a one-time local setup. |
| Editors and research groups | Apply terminology and journal language consistently. | User-supplied terminology pairs and explicit guideline checklists. |
| Institutions with confidential manuscripts | Keep unpublished text on controlled computers. | Local-only processing, no manuscript APIs, no account or API key. |

Typical use cases are pre-submission language cleanup, journal-specific terminology alignment,
revision-round consistency checks, and a documented local review trail.

The intended contribution is not a replacement for an author, peer reviewer, or professional
editor. It is a transparent assistant that reduces repetitive language checks while keeping the
author in control of every change.

## 3. Research and operational gap addressed

### 3.1 What the system improves

- **Repetitive proofreading:** common spelling, punctuation, article, preposition, tense and
  agreement issues are detected by local rules.
- **Minimal-intervention review:** each proposed edit is displayed next to the original and must
  be accepted or rejected by the author.
- **Scientific integrity:** numbers, units, statistics and citations are checked before a
  suggestion is offered; meaning-sensitive changes are flagged.
- **Journal guideline checks:** explicit requirements from a local guideline file become a
  traceable checklist instead of an informal manual check.
- **Document preservation:** the source DOCX is never overwritten; export is written to a new
  file, and only accepted edits are applied.
- **Auditability:** a local report records decisions, integrity outcomes, optional compliance
  outcomes and word metrics; history is inspectable and deletable.
- **Accessibility:** a browser interface removes the need for users to write Python to review a
  manuscript.

### 3.2 Comparative table

This table separates measured results from anticipated benefits. No controlled time-and-motion
study has been performed, so **no time-saving percentage is claimed**.

| Parameter | Conventional workflow | ManuMint workflow | Evidence status |
|---|---|---|---|
| Processing time | Author reads and edits manually; time varies by manuscript and editor. | Local analysis is fast on the tested fixtures, but end-to-end time has not been benchmarked. | **Not measured**; no time-saving claim. |
| Manual operations | Full manual reading, correction and consistency checking. | Author still reviews every suggestion and guideline row; repetitive detection is automated. | Workflow design; not a timed study. |
| Error detection | Manual checks, or general grammar tools without scientific guards. | Deterministic integrity gate blocks changes to numbers, units, statistics and citations; meaning-sensitive changes are flagged. | Covered by automated tests; see [Section 8](#8-performance-evaluation-and-quality-validation). |
| Quality assurance | Ad hoc proofreading and guideline review. | Fixed 12-case synthetic benchmark, 214 automated tests, UI smoke tests, and local reports. | Measured on synthetic fixtures; not a general accuracy guarantee. |
| Reproducibility | Depends on editor, tool version and manual notes. | Deterministic rule pipeline, versioned source, benchmark JSON and local editing reports. | Reproducible on the documented environment. |
| Cost | Professional editing or paid grammar services may charge per word or subscription. | Free and open source; no API keys or per-use service fees. Local hardware and user time are still required. | Structural cost claim, not a priced study. |
| Accessibility | Often requires technical setup or knowledge of journal rules. | Five-section browser UI; no coding needed for normal operation after startup. | Implemented and smoke-tested. |
| Scientific integrity | Manual spotting of changed numbers, units or citations. | Blocking checks plus warning flags before suggestions reach review. | Tested with adversarial synthetic cases. |

**Measured evidence available now:** 12/12 synthetic benchmark cases passing, 12/12 integrity
preservation on those cases, 0 false positives, 0 false negatives, and 214 passing automated
tests. These figures describe the bundled fixtures, not a claim of general scientific accuracy.

## 4. System architecture and agentic configuration

### 4.1 Architecture diagram

```text
Browser at http://localhost:8501
        |
        v
Streamlit pages (manumint.ui.streamlit_app)
  New Manuscript | Manuscript Editor | Journal Guidelines
  Quality Assessment | Reports & History
        |
        v
UI service (manumint.ui.service)  -- no Streamlit imports
  upload copies | review state | export | reports | history | deletion
        |
        v
EditingSession orchestrator (manumint.core.session)
  |
  +--> ProofreadingAgent
  +--> PolishingAgent (academic polishing / journal modes)
  +--> JournalLanguageAgent (user-supplied terms only)
  +--> LocalModelAgent (optional, loopback-only)
  |
  +--> IntegrityChecker (per-suggestion and document checks)
  +--> ComplianceAgent (only when guidelines are supplied)
        |
        v
ReviewSession (immutable accept/reject decisions)
        |
        v
DocxManuscript exporter (new DOCX; original untouched)
        |
        v
Editing report + local history + optional audit entry
        |
        v
Evaluation benchmark (separate, deterministic, offline)
```

### 4.2 Processing layers

| Layer | Responsibility |
|---|---|
| Input layer | DOCX upload, guideline upload, mode selection and optional terminology pairs. |
| Interface layer | Five Streamlit sections; rendering, navigation and user actions only. |
| Application service layer | UI-agnostic upload storage, analysis calls, review decisions, export, reports, history, benchmark and deletion. |
| Orchestration layer | `EditingSession` selects agents for the mode and composes suggestions per block. |
| Language-agent layer | Deterministic proofreading, conservative polishing, user-term journal language, optional local model. |
| Validation and quality layer | Integrity checks, minimal-intervention warnings, compliance checklist, report metrics, benchmark. |
| Output layer | Reviewed DOCX, JSON editing report, JSONL history/audit, downloadable files. |
| Feedback layer | Author decisions, guideline re-analysis, quality inspection, history review and deletion. |

### 4.3 Agent and component roles (mandatory two-column form)

| Agent or component | Role in system configuration and quality |
|---|---|
| **EditingSession** (orchestrator) | Selects the agents for the chosen mode, runs them in order per block, merges reasons, applies the integrity gate, and attaches compliance results. |
| **ProofreadingAgent** | Detects high-precision grammar, spelling, punctuation, article, preposition, tense, agreement and capitalization issues. |
| **PolishingAgent** | Adds conservative clarity and concision suggestions in academic polishing and journal modes. |
| **JournalLanguageAgent** | Applies only terminology explicitly supplied by the author; it does not invent journal rules. |
| **LocalModelAgent** (optional) | Uses an already-installed local model through a loopback-only runtime, with graceful degradation when unavailable. |
| **ComplianceAgent** | Parses local guideline files and produces a traceable checklist; it does not rewrite text or infer missing rules. |
| **IntegrityChecker** (component) | Blocks unsafe numeric/unit/statistic/citation changes and flags meaning-sensitive edits and document consistency issues. |
| **ReviewSession** (component) | Holds immutable accept/reject decisions and builds an accepted-only document copy. |
| **DocxManuscript exporter** (component) | Preserves source structure and formatting where possible, writes a new file, and refuses unsafe or stale edits. |
| **Reporting and AuditLog** (components) | Build local editing reports with privacy-preserving defaults and append schema-checked JSONL history. |
| **Evaluation benchmark** (component) | Runs a fixed synthetic dataset through the local pipeline and measures exact-match accuracy and integrity preservation. |
| **UI service and Streamlit pages** (components) | Provide the non-technical browser workflow and local storage controls; neither owns manuscript-processing logic. |

### 4.4 Agent-by-agent responsibilities

#### Orchestrator: `EditingSession`

- **Primary responsibility:** Configure the pipeline for proofreading, academic polishing or
  journal compliance.
- **Input received:** Structured `Document`, `ManuMintConfig`, optional `JournalProfile`,
  optional local runtime and optional `ComplianceAgent`.
- **Processing performed:** Selects applicable agents per block, merges their output, records
  provenance and reasons, and applies integrity checks before creating suggestions.
- **Output generated:** `EditingResult` containing suggestions, agent names, integrity findings,
  blocked suggestions, notes and optional compliance report.
- **Interaction:** Calls language agents, `IntegrityChecker`, and `ComplianceAgent`; its result
  is consumed by the review session and reporting layer.
- **Validation and error handling:** Refuses journal-specific mode without a `JournalProfile`;
  blocks suggestions that violate integrity gates; records skipped optional local models.

#### `ProofreadingAgent`

- **Primary responsibility:** High-precision local proofreading.
- **Input received:** Paragraph or caption text and its block metadata.
- **Processing performed:** Rule-based spelling, repeated-word, a/an, preposition, tense,
  plural-agreement, punctuation-spacing and paragraph-capitalization checks.
- **Output generated:** A `ReviewResult` with corrected text, reasons and a grammar suggestion
  kind, or unchanged text.
- **Interaction:** Runs first in every mode; its output may be passed to later agents.
- **Validation and error handling:** Skips headings, tables and references; returns unchanged
  text when no rule applies; a numeric guard prevents unsafe rewrites.

#### `PolishingAgent`

- **Primary responsibility:** Conservative clarity and concision suggestions.
- **Input received:** Text produced by earlier agents for the same block.
- **Processing performed:** Applies a small set of high-confidence substitutions such as
  `in order to` -> `to`, `prior to` -> `before`, and `utilize` -> `use`.
- **Output generated:** A clarity/concision suggestion or unchanged text.
- **Interaction:** Runs after proofreading in academic polishing and journal modes.
- **Validation and error handling:** Only approved rule pairs are used; downstream integrity
  checks still apply.

#### `JournalLanguageAgent`

- **Primary responsibility:** Apply user-supplied journal terminology.
- **Input received:** Text and a `JournalProfile` containing explicit preferred-term mappings.
- **Processing performed:** Case-aware whole-word substitutions from the supplied mappings.
- **Output generated:** A compliance-kind suggestion with the reason for each substitution.
- **Interaction:** Runs only in journal-specific mode; works with, but does not replace, the
  compliance checklist.
- **Validation and error handling:** Rejects empty source or target terms; no journal rules are
  inferred from a journal name.

#### `LocalModelAgent` (optional)

- **Primary responsibility:** Optional local-model language suggestions.
- **Input received:** Block text and an installed local runtime (Ollama or a local command).
- **Processing performed:** Sends a prompt only to a loopback endpoint or local executable and
  cleans the returned revision.
- **Output generated:** A reviewable local-model suggestion, or a skip note when unavailable.
- **Interaction:** Runs after deterministic agents; its output still passes through integrity
  checks and author review.
- **Validation and error handling:** Rejects remote hosts, credentials, URL arguments and
  network helper executables; degrades gracefully when the model is absent.

#### `ComplianceAgent`

- **Primary responsibility:** Check a manuscript against explicitly supplied guidelines.
- **Input received:** Local `.txt`, `.md` or `.docx` guideline file and the structured document.
- **Processing performed:** Extracts recognized requirement statements and evaluates checklist
  categories such as abstract, headings, keywords, spelling, references and word limits.
- **Output generated:** `ComplianceReport` with pass, fail or unverifiable rows and source text.
- **Interaction:** Attached to an editing session by the UI service; failures are displayed in
  Quality Assessment and stored in reports.
- **Validation and error handling:** Unrecognized requirements remain unverifiable for manual
  review; it never rewrites text or invents rules.

### 4.5 Non-agent components

| Component | Input | Processing | Output | Interaction and error handling |
|---|---|---|---|---|
| `IntegrityChecker` | Original and proposed text, plus the full document | Numeric/unit/statistic/citation comparisons, meaning-change flags, abbreviation and figure/table consistency checks | `IntegrityReport`, blocked suggestions | Runs before suggestions are offered; errors block a change. |
| `ReviewSession` | Document and suggestions | Immutable per-item decisions; accepted-document construction | Review state and accepted copy | Refuses stale or conflicting edits; never mutates the source. |
| `DocxManuscript` | Source DOCX and accepted document | Body-order extraction; fresh-copy reconstruction | New DOCX | Refuses overwrite by default; preserves styles, tables and run formatting where possible. |
| Reporting/audit | Review session, document, result | Counts, reasons, integrity/compliance outcomes, word metrics, optional redaction | JSON report and JSONL audit entry | Schema validation; text redacted by default. |
| Evaluation benchmark | Fixed synthetic cases | Runs each case through the local pipeline | `BenchmarkReport` and JSON | Deterministic and offline; no confidential data. |
| UI service | Uploads and author actions | Local copies, analysis, decisions, export, history, deletion | UI-ready data and local files | Rejects invalid formats, empty files and oversized uploads. |
| Streamlit pages | Service data and user actions | Rendering, navigation and confirmations | Browser screens | Contains no manuscript engine; AppTest coverage checks navigation and privacy text. |

## 5. Tasks and functional capabilities

### 5.1 Implemented

**Input management**

- Upload `.docx` manuscripts through the browser.
- Upload `.txt`, `.md` or `.docx` journal guidelines.
- Select proofreading, academic polishing or journal compliance.
- Add optional `SOURCE=TARGET` terminology pairs.
- Store private working copies without overwriting the uploaded original.

**Core processing**

- Extract headings, paragraphs, captions, tables and references in body order.
- Run deterministic proofreading and conservative polishing agents.
- Apply user-supplied journal terminology only in journal mode.
- Optionally use an installed local model through a loopback-only runtime.
- Attach guideline compliance checklists when guidelines are supplied.

**Quality assurance and validation**

- Block changes that alter numbers, units, statistics or citations.
- Flag negation, direction, modality, quantity, causal and significance changes.
- Check abbreviation and terminology consistency.
- Check figure/table label references.
- Flag broad rewrites with minimal-intervention warnings.
- Display integrity findings, guideline outcomes and word-change metrics.

**Review and export**

- Show original and corrected text side by side.
- Highlight individual deleted and inserted words.
- Accept, reject or reset each suggestion.
- Accept all, reject all or reset all decisions.
- Require confirmation when pending suggestions remain before export.
- Export only accepted suggestions to a new DOCX.

**Reporting, history and evaluation**

- Generate a detailed JSON editing report.
- Redact suggestion text by default, while storing hashes and lengths.
- Maintain local editing history and an optional JSONL audit log.
- Download reports and reviewed DOCX files.
- Delete one history entry or all app-managed UI data.
- Run the fixed 12-case local benchmark.
- Inspect local storage usage.

### 5.2 Planned, not implemented

- Broader grammar and style coverage.
- A larger held-out evaluation corpus and baseline comparison.
- Local-model benchmark results across installed models.
- Multi-suggestion-per-block review when agents conflict.
- Formatting preservation when a paragraph contains mixed inline runs.
- Automated README completeness validation inside ManuMint (not part of the current app).

## 6. Input requirements

### 6.1 Supported input

| Input | Format | Required? | Notes |
|---|---|---|---|
| Manuscript | `.docx` | Yes | Uploaded in New Manuscript. The original file is not modified. |
| Editing mode | Proofreading, Academic polishing, Journal compliance | Yes | Selected in the interface. |
| Journal guidelines | `.txt`, `.md`, `.docx` | Optional | Required only for a guideline checklist; no rules are inferred from a journal name. |
| Terminology pairs | Text lines in `SOURCE=TARGET` form | Optional | Applied only in Journal compliance mode. |
| Sample manuscript | [`docs/examples/sample_manuscript.docx`](docs/examples/sample_manuscript.docx) | Optional | Synthetic, non-confidential example. |
| Sample guidelines | [`docs/examples/sample_guidelines.txt`](docs/examples/sample_guidelines.txt) | Optional | Synthetic example guidelines. |

### 6.2 Input limits and preparation

- The web interface accepts manuscript and guideline files up to **50 MB** each.
- Use a `.docx` file; `.doc`, PDF, scanned images and plain text manuscripts are not accepted by
  the manuscript uploader.
- Keep the manuscript in normal Word paragraphs, headings, tables, captions and reference lists.
  Embedded objects and unusual Word features have not been validated for preservation.
- Password-protected or encrypted DOCX files have not been validated; use an unprotected copy.
- For journal compliance, provide the journal's own guideline text. Do not rely on ManuMint to
  guess requirements from the journal name.
- Terminology pairs are one per line, for example:

```text
color=colour
analyze=analyse
behavior=behaviour
```

### 6.3 Acceptable and unacceptable examples

| Status | Example | Reason |
|---|---|---|
| Acceptable | `sample_manuscript.docx` with headings, body paragraphs, a table and references | Supported DOCX structure. |
| Acceptable | `guidelines.txt` containing explicit statements such as "The abstract must not exceed 250 words." | Local guideline parsing. |
| Unacceptable | `manuscript.pdf` | PDF is not a supported manuscript format. |
| Unacceptable | `manuscript.doc` or `manuscript.txt` | The uploader requires `.docx`. |
| Unacceptable | A 75 MB DOCX | Exceeds the 50 MB interface limit. |
| Unacceptable | A guideline containing only a journal name | ManuMint does not invent rules from a journal name. |

## 7. Expected output

### 7.1 Output files

| Output | Description | Format |
|---|---|---|
| Reviewed manuscript | New DOCX containing only accepted suggestions; the source remains unchanged. | `.docx` |
| Editing report | Decisions, reasons, integrity/compliance counts, word metrics; text redacted by default. | `.json` |
| History index | Append-only list of local passes under the UI workspace. | `.jsonl` |
| Audit entry | Optional schema-checked pass record when an export is recorded. | `.jsonl` |
| Benchmark result | Accuracy, false positives/negatives, preservation and per-case results. | `.json` or console text |
| UI download | Reviewed DOCX and report downloaded from the browser. | `.docx`, `.json` |

### 7.2 Sample output files

- [Sample reviewed DOCX](docs/examples/sample_reviewed.docx)
- [Sample editing report](docs/examples/sample_editing_report.json)
- [Sample benchmark result](docs/examples/sample_benchmark.json)

The sample report shows one accepted proofreading change. The `original_text` and
`proposed_text` fields are empty by design: reports redact manuscript prose unless the caller
explicitly opts in. Hashes and character counts allow the change to be verified without storing
the text. The report records the document name, mode, counts, integrity outcome, optional
compliance outcome and word metrics.

The sample reviewed DOCX is generated from the synthetic sample manuscript. It is not a
real manuscript and contains no confidential content.

### 7.3 How to interpret the editing report

- `counts.accepted`, `counts.rejected`, `counts.pending`: author decisions.
- `counts.flagged`: suggestions with minimal-intervention warnings.
- `integrity.errors` and `integrity.warnings`: scientific-integrity findings.
- `compliance.passed`, `failed` and `unverifiable`: guideline checklist outcomes, when used.
- `words.before`, `after`, `delta` and `mean_change_ratio`: effect of accepted edits.
- `suggestions[].original_sha256` and `proposed_sha256`: verifiable text fingerprints.
- `suggestions[].original_text` / `proposed_text`: empty unless text retention is explicitly
  enabled by a command-line caller.

## 8. Performance evaluation and quality validation

### 8.1 Test dataset

- **Source:** synthetic, non-confidential benchmark cases bundled with the package.
- **Path:** [`src/manumint/evaluation/data/evaluation_cases.json`](src/manumint/evaluation/data/evaluation_cases.json).
- **Size:** 12 cases across proofreading and academic polishing, including correct no-change
  cases and cases with numbers, units and citations that must be preserved.
- **Purpose:** regression testing of the deterministic pipeline, not a claim of performance on
  real manuscripts.
- **Licence:** The synthetic fixtures are part of ManuMint and are covered by Apache-2.0.

### 8.2 Evaluation methodology

Each case is converted to a one-block document, processed by the local pipeline, and compared
with the expected output. The benchmark records:

- exact-match pass/fail,
- false positives and false negatives,
- mismatches,
- mean word change ratio,
- preservation of numbers, units, statistics and citations.

The benchmark is deterministic and offline. It does not use random seeds or external services.

### 8.3 Current measured results

| Metric | Result | Scope |
|---|---|---|
| Benchmark cases | **12/12 passed** | Bundled synthetic dataset |
| Benchmark accuracy | **100% on the 12 cases** | Exact match on synthetic fixtures only |
| Integrity preservation | **12/12** | Numbers, units, statistics and citations on those cases |
| False positives | **0** | Bundled synthetic dataset |
| False negatives | **0** | Bundled synthetic dataset |
| Automated tests | **214 passed** | Local Windows test run on 2026-12-10 |
| UI smoke tests | **4 passed** | AppTest: start, five sections, privacy text, benchmark |
| Lint | `ruff` clean | `src`, `tests`, `scripts`, `app.py` |
| Local server smoke check | HTTP 200 | `http://localhost:8502` during verification; normal port is 8501 |

These are bounded measurements on synthetic fixtures. They are **not** a general accuracy,
reliability or time-saving claim for arbitrary manuscripts.

### 8.4 Baseline comparison and processing time

No baseline editor, commercial grammar tool or controlled time study has been run. Processing
time for real manuscripts has not been benchmarked. The project therefore makes no measured
time-saving claim and no comparison claim against other tools.

### 8.5 Testing coverage

- **Unit tests:** configuration, models, agents, DOCX ingestion, integrity, compliance, review,
  reporting, evaluation, inference guards and UI service.
- **Integration tests:** pipeline ordering, local-model degradation, integrity gating, guideline
  checklists, accept/reject export, reports, audit history and end-to-end DOCX round trips.
- **UI tests:** `streamlit.testing.v1.AppTest` starts the app, visits all five sections, checks
  the privacy statement, and runs the benchmark.
- **Reproducibility:** the benchmark is deterministic; reports record the output and metrics.

### 8.6 Known test failures

No failures were present in the documented Windows run. The automated suite was not run on
macOS/Linux in continuous integration, and no CI pipeline is configured. Commands in this README
were executed in the documented Windows environment unless stated otherwise.

## 9. Limitations and known issues

### 9.1 Technical and model limitations

- The deterministic agents are high-precision rule engines, not full grammar or style models.
  They intentionally miss many issues rather than make unsafe broad rewrites.
- The optional local model depends on the user's installed model and hardware; CPU-only
  generation can be slow.
- Meaning checks are conservative heuristics that flag likely changes; they are not semantic
  proof.
- Compliance parsing is statement-based and deliberately conservative. Complex tables or prose
  guidelines may produce unverifiable rows requiring manual review.
- Spelling checks use a small local US/UK variant list; reference checks are format heuristics,
  not full bibliographic validation.
- Review currently supports one suggestion per block because the pipeline merges agents per
  block.
- A paragraph edit preserves formatting from its first run; mixed inline formatting in an edited
  paragraph can collapse. Unchanged paragraphs and tables pass through untouched.
- The web interface is a single-user local Streamlit app, not a multi-user server.
- ManuMint accepts DOCX manuscripts only. Password-protected and unusual DOCX files have not
  been validated.

### 9.2 Human supervision

The author must review every suggestion, confirm pending decisions before export, and inspect
integrity and guideline findings. ManuMint does not replace scientific judgement, peer review or
professional language editing.

### 9.3 Unsupported or out of scope

- Cloud processing, external manuscript APIs, paid models, API keys and hosted accounts.
- PDF, `.doc`, scanned images and plain-text manuscripts.
- Automatic rewriting without author approval.
- Journal-rule invention from a journal name.
- A public multi-user deployment.
- MCP server access (not implemented).

## 10. Installation, access and usage

### A. Non-technical users

There is no hosted public website. ManuMint runs locally, so someone must perform the one-time
installation on the computer that will process the manuscript. After the local server is
started, the normal workflow needs no programming knowledge.

**One-time setup (ask a technical colleague if needed)**

1. Install Python 3.11 or later from https://www.python.org/downloads/.
2. Install Git from https://git-scm.com/downloads.
3. Open PowerShell in the folder where you want ManuMint.
4. Run the Windows commands in [Section B](#b-windows-users).
5. Start the app with `python scripts/run_ui.py`.
6. Open **http://localhost:8501** in a browser.

**Using the app**

1. Open **New Manuscript**.
2. Click **Choose a .docx manuscript** and select your file.
3. Choose **Proofreading**, **Academic polishing** or **Journal compliance**.
4. Click **Analyze manuscript**.
5. Open **Manuscript Editor**.
6. Read the original and corrected panels. Accept or reject each highlighted change.
7. Confirm that you reviewed every suggestion.
8. Click **Export reviewed DOCX** and download the file.
9. Open **Reports & History** to download the report or review previous passes.
10. Use **Delete all local UI data** when you want to remove app-managed copies.

Screenshots are not included in this repository. Every control is labelled with the exact
section and button names above. If the browser cannot connect, confirm that the terminal running
`python scripts/run_ui.py` is still open and that it reports the local URL.

### B. Windows users

Requirements: Windows, Python 3.11+, Git, and a browser.

```powershell
git clone https://github.com/dpikaArya/ManuMint.git
cd ManuMint
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
python scripts/run_ui.py
```

Open **http://localhost:8501**. The server binds to `localhost` only. If PowerShell blocks
activation, use:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Alternative start command:

```powershell
streamlit run app.py
```

`requirements.txt` and `requirements-dev.txt` are thin wrappers around `pyproject.toml`, so
`pip install -r requirements-dev.txt` also works.

### C. macOS and Linux users

Requirements: Python 3.11+, Git, and a browser.

```bash
git clone https://github.com/dpikaArya/ManuMint.git
cd ManuMint
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
python scripts/run_ui.py
```

Open **http://localhost:8501**. The same local-only server rules apply. The documented test run
was performed on Windows; these commands have not been independently verified on every macOS or
Linux distribution.

### D. VS Code users

1. Open VS Code and choose **File > Open Folder**, then select the ManuMint folder.
2. Open a terminal with **Terminal > New Terminal**.
3. Select the project virtual environment as the Python interpreter.
4. Install dependencies with `pip install -e ".[dev]"`.
5. Run the app with `python scripts/run_ui.py`.
6. Use the **Run and Debug** panel to debug `app.py` if needed.
7. Run tests with `python -m pytest -q` and lint with
   `python -m ruff check src tests scripts app.py`.

The VS Code Python extension is recommended but not required.

### E. OpenCode users

1. Open the ManuMint repository folder in OpenCode.
2. Ask OpenCode to inspect `README.md`, `docs/ARCHITECTURE.md`, `src/manumint/ui/` and
   `src/manumint/core/session.py`.
3. Run `python -m pytest -q` before changing behaviour.
4. Keep the UI-agnostic service boundary: manuscript logic belongs in the backend, not
   `streamlit_app.py`.
5. Run `python -m ruff check src tests scripts app.py` after edits.
6. Add or update tests for every changed behaviour.
7. Do not add cloud APIs, credentials, telemetry, or automatic source-file overwrites.

### F. Terminal and PowerShell command explanations

| Command | What it does |
|---|---|
| `git clone <url>` | Copies the repository to your computer. |
| `cd ManuMint` | Enters the project folder. |
| `python -m venv .venv` | Creates an isolated Python environment. |
| `.\.venv\Scripts\Activate.ps1` | Activates that environment in Windows PowerShell. |
| `source .venv/bin/activate` | Activates it on macOS/Linux. |
| `python -m pip install --upgrade pip` | Updates the package installer. |
| `pip install -e ".[dev]"` | Installs ManuMint in editable mode plus test tools. |
| `python scripts/run_ui.py` | Starts the local web app. |
| `streamlit run app.py` | Starts the app directly if `streamlit` is on the path. |
| `python -m pytest -q` | Runs the automated tests. |
| `python -m ruff check src tests scripts app.py` | Runs lint checks. |

### G. MCP access

ManuMint does **not** currently provide an MCP server, endpoint or client connection. There is
no MCP tool surface to connect. Use the local web interface for normal operation or the scripts
in `scripts/` for staged command-line work.

## 11. Data privacy and security

### 11.1 Processing location

All manuscript processing runs on the user's computer. The browser connects to a Streamlit
server bound to `localhost`. No manuscript or guideline content is sent to a cloud service,
external API or paid model by the application.

### 11.2 External dependencies and transmission

- No external manuscript-processing API is used.
- No API keys, accounts or credentials are required.
- Streamlit usage statistics are disabled in [`.streamlit/config.toml`](.streamlit/config.toml).
- The optional local model runtime accepts loopback endpoints only and rejects remote hosts,
  credentials and network helper executables.
- Third-party Python packages are installed locally. ManuMint itself does not transmit
  manuscript content to them over the network.

### 11.3 File retention and temporary handling

The app stores private working copies under the default local workspace:

```text
data/runtime/ui_workspace/
  uploads/      # uploaded manuscript copies
  guidelines/   # uploaded guideline copies
  outputs/      # reviewed DOCX exports
  history/      # editing reports and index
  audit.jsonl   # optional local audit entries
```

- Files remain until the user deletes a history entry or uses **Delete all local UI data**.
- The app does not automatically expire local files.
- Deletion removes app-managed files under that workspace; it does not touch the user's original
  upload location or unrelated files.
- The test suite uses temporary directories and synthetic fixtures, not confidential data.

### 11.4 User responsibilities

- Use an appropriately secured computer and account for unpublished manuscripts.
- Do not upload confidential third-party manuscripts without permission.
- Back up files you need; deletion from ManuMint is intentional.
- Review reports and exported manuscripts before submission.
- If you enable an optional local model, follow that model's own licence and security guidance.

## 12. Reproducibility and version information

### 12.1 Software versions

| Component | Version or constraint |
|---|---|
| ManuMint package | `0.1.0` |
| Python | `>=3.11`; tested with Python 3.14.7 on Windows |
| `python-docx` | `>=1.1,<2` |
| `streamlit` | `>=1.40,<2`; tested with 1.68.x |
| `pytest` | `>=8.0` in the `dev` extra |
| `ruff` | `>=0.6.0` in the `dev` extra |
| Local model | Optional; no model is bundled or downloaded |

### 12.2 Determinism and configuration

- The deterministic rule pipeline does not use random seeds.
- Benchmark cases and expected outputs are fixed in
  `src/manumint/evaluation/data/evaluation_cases.json`.
- The selected editing mode, optional guideline file and optional terminology pairs are the
  main processing parameters.
- Streamlit server settings are in `.streamlit/config.toml`.
- Local workspace location can be overridden with the `MANUMINT_UI_ROOT` environment variable.

### 12.3 Execution records

- Each pass can write a JSON editing report.
- History entries are appended to `history/index.jsonl`.
- Export passes can append a schema-checked entry to `audit.jsonl`.
- The benchmark can be rerun with `python scripts/benchmark.py --strict`.
- The sample benchmark result is
  [`docs/examples/sample_benchmark.json`](docs/examples/sample_benchmark.json).

### 12.4 Version-specific verification

The documented verification for this version is:

```powershell
python -m pytest -q
python -m ruff check src tests scripts app.py
python scripts/benchmark.py --strict
```

Expected at the time of writing: **214 tests pass**, lint is clean, and the benchmark reports
12/12 passing with 12/12 integrity preservation. The test counts and benchmark results are tied
to the documented environment and synthetic dataset.

## 13. Future development

Planned improvements, not yet implemented:

- Broader and more accurate grammar/style coverage while preserving minimal intervention.
- A held-out anonymized evaluation corpus and comparison with a documented baseline.
- Local-model evaluation across installed models and hardware profiles.
- More complete formatting preservation for mixed-run paragraphs.
- Multi-suggestion review per block when agents conflict.
- Richer report views and export formats in addition to JSON.
- Optional documentation-completeness checks for project maintainers.
- Continuous integration across Windows, macOS and Linux.

These are proposals, not available functionality.

## 14. Licence and terms of use

ManuMint is released under the **Apache License 2.0**. See [`LICENSE`](LICENSE).

You may use, modify and redistribute the software under the terms of that licence, including
its attribution and notice requirements. The licence does not grant rights to third-party
manuscripts or data processed with the software.

| Permission or term | Status under Apache-2.0 |
|---|---|
| Commercial use | Permitted. |
| Modification | Permitted. |
| Redistribution | Permitted, subject to licence and notice requirements. |
| Private use | Permitted. |
| Patent grant | Explicit patent licence is included, subject to its termination terms. |
| Warranty | Provided "as is", without warranties or conditions. |
| Liability | Limited as stated in the licence. |

Third-party components:

| Component | Licence |
|---|---|
| Streamlit | Apache License 2.0 |
| `python-docx` | MIT License |
| `pytest` | MIT License |
| `ruff` | MIT License |

Optional local models remain subject to their own licences. No model is bundled or downloaded
by ManuMint.

## 15. How to cite ManuMint

### 15.1 Recommended citation

Arya D (2026). *ManuMint: Local, human-in-the-loop manuscript language
improvement* (Version 0.1.0) [Computer software].
https://github.com/dpikaArya/ManuMint

### 15.2 BibTeX

```bibtex
@software{manumint2026,
  author  = {Arya D},
  title   = {ManuMint: Local, Human-in-the-Loop Manuscript Language Improvement},
  year    = {2026},
  version = {0.1.0},
  url     = {https://github.com/dpikaArya/ManuMint},
  license = {Apache-2.0}
}
```

### 15.3 Version-specific citation

Cite the version and repository commit used for your work. Replace `<commit-hash>` with the
output of `git rev-parse HEAD` for the checkout you ran:

> Arya D. (2026). *ManuMint* (Version 0.1.0, commit `<commit-hash>`)
> [Computer software]. https://github.com/dpikaArya/ManuMint

### 15.4 DOI and archival release

No DOI or archival repository deposit is currently available. If an archival release is created,
add its DOI here and cite that version.

### 15.5 Underlying methods and tools

If you describe the implementation, cite the software dependencies you used and the ASDRS
documentation standard where appropriate. The deterministic rules are project-specific; the
optional local model should be cited according to the model's own documentation.

## 16. Acknowledgements and contact

- **Contributors:** ManuMint Contributors.
- **Institutions and funding:** No institutional funding or sponsorship is declared in this
  repository.
- **Support:** Open an issue at https://github.com/dpikaArya/ManuMint/issues.
- **Contributions:** Pull requests are welcome. Keep changes local-first, add tests, preserve
  the UI/backend boundary, and document any new dependency or privacy effect.
- **Documentation standard:** This README follows ASDRS v1.1 from
  https://github.com/dpikaArya/README. A high documentation-completeness score would describe
  documentation only, not scientific validity or software accuracy.

---

**Privacy reminder:** ManuMint is designed for local use. Do not expose the Streamlit server to
a public network, and do not upload manuscripts you are not authorised to process.


## Advanced Grammar Benchmark (Case 001)

- Fixture (reference data only): `tests/fixtures/grammar/benchmark_case_001.json` (20 annotated errors covering 14 categories: dangling modifier, subject-verb agreement, pronoun case, their/there confusion, comma splice/however, neither+singular verb, should/could/would of, plural agreement, pronoun case after preposition, every one+singular, its/it's, who's/whose, lay/lie, than/then).
- Run: `python scripts/grammar_benchmark.py` (or `python scripts/grammar_benchmark.py --case tests/fixtures/grammar/benchmark_case_001.json --json`).
- Latest measured result (generic engine, no hardcoded passage): TP=20, FP=0, FN=0, Precision=1.000, Recall=1.000, F1=1.000 (per-category recall 1.0). Missed errors: none on this case.
- The engine is rule-based/context-aware and runs locally (no paid/cloud APIs, no manuscript content sent externally). It also flags uncertain structural issues (e.g., dangling modifier) for review and avoids flagging correct forms (e.g., transitive “laying it flat…”).
- Limitation: rule-based coverage is not perfect grammar correction; ambiguous/style cases may be left for human review.

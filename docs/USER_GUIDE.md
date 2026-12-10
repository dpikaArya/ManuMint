# ManuMint User Guide

This guide explains how to use the local ManuMint web application. No programming knowledge is
required for routine use after the one-time local start.

## Start ManuMint

1. Install Python 3.11+.
2. In the ManuMint folder, install dependencies once:
   - `pip install -r requirements.txt`
3. Start the app:
   - `python -m streamlit run app.py`
4. Open the local address shown in the terminal (usually `http://localhost:8501`).

ManuMint runs locally on your computer. Manuscripts and pasted text are not sent to cloud or
external AI services.

## First screen: choose a mode

When ManuMint opens, you will see two options:

### Quick Text Mode
Use this to paste text and check grammar instantly.
- Best for: a sentence, paragraph, abstract, or a research section.
- You can review suggestions, accept/reject them, copy corrected text, or download it.

### Document Mode
Use this to upload and evaluate a complete Word manuscript (`.docx`).
- Best for: full manuscripts, journal guideline checks, and reviewed DOCX export.

Both modes use the same local language intelligence, integrity checks, and learning preferences.

## Quick Text Mode

1. Click **Open Quick Text Mode** on the homepage.
2. Paste your text into the large text box.
3. Choose an editing mode:
   - **Proofreading** (default): grammar, spelling, punctuation, agreement, articles, tense.
   - **Academic Polishing**: proofreading plus cautious clarity/concision improvements.
   - **Journal Compliance**: applies your attached guideline/terminology settings where relevant.
4. Click **Check Grammar**.
5. Review suggestions:
   - Original and proposed text are shown side by side.
   - Each suggestion includes a reason, category, confidence, and uncertainty note.
   - Click **Accept**, **Reject**, or **Set pending**.
   - You can also **Accept all**, **Reject all**, or **Reset decisions**.
6. Copy or download the corrected text:
   - **Download corrected text (.txt)**
   - **Download corrected text (.docx)**
   - Copy from the "Copy corrected text" box.
7. Click **Run final validation** to independently recheck the corrected text.

### Final validation status
- **PASS**: no known unresolved grammar errors remain.
- **REVIEW REQUIRED**: no known unresolved grammar errors, but warnings or pending items remain.
- **FAIL**: unresolved grammar issues remain.

ManuMint does not issue PASS when known unresolved grammar errors remain.

## Document Mode

1. Click **Open Document Mode** on the homepage.
2. Upload a `.docx` manuscript.
3. Select an editing mode and click **Analyze manuscript**.
4. Open **Manuscript Editor** to review suggestions.
5. Accept/reject changes (pending suggestions are never applied).
6. Export a reviewed DOCX. The original uploaded file is never modified.

## Journal Guidelines

- Upload guideline files (`.txt`, `.md`, `.docx`) in **Journal Guidelines**.
- ManuMint extracts only rules present in the file; it does not invent requirements.
- Optional terminology pairs can be added as `SOURCE=TARGET` (one per line).

## Learning from your decisions

When "Learn from my decisions" is enabled in Quick Text Mode, ManuMint stores suggestion decisions
(accepted/rejected/modified) locally to improve future suggestions. It does **not** store full
pasted passages or manuscripts unnecessarily. You can turn learning off at any time.

In Document Mode, accepted/rejected decisions can be recorded into the local learning profile when
you export or run final quality validation.

## ManuMint Intelligence Centre

Open **ManuMint Intelligence Centre** to view:
- Author writing profile / learned preferences
- Learned grammar/error patterns
- Accepted and rejected corrections
- Learning history
- Benchmark performance
- Model/rule version
- Reset, backup, export, and delete controls

All learning data stays local. You can delete records, export a JSON profile, back up the SQLite
database, or reset the learning profile.

## Final quality gate

In **Quality Assessment**, use **Run final quality validation** to independently recheck the full
corrected manuscript. The report includes sentences evaluated, issues detected, corrections
accepted/rejected, unresolved issues, grammar/structure/integrity/formatting/voice notes, and a
final status:
- **PASS**: no known unresolved language errors detected by configured checks.
- **REVIEW REQUIRED**: warnings/ambiguous issues need human review.
- **FAIL**: known unresolved language or integrity errors remain.

## Privacy and local storage

- Processing is local.
- No manuscript text is sent to external AI services.
- Original uploads are never overwritten.
- Reports/exports/history are stored under the local app workspace (`data/runtime/ui_workspace/` by
  default) and can be deleted from **Reports & History**.

## Troubleshooting

- **No suggestions found**: the text may already be clean for the selected mode.
- **Text too long**: Quick Text has a configurable safety limit per check; check long documents in
  sections or use Document Mode.
- **Export disabled**: accept at least one suggestion and resolve pending items as needed.
- **Guideline rows show manual/unverifiable**: the guideline text was not a supported explicit rule;
  review it manually.

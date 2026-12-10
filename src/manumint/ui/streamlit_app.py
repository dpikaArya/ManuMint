# ruff: noqa: E402
"""Streamlit front end for ManuMint.

Rendering only: every manuscript action goes through ``manumint.ui.service``
and ``manumint.ui.quicktext``. No manuscript text leaves this machine.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

_SRC = Path(__file__).resolve().parents[3] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from manumint.core.models import ReviewDecision  # noqa: E402
from manumint.ui import formatting as fmt  # noqa: E402
from manumint.ui import (
    quicktext,  # noqa: E402
    service,  # noqa: E402
)

SECTIONS = (
    "Home",
    "Quick Text",
    "New Manuscript",
    "Manuscript Editor",
    "Journal Guidelines",
    "Quality Assessment",
    "Intelligence Centre",
    "Reports & History",
)

_CSS = """
<style>
.mm-del { background:#ffd9d9; color:#7a1b1b; text-decoration:line-through;
          padding:0 2px; border-radius:3px; }
.mm-ins { background:#d8f5df; color:#14532d; font-weight:600;
          padding:0 2px; border-radius:3px; }
.mm-panel { border:1px solid #d9dee5; border-radius:8px; padding:0.75rem 0.9rem;
            background:#fbfcfd; color:#1f2933; line-height:1.55; }
.mm-panel h4 { margin:0 0 0.35rem 0; font-size:0.85rem; color:#52606d;
               text-transform:uppercase; letter-spacing:0.04em; }
.mm-badge { display:inline-block; padding:0.1rem 0.5rem; border-radius:999px;
            font-size:0.78rem; font-weight:600; }
.mm-pending { background:#f1f3f5; color:#52606d; }
.mm-accepted { background:#d8f5df; color:#14532d; }
.mm-rejected { background:#ffe3e3; color:#7a1b1b; }
.mm-muted { color:#6b7280; font-size:0.85rem; }
.mm-hero { padding: 0.5rem 0 0.25rem 0; }
.mm-hero h1 { margin-bottom: 0.1rem; font-size: 2.1rem; }
.mm-hero p { color:#52606d; font-size:1.05rem; margin-top:0; }
.mm-card { border:1px solid #d7dde5; border-radius:14px; padding:1.25rem 1.25rem 1rem 1.25rem;
           background: linear-gradient(180deg, #ffffff 0%, #f7fafc 100%);
           min-height: 260px; box-shadow: 0 1px 2px rgba(16,24,40,0.04); }
.mm-card h2 { margin:0.2rem 0 0.25rem 0; font-size:1.5rem; color:#102a43; }
.mm-card .mm-sub { color:#0f766e; font-weight:600; margin-bottom:0.75rem; }
.mm-card .mm-desc { color:#334e68; line-height:1.6; margin-bottom:1rem; min-height:72px; }
.mm-icon { font-size:2rem; line-height:1; }
.mm-pill { display:inline-block; background:#eef6f6; color:#0f766e; border-radius:999px;
           padding:0.15rem 0.6rem; font-size:0.78rem; font-weight:600; margin-bottom:0.5rem; }
</style>
"""
_BADGE = {"pending": "mm-pending", "accepted": "mm-accepted", "rejected": "mm-rejected"}


def main() -> None:
    st.set_page_config(page_title="ManuMint", page_icon=None, layout="wide")
    st.markdown(_CSS, unsafe_allow_html=True)
    _apply_pending_nav()
    _init_state()

    with st.sidebar:
        st.title("ManuMint")
        st.caption("Local scientific writing & language intelligence")
        page = st.radio("Section", SECTIONS, key="nav")
        st.divider()
        st.caption(
            "Manuscripts and pasted text stay on this computer. No cloud or external "
            "AI service is used. Original uploads are never modified."
        )

    _show_flash()
    if page == "Home":
        _home()
    elif page == "Quick Text":
        _quick_text()
    elif page == "New Manuscript":
        _new_manuscript()
    elif page == "Manuscript Editor":
        _editor()
    elif page == "Journal Guidelines":
        _guidelines()
    elif page == "Quality Assessment":
        _quality()
    elif page == "Intelligence Centre":
        _intelligence_centre()
    else:
        _history()

    st.divider()
    st.caption(
        "ManuMint works locally. Reviewable changes, reports, and local history stay on "
        "this computer. Nothing is sent anywhere."
    )


def _init_state() -> None:
    st.session_state.setdefault("bundle", None)
    st.session_state.setdefault("guideline", None)
    st.session_state.setdefault("terms", ())
    st.session_state.setdefault("export_path", None)
    st.session_state.setdefault("last_entry_id", None)
    st.session_state.setdefault("benchmark", None)
    # quick text state
    st.session_state.setdefault("qt_text", "")
    st.session_state.setdefault("qt_result", None)
    st.session_state.setdefault("qt_validation", None)
    st.session_state.setdefault("qt_learning_enabled", True)
    st.session_state.setdefault("qt_mode", quicktext.MODE_PROOFREADING)


def _apply_pending_nav() -> None:
    target = st.session_state.pop("_goto", None)
    if target in SECTIONS:
        st.session_state["nav"] = target


def _goto(page: str) -> None:
    st.session_state["_goto"] = page
    st.rerun()


def _flash(level: str, message: str) -> None:
    st.session_state["_flash"] = (level, message)


def _show_flash() -> None:
    payload = st.session_state.pop("_flash", None)
    if not payload:
        return
    level, message = payload
    if level == "success":
        st.success(message)
    elif level == "error":
        st.error(message)
    else:
        st.info(message)


def _bytes(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def _home() -> None:
    st.markdown(
        """
        <div class="mm-hero">
          <h1>MANUMINT — SCIENTIFIC WRITING &amp; LANGUAGE INTELLIGENCE</h1>
          <p>Choose how you want to work. Both options run locally on this computer
          — no cloud, no external AI.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown(
            """
            <div class="mm-card">
              <div class="mm-icon">✍️</div>
              <span class="mm-pill">Everyday writing assistant</span>
              <h2>QUICK TEXT MODE</h2>
              <div class="mm-sub">Check grammar and improve text instantly.</div>
              <div class="mm-desc">
                Paste any text, sentence, paragraph, abstract or research section directly into
                ManuMint for grammar checking and academic language improvement. Review suggestions,
                accept or reject them, then copy or download the corrected text.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(
            "Open Quick Text Mode",
            key="home_quick_text",
            type="primary",
            use_container_width=True,
        ):
            _goto("Quick Text")
        st.caption("No upload needed. Best for paragraphs, abstracts, and quick checks.")

    with col2:
        st.markdown(
            """
            <div class="mm-card">
              <div class="mm-icon">📄</div>
              <span class="mm-pill">Full manuscript workflow</span>
              <h2>DOCUMENT MODE</h2>
              <div class="mm-sub">Complete scientific manuscript evaluation.</div>
              <div class="mm-desc">
                Upload an entire Word manuscript for comprehensive grammar correction, academic
                polishing, scientific consistency checking and journal compliance evaluation.
                Review every change before exporting a corrected DOCX.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(
            "Open Document Mode",
            key="home_document",
            type="primary",
            use_container_width=True,
        ):
            _goto("New Manuscript")
        st.caption("Upload a .docx. Best for full manuscripts and journal checks.")

    st.divider()
    st.subheader("What ManuMint protects")
    c1, c2, c3 = st.columns(3)
    c1.markdown(
        "**Local & private**\n\nYour text and manuscripts stay on this computer. "
        "No external AI service is called."
    )
    c2.markdown(
        "**Reviewable changes**\n\nEvery suggestion is shown before it is applied. "
        "You accept or reject it."
    )
    c3.markdown(
        "**Scientific safety**\n\nNumbers, units, statistics, citations, and "
        "terminology are preserved during checks."
    )


def _quick_text() -> None:
    st.header("Quick Text Grammar Checker")
    st.write(
        "Paste text below and check it locally. No upload, no cloud, no external AI. "
        "Review every suggestion before copying the corrected text."
    )

    top = st.columns([2, 1, 1])
    with top[0]:
        st.session_state["qt_mode"] = st.radio(
            "Editing mode",
            quicktext.MODE_LABELS,
            horizontal=True,
            key="qt_mode_radio",
            index=quicktext.MODE_LABELS.index(
                st.session_state.get("qt_mode", quicktext.MODE_PROOFREADING)
            ),
        )
    with top[1]:
        st.session_state["qt_learning_enabled"] = st.toggle(
            "Learn from my decisions",
            value=bool(st.session_state.get("qt_learning_enabled", True)),
            key="qt_learning_toggle",
            help=(
                "Stores only suggestion decisions (not full passages) locally to "
                "improve future suggestions."
            ),
        )
    with top[2]:
        if st.session_state.get("qt_learning_enabled", True):
            st.caption("Learning: **enabled** (local only)")
        else:
            st.caption("Learning: **off**")

    st.text_area(
        "Text to check",
        key="qt_text",
        height=280,
        placeholder=(
            "Paste your text here...\n\n"
            "Example: The experiments was conducted in order to analyzes the results. "
            "We observed 25 samples (p < 0.05) at 37 °C."
        ),
    )
    text = st.session_state.get("qt_text", "")
    chars = len(text)
    words = len([w for w in text.split() if w])
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Words", words)
    m2.metric("Characters", chars)
    m3.metric("Mode", st.session_state.get("qt_mode", quicktext.MODE_PROOFREADING))
    m4.metric("Limit", f"{quicktext.MAX_TEXT_CHARS:,}")

    b1, b2, b3, b4 = st.columns(4)
    if b1.button("Check Grammar", type="primary", key="qt_check"):
        try:
            with st.spinner("Checking locally. No text leaves this computer."):
                result = quicktext.analyze_quick_text(
                    text,
                    st.session_state.get("qt_mode", quicktext.MODE_PROOFREADING),
                    root=service.default_root(),
                    guideline=st.session_state.get("guideline"),
                    terms=st.session_state.get("terms", ()),
                    learning_enabled=bool(st.session_state.get("qt_learning_enabled", True)),
                )
            st.session_state["qt_result"] = result
            st.session_state["qt_validation"] = None
            if result.suggestions:
                _flash(
                    "success",
                    f"Found {len(result.suggestions)} suggestion(s). Review them below.",
                )
            else:
                _flash("info", "No grammar issues detected by the current local checks.")
            st.rerun()
        except service.UIServiceError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Could not check the text: {exc}")

    if b2.button("Clear Text", key="qt_clear"):
        st.session_state["qt_text"] = ""
        st.session_state["qt_result"] = None
        st.session_state["qt_validation"] = None
        st.rerun()

    if b3.button("Reset / Start New Text", key="qt_reset_all"):
        st.session_state["qt_text"] = ""
        st.session_state["qt_result"] = None
        st.session_state["qt_validation"] = None
        _flash("info", "Started a new quick text session.")
        st.rerun()

    result: quicktext.QuickTextResult | None = st.session_state.get("qt_result")
    if result is not None:
        if b4.button("Recheck corrected text", key="qt_recheck"):
            try:
                corrected = quicktext.compute_corrected_text(result)
                with st.spinner("Rechecking corrected text locally..."):
                    new_result = quicktext.analyze_quick_text(
                        corrected,
                        result.mode_label,
                        root=service.default_root(),
                        guideline=st.session_state.get("guideline"),
                        terms=st.session_state.get("terms", ()),
                        learning_enabled=result.learning_enabled,
                    )
                st.session_state["qt_result"] = new_result
                st.session_state["qt_text"] = corrected
                st.session_state["qt_validation"] = None
                _flash("info", "Rechecked the corrected text.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not recheck: {exc}")

    if result is None:
        st.info("Paste text and click **Check Grammar** to see suggestions.")
        return

    _quick_text_results(result)


def _quick_text_results(result: quicktext.QuickTextResult) -> None:
    summary = result.summary()
    st.divider()
    st.subheader("Review suggestions")
    cols = st.columns(5)
    cols[0].metric("Detected", summary["total"])
    cols[1].metric("Accepted", summary["accepted"])
    cols[2].metric("Rejected", summary["rejected"])
    cols[3].metric("Pending", summary["pending"])
    cols[4].metric("Learning", "On" if result.learning_enabled else "Off")

    if result.notes:
        for note in result.notes:
            st.caption(f"Note: {note}")

    a1, a2, a3, a4 = st.columns(4)
    if a1.button("Accept all", key="qt_accept_all"):
        st.session_state["qt_result"] = quicktext.accept_all(result)
        st.session_state["qt_validation"] = None
        st.rerun()
    if a2.button("Reject all", key="qt_reject_all"):
        st.session_state["qt_result"] = quicktext.reject_all(result)
        st.session_state["qt_validation"] = None
        st.rerun()
    if a3.button("Reset decisions", key="qt_reset_decisions"):
        st.session_state["qt_result"] = quicktext.reset_all(result)
        st.session_state["qt_validation"] = None
        st.rerun()
    if a4.button(
        "Save decisions to learning",
        key="qt_save_learning",
        disabled=not result.learning_enabled,
    ):
        try:
            count = quicktext.record_feedback_for_result(
                result, root=service.default_root(), source="quick_text"
            )
            _flash("success", f"Saved {count} decision(s) to local learning.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not save learning feedback: {exc}")

    # Original vs corrected
    corrected = quicktext.compute_corrected_text(result)
    left, right = st.columns(2)
    with left:
        st.markdown("**Original text**")
        st.text_area(
            "Original text",
            value=result.original_text,
            height=220,
            key="qt_original_view",
            disabled=True,
            label_visibility="collapsed",
        )
    with right:
        st.markdown("**Corrected text (accepted changes applied)**")
        st.text_area(
            "Corrected text",
            value=corrected,
            height=220,
            key="qt_corrected_view",
            disabled=True,
            label_visibility="collapsed",
        )

    # Suggestions list
    st.markdown("### Individual suggestions")
    if not result.suggestions:
        st.success("No suggestions to review.")
    for sug in result.suggestions:
        with st.container(border=True):
            heading = st.columns([3, 1])
            heading[0].markdown(
                f"**Suggestion {sug.index + 1}** &nbsp;|&nbsp; {sug.category} "
                f"&nbsp;|&nbsp; confidence: {sug.confidence}"
            )
            heading[1].markdown(
                f'<span class="mm-badge {_BADGE[sug.decision]}">'
                f"{fmt.status_badge(sug.decision)}</span>",
                unsafe_allow_html=True,
            )
            st.caption(f"Why: {sug.reason}")
            st.caption(f"Uncertainty: {sug.uncertainty}")
            old_html, new_html = fmt.marked_sides(sug.original, sug.proposed)
            c1, c2 = st.columns(2)
            c1.markdown(
                f'<div class="mm-panel"><h4>Original</h4>{old_html}</div>',
                unsafe_allow_html=True,
            )
            c2.markdown(
                f'<div class="mm-panel"><h4>Proposed</h4>{new_html}</div>',
                unsafe_allow_html=True,
            )
            b = st.columns(3)
            if b[0].button(
                "Accept", key=f"qt_accept_{sug.index}", disabled=sug.decision == "accepted"
            ):
                st.session_state["qt_result"] = quicktext.apply_decision(
                    result, sug.index, "accepted"
                )
                st.session_state["qt_validation"] = None
                st.rerun()
            if b[1].button(
                "Reject", key=f"qt_reject_{sug.index}", disabled=sug.decision == "rejected"
            ):
                st.session_state["qt_result"] = quicktext.apply_decision(
                    result, sug.index, "rejected"
                )
                st.session_state["qt_validation"] = None
                st.rerun()
            if b[2].button(
                "Set pending",
                key=f"qt_pending_{sug.index}",
                disabled=sug.decision == "pending",
            ):
                st.session_state["qt_result"] = quicktext.apply_decision(
                    result, sug.index, "pending"
                )
                st.session_state["qt_validation"] = None
                st.rerun()

    _quick_text_export_and_validate(result, corrected)


def _quick_text_export_and_validate(result: quicktext.QuickTextResult, corrected: str) -> None:
    st.divider()
    st.subheader("Copy, export, and validate")
    st.write(
        "Copy or download the corrected text. Final validation independently rechecks "
        "the corrected text."
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button(
            "Download corrected text (.txt)",
            data=quicktext.export_text_as_txt(corrected),
            file_name="manumint_corrected_text.txt",
            mime="text/plain; charset=utf-8",
            key="qt_dl_txt",
        )
    with c2:
        st.download_button(
            "Download corrected text (.docx)",
            data=quicktext.export_text_as_docx(corrected),
            file_name="manumint_corrected_text.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            key="qt_dl_docx",
        )
    with c3:
        st.text_area(
            "Copy corrected text",
            value=corrected,
            height=120,
            key="qt_copy_box",
            help="Select all and copy (Ctrl+C).",
        )

    if st.button("Run final validation", key="qt_validate", type="primary"):
        # save feedback for decided items when learning enabled
        if result.learning_enabled:
            try:
                quicktext.record_feedback_for_result(
                    result, root=service.default_root(), source="quick_text"
                )
            except Exception:
                pass
        st.session_state["qt_validation"] = quicktext.make_validation_report(result)
        st.rerun()

    validation = st.session_state.get("qt_validation")
    if validation is not None:
        st.markdown("### Final validation")
        m = st.columns(6)
        m[0].metric("Sentences evaluated", validation.total_sentences)
        m[1].metric("Issues detected", validation.grammar_issues_detected)
        m[2].metric("Corrections accepted", validation.corrections_accepted)
        m[3].metric("Remaining unresolved", validation.remaining_unresolved)
        m[4].metric("Structure warnings", validation.sentence_structure_warnings)
        m[5].metric("Status", validation.status)
        if validation.status == "PASS":
            st.success("PASS: no known unresolved grammar errors remain in the corrected text.")
        elif validation.status == "REVIEW REQUIRED":
            st.warning(
                "REVIEW REQUIRED: no known unresolved grammar errors, but there are "
                "warnings or pending items to review."
            )
        else:
            st.error(
                "FAIL: unresolved grammar issues remain. Review the suggestions and "
                "run validation again."
            )
        if validation.unresolved_examples:
            st.caption("Unresolved examples:")
            for ex in validation.unresolved_examples:
                st.write(f"- {ex}")


def _new_manuscript() -> None:
    st.header("New Manuscript")
    st.write(
        "Upload a DOCX manuscript, choose how much language intervention you want, "
        "then review every suggestion before exporting."
    )

    uploaded = st.file_uploader("Choose a .docx manuscript", type=["docx"])
    mode = st.radio(
        "Editing mode",
        service.MODE_LABELS,
        key="mode_new",
        horizontal=True,
        help=(
            "Proofreading fixes grammar and mechanics. Academic polishing also "
            "improves clarity and concision. Journal compliance adds your uploaded "
            "guideline checklist and optional terminology."
        ),
    )

    guideline = st.session_state.get("guideline")
    terms = st.session_state.get("terms", ())
    if guideline is not None:
        st.info(f"Guidelines attached: {guideline.name}")
    else:
        st.caption("No journal guidelines attached. You can add them in Journal Guidelines.")
    if mode == service.MODE_JOURNAL:
        if terms:
            st.caption(f"{len(terms)} journal term(s) will be applied.")
        elif guideline is not None:
            st.caption("No terminology pairs set; the guideline checklist still applies.")
        else:
            st.warning(
                "Journal compliance works best with uploaded guidelines and/or "
                "terminology pairs from the Journal Guidelines section."
            )

    analyze = st.button("Analyze manuscript", type="primary", key="btn_analyze")
    if analyze:
        if uploaded is None:
            st.error("Choose a DOCX manuscript first.")
        else:
            try:
                with st.spinner("Analyzing locally. No manuscript text leaves this computer."):
                    record = service.save_manuscript(uploaded.getvalue(), uploaded.name)
                    bundle = service.analyze(
                        record,
                        mode,
                        guideline=guideline,
                        terms=terms,
                    )
                st.session_state["bundle"] = bundle
                st.session_state["export_path"] = None
                st.session_state["last_entry_id"] = None
                if len(bundle.review):
                    st.success(
                        f"Analysis complete: {len(bundle.review)} suggestion(s). "
                        "Review them in Manuscript Editor."
                    )
                else:
                    st.info(
                        "No changes were proposed. The manuscript is already clean "
                        "for this mode."
                    )
            except service.UIServiceError as exc:
                st.error(str(exc))
            except Exception as exc:  # keep the interface usable on unexpected input
                st.error(f"Could not analyze the manuscript: {exc}")

    bundle = st.session_state.get("bundle")
    if bundle is not None:
        st.divider()
        summary = bundle.summary()
        st.subheader("Current manuscript")
        st.write(f"**{bundle.manuscript.name}**")
        cols = st.columns(4)
        cols[0].metric("Suggestions", summary.total)
        cols[1].metric("Flagged rewrites", summary.flagged)
        cols[2].metric("Mode", bundle.mode_label)
        cols[3].metric("Words", len(bundle.document.text().split()))
        if st.button("Open Manuscript Editor", key="btn_open_editor"):
            _goto("Manuscript Editor")
        st.caption(
            f"Private working copy: {bundle.manuscript.path}. "
            "The file you uploaded is unchanged."
        )


def _editor() -> None:
    st.header("Manuscript Editor")
    bundle = st.session_state.get("bundle")
    if bundle is None:
        st.info("Analyze a manuscript in New Manuscript first.")
        if st.button("Go to New Manuscript", key="btn_editor_new"):
            _goto("New Manuscript")
        return

    summary = bundle.summary()
    left, middle, right = st.columns(3)
    if left.button("Accept all", key="btn_accept_all"):
        st.session_state["bundle"] = service.accept_all(bundle)
        st.session_state["export_path"] = None
        st.rerun()
    if middle.button("Reject all", key="btn_reject_all"):
        st.session_state["bundle"] = service.reject_all(bundle)
        st.session_state["export_path"] = None
        st.rerun()
    if right.button("Reset all decisions", key="btn_reset_all"):
        st.session_state["bundle"] = service.reset_all(bundle)
        st.session_state["export_path"] = None
        st.rerun()

    metrics = st.columns(5)
    metrics[0].metric("Total", summary.total)
    metrics[1].metric("Accepted", summary.accepted)
    metrics[2].metric("Rejected", summary.rejected)
    metrics[3].metric("Pending", summary.pending)
    metrics[4].metric("Flagged", summary.flagged)

    st.caption(
        "Accept or reject each suggestion. Pending suggestions are never applied. "
        "Your original wording is preserved on the left for every change."
    )

    if summary.total == 0:
        st.success("There are no suggestions to review for this manuscript and mode.")

    for index, item in enumerate(bundle.review):
        suggestion = item.suggestion
        decision = item.decision.value
        with st.container(border=True):
            heading = st.columns([3, 1])
            heading[0].markdown(
                f"**Change {index + 1}** &nbsp;|&nbsp; block {suggestion.block_index} "
                f"&nbsp;|&nbsp; {suggestion.kind.value} &nbsp;|&nbsp; "
                f"{suggestion.agent or 'local'}"
            )
            heading[1].markdown(
                f'<span class="mm-badge {_BADGE[decision]}">'
                f"{fmt.status_badge(decision)}</span>",
                unsafe_allow_html=True,
            )
            if suggestion.reason:
                st.caption(f"Why: {suggestion.reason}")
            if item.rewrite.flagged:
                for flag in item.rewrite.flags:
                    st.warning(flag.message)

            old_html, new_html = fmt.marked_sides(suggestion.original, suggestion.proposed)
            columns = st.columns(2)
            columns[0].markdown(
                f'<div class="mm-panel"><h4>Original</h4>{old_html}</div>',
                unsafe_allow_html=True,
            )
            columns[1].markdown(
                f'<div class="mm-panel"><h4>Corrected</h4>{new_html}</div>',
                unsafe_allow_html=True,
            )
            st.caption(
                f"Word change: {round(item.rewrite.change_ratio * 100)}% "
                f"(+{item.rewrite.added_words} / -{item.rewrite.removed_words})"
            )

            buttons = st.columns(3)
            if buttons[0].button(
                "Accept",
                key=f"accept_{index}",
                disabled=item.accepted,
            ):
                st.session_state["bundle"] = service.accept(bundle, index)
                st.session_state["export_path"] = None
                st.rerun()
            if buttons[1].button(
                "Reject",
                key=f"reject_{index}",
                disabled=item.rejected,
            ):
                st.session_state["bundle"] = service.reject(bundle, index)
                st.session_state["export_path"] = None
                st.rerun()
            if buttons[2].button(
                "Set pending",
                key=f"pending_{index}",
                disabled=item.pending,
            ):
                st.session_state["bundle"] = service.decide(
                    bundle, index, ReviewDecision.PENDING
                )
                st.session_state["export_path"] = None
                st.rerun()

    _export_panel(bundle, summary)


def _export_panel(bundle: service.AnalysisBundle, summary) -> None:
    st.divider()
    st.subheader("Complete review and export")
    st.write(
        "Export writes a new DOCX with only the accepted suggestions. "
        "Your uploaded original is left untouched."
    )
    if summary.pending:
        st.warning(
            f"{summary.pending} suggestion(s) are still pending. "
            "Pending suggestions will not be applied."
        )
    confirm = st.checkbox(
        "I have reviewed every suggestion.",
        key="confirm_export",
        disabled=summary.pending == 0,
    )
    ready = summary.accepted > 0 and (summary.pending == 0 or confirm)

    if st.button(
        "Export reviewed DOCX",
        key="btn_export",
        type="primary",
        disabled=not ready,
    ):
        try:
            path = service.export_reviewed(bundle)
            try:
                service.record_document_feedback(bundle)
            except Exception:
                pass
            entry = service.record_pass(bundle, output_path=path)
            st.session_state["export_path"] = str(path)
            st.session_state["last_entry_id"] = entry.entry_id
            _flash("success", f"Reviewed manuscript written to {path.name}.")
            st.rerun()
        except service.UIServiceError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Could not export the manuscript: {exc}")

    export_path = st.session_state.get("export_path")
    if export_path:
        path = Path(export_path)
        data = _bytes(path)
        if data is not None:
            st.success(f"Ready: {path.name}")
            st.download_button(
                "Download reviewed DOCX",
                data=data,
                file_name=path.name,
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "wordprocessingml.document"
                ),
                key="download_docx",
            )
            entry_id = st.session_state.get("last_entry_id")
            if entry_id:
                entry = service.get_history_entry(entry_id)
                report_file = service.report_path(entry)
                report_data = _bytes(report_file)
                if report_data is not None:
                    st.download_button(
                        "Download editing report (JSON)",
                        data=report_data,
                        file_name=report_file.name,
                        mime="application/json",
                        key="download_report_editor",
                    )
            if st.button("Open Reports & History", key="btn_editor_history"):
                _goto("Reports & History")


def _guidelines() -> None:
    st.header("Journal Guidelines")
    st.write(
        "Upload the journal's author guidelines. ManuMint extracts only the rules "
        "written in that file and checks the manuscript against them; it never "
        "invents requirements."
    )

    uploaded = st.file_uploader(
        "Choose a guidelines file (.txt, .md, or .docx)",
        type=["txt", "md", "docx"],
        key="guideline_upload",
    )
    if st.button("Save and parse guidelines", key="btn_save_guideline"):
        if uploaded is None:
            st.error("Choose a guideline file first.")
        else:
            try:
                record = service.save_guidelines(uploaded.getvalue(), uploaded.name)
                st.session_state["guideline"] = record
                rows = service.guideline_rows(record)
                _flash("success", f"Guidelines saved locally: {len(rows)} requirement(s).")
                st.rerun()
            except service.UIServiceError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Could not read the guidelines: {exc}")

    guideline = st.session_state.get("guideline")
    if guideline is not None:
        st.info(f"Attached: {guideline.name}")
        try:
            rows = service.guideline_rows(guideline)
        except service.UIServiceError as exc:
            st.error(str(exc))
            rows = ()
        if rows:
            st.dataframe(
                [
                    {
                        "Category": row.category,
                        "Requirement": row.text,
                        "Recognized": "yes" if row.recognized else "manual",
                    }
                    for row in rows
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.warning("No requirements were extracted from this file.")
        if st.button("Remove attached guidelines", key="btn_clear_guideline"):
            st.session_state["guideline"] = None
            st.session_state["terms"] = ()
            _flash("info", "Guidelines removed from this session.")
            st.rerun()

    st.divider()
    st.subheader("Journal terminology")
    st.write(
        "Optional. Add one replacement per line as `SOURCE=TARGET` for "
        "journal-specific language. This is applied only in Journal compliance mode."
    )
    st.text_area(
        "Terminology pairs",
        key="terms_text",
        height=140,
        placeholder="color=colour\nanalyze=analyse",
    )
    if st.button("Save terminology", key="btn_save_terms"):
        try:
            terms = service.parse_terms(st.session_state.get("terms_text", ""))
            st.session_state["terms"] = terms
            _flash("success", f"Saved {len(terms)} terminology pair(s).")
            st.rerun()
        except service.UIServiceError as exc:
            st.error(str(exc))
    terms = st.session_state.get("terms", ())
    if terms:
        st.caption(f"{len(terms)} terminology pair(s) active.")

    bundle = st.session_state.get("bundle")
    if guideline is not None and bundle is not None:
        st.divider()
        st.subheader("Checklist preview")
        st.caption(f"Against the current manuscript: {bundle.manuscript.name}")
        try:
            rows = service.compliance_rows(guideline, bundle.document)
        except service.UIServiceError as exc:
            st.error(str(exc))
            rows = ()
        if rows:
            st.dataframe(
                [
                    {
                        "Status": row.status,
                        "Category": row.category,
                        "Requirement": row.requirement,
                        "Detail": row.detail,
                    }
                    for row in rows
                ],
                use_container_width=True,
                hide_index=True,
            )
        if st.button("Re-run analysis with these guidelines", key="btn_reanalyze"):
            try:
                st.session_state["bundle"] = service.reanalyze(bundle)
                st.session_state["export_path"] = None
                _flash("success", "Re-ran analysis with the attached guidelines.")
                st.rerun()
            except service.UIServiceError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Could not re-run analysis: {exc}")


def _quality() -> None:
    st.header("Quality Assessment")
    st.write(
        "Inspect the current review's integrity results, change metrics, and the "
        "deterministic local benchmark. All checks run on this computer."
    )

    bundle = st.session_state.get("bundle")
    if bundle is not None:
        report = service.build_report(bundle)
        counts = report.counts
        st.subheader(f"Current manuscript: {bundle.manuscript.name}")
        metrics = st.columns(4)
        metrics[0].metric("Accepted", counts.accepted)
        metrics[1].metric("Pending", counts.pending)
        metrics[2].metric("Integrity errors", report.integrity.errors)
        metrics[3].metric("Warnings", report.integrity.warnings)
        words = st.columns(3)
        words[0].metric("Words before", report.words.before)
        words[1].metric("Words after", report.words.after)
        words[2].metric("Mean word change", f"{round(report.words.mean_change_ratio * 100)}%")

        if report.compliance is not None:
            compliance = st.columns(3)
            compliance[0].metric("Guideline pass", report.compliance.passed)
            compliance[1].metric("Guideline fail", report.compliance.failed)
            compliance[2].metric("Unverifiable", report.compliance.unverifiable)

        reasons = service.reason_counts(report)
        if reasons:
            st.subheader("Suggestion reasons")
            st.dataframe(
                [{"Reason": key, "Suggestions": value} for key, value in reasons.items()],
                use_container_width=True,
                hide_index=True,
            )

        issues = bundle.result.integrity.issues
        if issues:
            st.subheader("Integrity findings")
            st.dataframe(
                [
                    {
                        "Severity": issue.severity.value,
                        "Code": issue.code.value,
                        "Block": "" if issue.block_index is None else issue.block_index,
                        "Message": issue.message,
                    }
                    for issue in issues
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("No integrity findings: numbers, units, statistics, and citations held.")

        if bundle.result.rejected:
            st.subheader("Blocked suggestions")
            st.caption(
                "These changes were withheld because they would alter protected content."
            )
            st.dataframe(
                [
                    {
                        "Code": issue.code.value,
                        "Block": "" if issue.block_index is None else issue.block_index,
                        "Message": issue.message,
                    }
                    for issue in bundle.result.rejected
                ],
                use_container_width=True,
                hide_index=True,
            )

        st.divider()
        st.subheader("Final quality gate (independent validation)")
        st.write(
            "Rechecks the full corrected manuscript independently. Known unresolved grammar "
            "errors prevent PASS."
        )
        if st.button("Run final quality validation", key="btn_final_quality"):
            try:
                with st.spinner("Running independent validation locally..."):
                    st.session_state["quality_gate"] = service.validate_bundle(bundle)
            except Exception as exc:
                st.error(f"Could not run validation: {exc}")
        gate = st.session_state.get("quality_gate")
        if gate is not None:
            m = st.columns(6)
            m[0].metric("Sentences evaluated", gate.total_sentences_evaluated)
            m[1].metric("Issues detected", gate.total_language_issues_detected)
            m[2].metric("Corrections accepted", gate.total_corrections_accepted_by_user)
            m[3].metric("Rejected", gate.total_suggestions_rejected)
            m[4].metric("Unresolved", gate.remaining_unresolved_issues)
            m[5].metric("Status", gate.status)
            g = st.columns(5)
            g[0].metric("Grammar", gate.grammar_validation)
            g[1].metric("Structure", gate.sentence_structure_validation)
            g[2].metric("Integrity", gate.scientific_integrity_validation)
            g[3].metric("Formatting", gate.document_formatting_validation.split(" - ")[0])
            g[4].metric("Voice", "Review")
            st.caption(gate.author_voice_preservation)
            st.caption(gate.document_formatting_validation)
            if gate.status == "PASS":
                st.success(
                    "PASS: no known unresolved language errors detected by configured checks."
                )
            elif gate.status == "REVIEW REQUIRED":
                st.warning(
                    "REVIEW REQUIRED: ambiguous/warning issues need human review."
                )
            else:
                st.error("FAIL: known unresolved language or integrity errors remain.")
            if gate.issues:
                st.dataframe(
                    [
                        {
                            "Severity": i.severity,
                            "Category": i.category,
                            "Location": i.location,
                            "Message": i.message,
                        }
                        for i in gate.issues[:100]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
    else:
        st.info("Analyze a manuscript to see its quality report.")

    st.divider()
    st.subheader("Local evaluation benchmark")
    st.write(
        "Runs twelve synthetic cases through the local pipeline and checks accuracy, "
        "false positives/negatives, and preservation of numbers, units, statistics, "
        "and citations."
    )
    if st.button("Run local benchmark", key="btn_benchmark"):
        try:
            with st.spinner("Running local benchmark..."):
                st.session_state["benchmark"] = service.run_local_benchmark()
        except Exception as exc:
            st.error(f"Could not run the benchmark: {exc}")

    benchmark = st.session_state.get("benchmark")
    if benchmark is not None:
        metrics = st.columns(4)
        metrics[0].metric("Accuracy", f"{round(benchmark.accuracy * 100)}%")
        metrics[1].metric("False positives", benchmark.false_positives)
        metrics[2].metric("False negatives", benchmark.false_negatives)
        metrics[3].metric("Integrity preserved", f"{benchmark.preserved}/{benchmark.total}")
        st.dataframe(
            [
                {
                    "Case": result.case_id,
                    "Mode": result.mode,
                    "Category": result.category,
                    "Passed": "yes" if result.passed else "no",
                    "Changed": "yes" if result.changed else "no",
                    "Preserved": "yes" if result.integrity_preserved else "no",
                    "Change": f"{round(result.change_ratio * 100)}%",
                }
                for result in benchmark.results
            ],
            use_container_width=True,
            hide_index=True,
        )


def _intelligence_centre() -> None:
    st.header("ManuMint Intelligence Centre")
    st.write(
        "Local learning, author preferences, and quality benchmarks. Learning records stay on "
        "this computer. Manuscript content is not sent anywhere."
    )
    store = service.learning_store()
    stats = store.stats()
    c = st.columns(5)
    c[0].metric("Feedback records", stats.get("total", 0))
    c[1].metric("Accepted", stats.get("accepted", 0))
    c[2].metric("Rejected", stats.get("rejected", 0))
    c[3].metric("Modified", stats.get("modified", 0))
    c[4].metric("Active config", store.active_config_version())

    tabs = st.tabs([
        "Author Profile",
        "Grammar Patterns",
        "Corrections",
        "Learning History",
        "Benchmarks",
        "Controls",
    ])

    with tabs[0]:
        st.subheader("Author writing profile")
        prefs = store.list_author_preferences(limit=200)
        if prefs:
            st.dataframe(prefs, use_container_width=True, hide_index=True)
        else:
            st.info(
                "No learned preferences yet. Accept or reject suggestions in Quick Text "
                "or Document Mode."
            )
        terms = store.list_terminology_preferences(limit=200)
        st.markdown("**Terminology preferences**")
        if terms:
            st.dataframe(terms, use_container_width=True, hide_index=True)
        else:
            st.caption("No terminology preferences learned yet.")

    with tabs[1]:
        st.subheader("Learned grammar/error patterns")
        patterns = store.list_recurring_patterns(limit=200)
        if patterns:
            st.dataframe(patterns, use_container_width=True, hide_index=True)
            st.caption(
                "Patterns become 'candidate' only after enough evidence; they are not "
                "auto-promoted into code rules."
            )
        else:
            st.info("No recurring patterns recorded yet.")

    with tabs[2]:
        st.subheader("Accepted / rejected / modified corrections")
        rows = store.list_recent_feedback(limit=200)
        if rows:
            st.dataframe(rows, use_container_width=True, hide_index=True)
            del_id = st.number_input(
                "Delete feedback record ID", min_value=0, value=0, step=1
            )
            if (
                st.button("Delete selected feedback record", key="ic_delete_feedback")
                and del_id > 0
            ):
                ok = store.delete_feedback(int(del_id))
                st.success("Deleted." if ok else "Record not found.")
                st.rerun()
        else:
            st.info("No feedback recorded yet.")

    with tabs[3]:
        st.subheader("Learning history")
        hist = store.list_learning_history(limit=200)
        if hist:
            st.dataframe(hist, use_container_width=True, hide_index=True)
        else:
            st.info("No learning history yet.")

    with tabs[4]:
        st.subheader("Benchmark performance")
        st.write("Runs the local deterministic benchmark and records the result.")
        if st.button("Run and record benchmark", key="ic_run_benchmark"):
            with st.spinner("Running benchmark locally..."):
                report = service.run_local_benchmark()
            st.success(
                f"Benchmark: {report.passed}/{report.total} passed, "
                f"accuracy {round(report.accuracy * 100)}%."
            )
        results = store.list_benchmark_results(limit=50)
        if results:
            st.dataframe(results, use_container_width=True, hide_index=True)
        else:
            st.caption("No benchmark results recorded in learning DB yet.")

    with tabs[5]:
        st.subheader("Reset and backup controls")
        st.warning(
            "Reset removes local learned preferences/history. "
            "This does not modify source code."
        )
        confirm = st.checkbox(
            "I understand this will delete learned records.", key="ic_confirm_reset"
        )
        if st.button("Reset learning profile", key="ic_reset", disabled=not confirm):
            store.reset_learning()
            st.success("Learning profile reset.")
            st.rerun()
        if st.button("Backup learning database", key="ic_backup"):
            from datetime import UTC, datetime

            target = service.default_root() / "backups" / (
                f"learning_backup_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.db"
            )
            store.backup_to(target)
            st.success(f"Backup created: {target}")
        export = store.export_profile()
        st.download_button(
            "Export learning profile (JSON)",
            data=json.dumps(export, ensure_ascii=False, indent=2),
            file_name="manumint_learning_profile.json",
            mime="application/json",
            key="ic_export_json",
        )


def _history() -> None:
    st.header("Reports & History")
    st.write(
        "Every export or saved report is written under the local workspace. "
        "Nothing is uploaded, and you can delete individual entries or all local data."
    )

    summary = service.storage_summary()
    st.subheader("Local storage")
    st.caption(f"Workspace: {summary['root']}")
    folders = summary["folders"]
    st.dataframe(
        [
            {
                "Folder": name,
                "Files": details["files"],
                "Size": fmt.human_bytes(details["bytes"]),
            }
            for name, details in folders.items()
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        f"Total app-managed storage: {fmt.human_bytes(int(summary['total_bytes']))}"
    )

    try:
        entries = service.list_history()
    except service.UIServiceError as exc:
        st.error(str(exc))
        entries = ()

    st.divider()
    st.subheader("Editing history")
    if not entries:
        st.info("No entries yet. Export a reviewed manuscript to create history.")
    else:
        st.dataframe(
            [
                {
                    "Created (UTC)": entry.created_at,
                    "Document": entry.document_name,
                    "Mode": entry.mode_label,
                    "Accepted": entry.accepted,
                    "Pending": entry.pending,
                    "Flagged": entry.flagged,
                    "Output": entry.output_name or "",
                }
                for entry in entries
            ],
            use_container_width=True,
            hide_index=True,
        )
        by_id = {entry.entry_id: entry for entry in entries}
        selected_id = st.selectbox(
            "Select an entry",
            options=list(by_id),
            format_func=lambda value: (
                f"{by_id[value].created_at} | {by_id[value].document_name}"
            ),
            key="history_select",
        )
        entry = by_id[selected_id]
        try:
            report = service.read_report(entry)
            report_text = service.format_report_text(report)
        except service.UIServiceError as exc:
            st.error(str(exc))
        else:
            with st.expander("Editing report", expanded=False):
                st.code(report_text, language="text")

        report_file = service.report_path(entry)
        report_data = _bytes(report_file)
        if report_data is not None:
            st.download_button(
                "Download report (JSON)",
                data=report_data,
                file_name=report_file.name,
                mime="application/json",
                key="download_report_history",
            )
        docx_path = service.output_path(entry)
        if docx_path is not None:
            docx_data = _bytes(docx_path)
            if docx_data is not None:
                st.download_button(
                    "Download reviewed DOCX",
                    data=docx_data,
                    file_name=docx_path.name,
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "wordprocessingml.document"
                    ),
                    key="download_docx_history",
                )

        confirm_delete = st.checkbox(
            "Delete this entry and its report from this computer.",
            key="confirm_delete",
        )
        if st.button(
            "Delete selected entry",
            key="btn_delete_entry",
            disabled=not confirm_delete,
        ):
            try:
                deleted = service.delete_history_entry(entry.entry_id)
                if st.session_state.get("last_entry_id") == entry.entry_id:
                    st.session_state["last_entry_id"] = None
                    st.session_state["export_path"] = None
                _flash(
                    "success" if deleted else "info",
                    "History entry deleted." if deleted else "Entry was already gone.",
                )
                st.rerun()
            except service.UIServiceError as exc:
                st.error(str(exc))

    st.divider()
    st.subheader("Delete local data")
    st.caption(
        "This removes the app-managed uploads, guideline copies, exports, reports, "
        "and history under the workspace above. It does not touch files you uploaded "
        "from elsewhere."
    )
    confirm_clear = st.checkbox(
        "I understand this deletes all ManuMint local UI data.",
        key="confirm_clear",
    )
    if st.button(
        "Delete all local UI data",
        key="btn_clear_data",
        disabled=not confirm_clear,
    ):
        try:
            removed = service.clear_local_data()
            for key in (
                "bundle",
                "guideline",
                "terms",
                "export_path",
                "last_entry_id",
                "benchmark",
            ):
                st.session_state[key] = None if key not in {"terms"} else ()
            _flash("success", f"Deleted {removed} local file(s).")
            st.rerun()
        except service.UIServiceError as exc:
            st.error(str(exc))


if __name__ == "__main__":
    main()

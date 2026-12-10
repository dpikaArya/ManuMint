"""Streamlit front end for ManuMint.

Rendering only: every manuscript action goes through ``manumint.ui.service``.
No manuscript text leaves this machine; the app makes no network calls.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

_SRC = Path(__file__).resolve().parents[3] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from manumint.core.models import ReviewDecision  # noqa: E402
from manumint.ui import formatting as fmt  # noqa: E402
from manumint.ui import service  # noqa: E402

SECTIONS = (
    "New Manuscript",
    "Manuscript Editor",
    "Journal Guidelines",
    "Quality Assessment",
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
</style>
"""

_BADGE = {
    "pending": "mm-pending",
    "accepted": "mm-accepted",
    "rejected": "mm-rejected",
}


def main() -> None:
    st.set_page_config(page_title="ManuMint", page_icon=None, layout="wide")
    st.markdown(_CSS, unsafe_allow_html=True)
    _apply_pending_nav()
    _init_state()

    with st.sidebar:
        st.title("ManuMint")
        st.caption("Local manuscript language improvement")
        page = st.radio("Section", SECTIONS, key="nav")
        st.divider()
        st.caption(
            "Manuscripts stay on this computer. No cloud or external API is used. "
            "Original uploads are never modified."
        )

    _show_flash()
    if page == "New Manuscript":
        _new_manuscript()
    elif page == "Manuscript Editor":
        _editor()
    elif page == "Journal Guidelines":
        _guidelines()
    elif page == "Quality Assessment":
        _quality()
    else:
        _history()

    st.divider()
    st.caption(
        "ManuMint keeps reviewable changes, reports, and local history only. "
        "Nothing is sent anywhere."
    )


def _init_state() -> None:
    st.session_state.setdefault("bundle", None)
    st.session_state.setdefault("guideline", None)
    st.session_state.setdefault("terms", ())
    st.session_state.setdefault("export_path", None)
    st.session_state.setdefault("last_entry_id", None)
    st.session_state.setdefault("benchmark", None)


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
    st.caption(f"Total app-managed storage: {fmt.human_bytes(int(summary['total_bytes']))}")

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

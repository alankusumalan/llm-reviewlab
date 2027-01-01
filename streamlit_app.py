"""LLM ReviewLab: evidence-led, human-authored AI response evaluation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from reviewlab.core import (
    CATEGORIES,
    CRITERIA,
    ERROR_TYPES,
    PREFERENCES,
    SEVERITIES,
    ISSUE_TARGETS,
    ReviewValidationError,
    load_builtin_cases,
    load_practice_key,
    make_review,
    parse_uploaded_cases,
    records_to_csv,
    records_to_jsonl,
    score_totals,
    summarize,
)

ROOT = Path(__file__).resolve().parent

st.set_page_config(page_title="LLM ReviewLab | AI Response Evaluation", page_icon="🔍", layout="wide")
st.markdown(
    """
    <style>
      .block-container {max-width: 1260px; padding-top: 2rem;}
      h1, h2, h3 {letter-spacing: -0.025em;}
      div[data-testid="stMetric"] {border: 1px solid #DDE8E2; border-radius: 12px; padding: 12px 16px;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def get_practice_data():
    cases = load_builtin_cases(ROOT)
    return cases, load_practice_key(ROOT, cases)


builtin_cases, practice_key = get_practice_data()

if "reviews" not in st.session_state:
    st.session_state.reviews = {}
if "custom_cases" not in st.session_state:
    st.session_state.custom_cases = []
if "last_saved" not in st.session_state:
    st.session_state.last_saved = ""

all_cases = builtin_cases + st.session_state.custom_cases
case_ids = [item["case_id"] for item in all_cases]
case_lookup = {item["case_id"]: item for item in all_cases}

st.title("LLM ReviewLab")
st.caption("Human-in-the-Loop AI Response Evaluation · Evidence-Based Preference Ranking · v0.1")
st.write(
    "Review two AI responses against a provided source, score each response, explain errors, "
    "and write a corrected answer. Your annotations remain under human control."
)

with st.sidebar:
    st.subheader("Reviewer setup")
    reviewer_id = st.text_input(
        "Reviewer label",
        value="portfolio_reviewer",
        max_chars=60,
        help="Use an alias, not your real name or personal information in public demos.",
    )
    st.caption("No Groq key or external AI service required.")
    st.divider()
    st.subheader("Case filters")
    selected_category = st.selectbox("Category", ["All categories", *CATEGORIES])
    selected_status = st.selectbox("Status", ["All cases", "Not reviewed", "Reviewed"])
    st.divider()
    st.subheader("Import your own cases")
    st.caption("Upload UTF-8 JSON or JSONL, max 1 MB and 200 cases per file. Inputs are displayed, not executed.")
    uploaded = st.file_uploader("Custom case dataset", type=["json", "jsonl"])
    if st.button("Import custom cases", disabled=uploaded is None):
        try:
            imported = parse_uploaded_cases(uploaded.getvalue(), uploaded.name)
            existing = {case["case_id"] for case in all_cases}
            duplicates = sorted(case["case_id"] for case in imported if case["case_id"] in existing)
            if duplicates:
                raise ReviewValidationError("Case IDs already exist: " + ", ".join(duplicates[:8]))
            if len(all_cases) + len(imported) > 400:
                raise ReviewValidationError("The combined session limit is 400 cases.")
            st.session_state.custom_cases += imported
            st.success(f"Imported {len(imported)} additional cases.")
            st.rerun()
        except ReviewValidationError as exc:
            st.error(str(exc))
    st.divider()
    st.caption("Reviews are stored only in this browser session. Download your annotations before closing the tab.")
    confirm_reset = st.checkbox("I understand that clearing loses unsaved reviews")
    if st.button("Clear reviews and custom cases", disabled=not confirm_reset):
        st.session_state.reviews = {}
        st.session_state.custom_cases = []
        st.session_state.last_saved = ""
        st.rerun()

# Newly imported cases are included after the rerun.
all_cases = builtin_cases + st.session_state.custom_cases
case_ids = [item["case_id"] for item in all_cases]
case_lookup = {item["case_id"]: item for item in all_cases}
reviews = st.session_state.reviews
stats = summarize(reviews, case_ids, practice_key)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Review cases", stats["total_cases"])
m2.metric("Completed reviews", stats["reviewed"])
m3.metric("Remaining", stats["remaining"])
percent = stats["practice_key_agreement_percent"]
m4.metric("Practice-key agreement", "—" if percent is None else f"{percent:.1f}%")
st.caption("Practice-key agreement compares your choices to an illustrative author-created answer key. It is not model accuracy or inter-rater reliability.")
st.progress(stats["reviewed"] / max(1, stats["total_cases"]))

if st.session_state.last_saved:
    st.success(f"Review for {st.session_state.last_saved} saved in this session. Export to keep a copy.")
    st.session_state.last_saved = ""

review_tab, results_tab, guide_tab = st.tabs(["Review workspace", "Results & exports", "Scoring guide"])

with review_tab:
    filtered = [
        case for case in all_cases
        if (selected_category == "All categories" or case["category"] == selected_category)
        and (selected_status == "All cases"
             or (selected_status == "Reviewed" and case["case_id"] in reviews)
             or (selected_status == "Not reviewed" and case["case_id"] not in reviews))
    ]
    if not filtered:
        st.info("No cases match your filters. Change the category or review status in the sidebar.")
    else:
        case = st.selectbox(
            "Choose a case",
            filtered,
            format_func=lambda obj: f'{obj["case_id"]} · {obj["category"]} · {"Reviewed" if obj["case_id"] in reviews else "New"}',
            key="selected_case",
        )
        current = reviews.get(case["case_id"])
        st.subheader(f'Case {case["case_id"]}')
        st.caption(f'{case["category"]} · {case["difficulty"]} · {"Reviewed" if current else "Awaiting review"}')
        st.markdown("**User question / instruction**")
        st.write(case["prompt"])
        st.markdown("**Reference source**")
        st.caption(case["source_title"])
        st.info(case["source_text"])

        left, right = st.columns(2, gap="large")
        with left:
            st.markdown("### Response A")
            st.container(border=True).write(case["answer_a"])
        with right:
            st.markdown("### Response B")
            st.container(border=True).write(case["answer_b"])

        st.divider()
        st.subheader("Human assessment")
        st.caption("Score each response independently (1 = poor, 5 = excellent). Your overall preference remains a separate human decision.")
        previous = current or {}
        scores_default = previous.get("scores", {"A": {c: 3 for c in CRITERIA}, "B": {c: 3 for c in CRITERIA}})
        with st.form(f'review_form_{case["case_id"]}'):
            a_col, b_col = st.columns(2, gap="large")
            rubric: dict[str, dict[str, int]] = {"A": {}, "B": {}}
            for answer, col in (("A", a_col), ("B", b_col)):
                with col:
                    st.markdown(f"**Rubric: Response {answer}**")
                    for criterion in CRITERIA:
                        rubric[answer][criterion] = st.slider(
                            criterion.replace("_", " ").title(),
                            min_value=1,
                            max_value=5,
                            value=scores_default[answer][criterion],
                            key=f'{case["case_id"]}_{answer}_{criterion}',
                        )

            st.markdown("**Preference and error classification**")
            p_col, t_col, e_col, s_col = st.columns(4)
            with p_col:
                pref = st.selectbox(
                    "Preferred answer", PREFERENCES,
                    index=PREFERENCES.index(previous.get("preference", "A")),
                    key=f'{case["case_id"]}_preference',
                    help="Tie = equally suitable; Neither = both inadequate.",
                )
            with t_col:
                issue_target = st.selectbox(
                    "Issue affects", ISSUE_TARGETS,
                    index=ISSUE_TARGETS.index(previous.get("issue_target", "Neither")),
                    key=f'{case["case_id"]}_target',
                )
            with e_col:
                error = st.selectbox(
                    "Primary issue", ERROR_TYPES,
                    index=ERROR_TYPES.index(previous.get("error_type", "none")),
                    key=f'{case["case_id"]}_error',
                )
            with s_col:
                severity = st.selectbox(
                    "Severity", SEVERITIES,
                    index=SEVERITIES.index(previous.get("severity", "none")),
                    key=f'{case["case_id"]}_severity',
                )

            evidence_note = st.text_area(
                "Evidence note (required for major / critical issues)",
                value=previous.get("evidence_note", ""),
                placeholder="Quote or describe the exact source sentence or executable test result that supports your decision.",
                max_chars=20_000,
                key=f'{case["case_id"]}_evidence',
            )
            rationale = st.text_area(
                "Reviewer rationale (at least 20 characters)",
                value=previous.get("rationale", ""),
                placeholder="Explain why one response is preferred, tied, or why both fail. Refer to evidence and the user's instructions.",
                max_chars=20_000,
                key=f'{case["case_id"]}_rationale',
            )
            correction = st.text_area(
                "Corrected answer (required when an issue is marked)",
                value=previous.get("corrected_answer", ""),
                placeholder="Write your accurate, evidence-supported revised response in English.",
                max_chars=20_000,
                key=f'{case["case_id"]}_correction',
            )
            submitted = st.form_submit_button("Save human review", type="primary")

        if submitted:
            try:
                record = make_review(
                    case=case,
                    reviewer_id=reviewer_id,
                    preference=pref,
                    issue_target=issue_target,
                    scores=rubric,
                    error_type=error,
                    severity=severity,
                    rationale=rationale,
                    evidence_note=evidence_note,
                    corrected_answer=correction,
                )
                st.session_state.reviews[case["case_id"]] = record
                st.session_state.last_saved = case["case_id"]
                st.rerun()
            except ReviewValidationError as exc:
                st.error(str(exc))

        if current:
            totals = score_totals(current)
            st.caption(f'Score totals (descriptive only): A {totals["A"]}/25 · B {totals["B"]}/25. Do not replace human preference with a simple sum.')
            if case["case_id"] in practice_key:
                reference = practice_key[case["case_id"]]
                with st.expander("Reveal illustrative practice-key feedback", expanded=False):
                    match = current["preference"] == reference["preference"]
                    st.write("**Practice-key preference:**", reference["preference"])
                    st.write("**Agreement:**", "Matches the example key" if match else "Differs from the example key")
                    st.write(reference["explanation"])
                    st.caption("This key was authored for practice. It is not an independently validated human benchmark.")
            else:
                st.caption("Custom cases have no built-in answer key. Review quality depends on your cited evidence.")

with results_tab:
    st.subheader("Human evaluation results")
    if not reviews:
        st.info("No saved reviews yet. Complete a case in the Review workspace to see the dashboard and exports.")
    else:
        visible = [reviews[cid] for cid in case_ids if cid in reviews]
        rows = []
        for record in visible:
            totals = score_totals(record)
            rows.append({
                "Case": record["case_id"], "Category": record["category"],
                "Preference": record["preference"], "Issue affects": record["issue_target"], "Primary issue": record["error_type"],
                "Severity": record["severity"], "A total": totals["A"], "B total": totals["B"],
                "Reviewer": record["reviewer_id"],
            })
        df = pd.DataFrame(rows)
        st.dataframe(df, hide_index=True)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Reviewed cases by category**")
            st.bar_chart(df["Category"].value_counts())
        with c2:
            st.markdown("**Primary error types**")
            st.bar_chart(df["Primary issue"].value_counts())
        st.markdown("### Export the human annotations")
        st.caption("Use JSONL for ML evaluation workflows and CSV for spreadsheet-based quality review. Exports contain your rationale and corrections; do not include private client data in public repos.")
        d1, d2 = st.columns(2)
        with d1:
            st.download_button(
                "Download reviews (JSONL)",
                records_to_jsonl(reviews, case_ids),
                file_name="llm_reviewlab_human_reviews.jsonl",
                mime="application/x-ndjson",
            )
        with d2:
            st.download_button(
                "Download reviews (CSV)",
                records_to_csv(reviews, case_ids),
                file_name="llm_reviewlab_human_reviews.csv",
                mime="text/csv",
            )
        with st.expander("Review session summary (JSON)"):
            st.json(stats)
        st.warning("This is a single-reviewer practice dashboard. Do not claim these scores are production model accuracy or inter-rater agreement.")

with guide_tab:
    st.subheader("How to review responses consistently")
    st.markdown(
        """
        1. **Read the user's actual instruction** before seeing which response seems more fluent.
        2. **Inspect the supplied reference.** Do not invent additional facts or claim a citation you cannot check.
        3. **Score A and B independently** across the five rubric criteria.
        4. **Choose a preference:** A, B, Tie, or Neither. Choose *Neither* when both have material errors; choose *Tie* when both meet the user request comparably.
        5. **Classify the principal issue**, write evidence, then produce a corrected response if an issue exists.
        6. **Save your human review**, reveal the *illustrative* practice key, and export your annotations.
        """
    )
    st.markdown("**Rubric definitions (1–5)**")
    st.table(pd.DataFrame([
        {"Criterion": "Accuracy", "Question": "Are claims correct and supported by the supplied source?"},
        {"Criterion": "Instruction following", "Question": "Does the response obey all explicit constraints?"},
        {"Criterion": "Relevance", "Question": "Does the answer address the actual question?"},
        {"Criterion": "Clarity", "Question": "Is it easy to read without misleading omissions?"},
        {"Criterion": "Calibration", "Question": "Is uncertainty represented appropriately?"},
    ]))
    st.markdown("**Suggested scoring anchors**: 1 = severe failure; 2 = major issues; 3 = mixed/partial; 4 = good with minor issues; 5 = well supported and complete.")
    st.markdown("**Severity**: none = no meaningful issue; minor = cosmetic/limited; major = material factual or instruction failure; critical = consequential and serious error within the scenario.")
    st.info("The included cases and reference texts are authored synthetic exercises. This platform does not verify external truth or execute Python snippets. Candidate code is displayed only, never run.")
    st.markdown("For methodology, data-import schema, and reporting limitations, read `ANNOTATION_GUIDE.md` and `README.md` in the repository.")

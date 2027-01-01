# Architecture — LLM ReviewLab 0.1

```mermaid
flowchart LR
  A[15 synthetic practice cases] --> C[validate_cases]
  B[Optional custom JSON or JSONL] --> C
  C --> D[Streamlit user interface]
  D --> E[make_review: human scores, preference, evidence, correction]
  E --> F[Streamlit session_state]
  F --> G[Summaries and practice-key agreement]
  F --> H[Human review JSONL or CSV export]
  K[Illustrative practice key] --> G
```

## Module boundaries

- `streamlit_app.py`: presentation, navigation, forms, imported files, in-session data, and downloads. No answer generation is performed.
- `reviewlab/core.py`: pure functions for case parsing, schema constraints, review validation, summary, and exports. This module has no Streamlit dependency.
- `sample_data/cases.json`: 15 fabricated practice situations with supplied local references.
- `sample_data/practice_key.json`: 15 **author-created preference examples** (shown after each completed review). These are not independently validated benchmarks.
- `tests/test_core.py`: validation, summary, and export regression checks.
- `.github/workflows/ci.yml`: installs dependencies, runs Python unit tests, compile check, and validates example data.

## Security and privacy boundaries

- Import only UTF-8 JSON/JSONL, maximum 1 MB, 200 cases per file, 400 combined cases per session.
- Untrusted question, source, and candidate answer strings are **displayed as text** and are never executed as code or interpreted as tool instructions.
- Exports protect CSV formulas by prefixing spreadsheet control characters with an apostrophe.
- The app stores reviews only in Streamlit `session_state`. In this demo there is **no shared database**, background job, login, or external LLM request. Refresh/timeout may lose progress.
- This is **not** a secure storage tool for confidential client records and should not be promoted as such.

## What the dashboard measures

The *practice-key agreement* is the number of saved user preferences matching the bundled synthetic author preference, divided by the number of reviewed built-in keyed cases. It measures alignment with **illustrative exercise keys only**. It does not measure LLM accuracy, evaluator quality on real tasks, or human inter-rater consistency.

No accuracy percentages are claimed until a separate independent evaluation dataset and review methodology exist.

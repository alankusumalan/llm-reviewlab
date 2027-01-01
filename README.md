# LLM ReviewLab 0.1

**Evidence-led Human Evaluation, Preference Ranking & AI Response Correction**

> **Portfolio and practice project.** All bundled scenarios and reference documents are **synthetic examples authored for this project**, not verified model benchmark results or real client data. The application does **not** run LLMs or execute untrusted code. Reviews are written and approved by the human user.

## Problem

Fluent language-model responses can be factually wrong, violate formatting instructions, invent product specifications, or misrepresent uncertainty. An evaluator needs a reproducible process to compare responses, cite evidence, explain errors, and write better answers.

## Solution

LLM ReviewLab is an English-language Streamlit app with a reusable, tested Python annotation engine. A reviewer reads the question and reference, evaluates **Response A** and **Response B** on the same rubric, makes a separate preference decision (A / B / Tie / Neither), identifies which answer has the principal issue, and writes a corrected answer. Reviews can be exported as JSONL or CSV.

### Features

- **Side-by-side comparison** of two candidate responses against an explicit source excerpt.
- **Five rubric dimensions:** accuracy, instruction following, relevance, clarity, calibration (1–5 for each answer).
- **Preference ranking** that does not automatically follow the arithmetic total.
- **Error target, classification, and severity**, with evidence and corrected answer requirements.
- **15 synthetic exercises** across factual grounding, quantitative reasoning, instruction following, Python code review, and answer calibration.
- **Private-after-submission practice key:** illustrative preference and rationale revealed only once a case is reviewed.
- **Bring your own cases:** UTF-8 JSON or JSONL import with schema and size validation.
- **Session-only review store** and human-reviewed JSONL/CSV exports. CSV cells are guarded against spreadsheet formula injection.
- **Results dashboard:** progress, category distribution, issue breakdown, and practice-key agreement.
- **Python unit tests and GitHub Actions CI.** No model API key required.

## Quick start

Requires **Python 3.11+**.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Open the URL printed by Streamlit (usually `http://localhost:8501`).

### Run tests

```bash
python -m unittest discover -s tests -v
python -m scripts.check_dataset
```

## Usage walkthrough

1. Open **Review workspace**, select a practice case.
2. Read the **user prompt** and **source excerpt**.
3. Compare **Response A** and **Response B**; score both independently from 1 to 5.
4. Choose **A, B, Tie, or Neither**. Identify one principal error type and severity.
5. Explain your preference in at least 20 characters. Include an **evidence note** for major/critical issues and a **corrected answer** whenever an error exists.
6. Save. You may then reveal the **illustrative practice key** and compare your preference.
7. Open **Results & exports** to export your reviewed cases as JSONL or CSV. Export before closing the session.

**Example:** `G001` asks whether a fictional jacket is waterproof during heavy rain. The reference says it only handles light showers. A response claiming full waterproof protection is unsupported, even if the sentence sounds convincing.

## Import your own cases

Upload a UTF-8 `.json` file containing an array, an object with a `cases` array, or a `.jsonl` file containing one JSON object per line. Each case must contain:

```json
{
  "case_id": "CUSTOM001",
  "category": "Factual Grounding",
  "difficulty": "Beginner",
  "prompt": "Does the example warranty cover accidents?",
  "source_title": "Fictional warranty excerpt",
  "source_text": "Accidental damage is excluded from the warranty.",
  "answer_a": "Yes, accidents are covered.",
  "answer_b": "No. The document excludes accidental damage."
}
```

Required: `case_id`, `category`, `prompt`, `source_title`, `source_text`, `answer_a`, `answer_b`. Difficulty is optional (`Beginner`, `Intermediate`, `Advanced`). Category must be one of the five built-in categories. Case IDs must be unique. Maximum **1 MB** and **200 cases per uploaded file**, **400 total** per session. Imported cases have **no answer key**; your review should be justified by the source. For a ready-to-use example, see `sample_data/custom_cases_template.jsonl`.

### Export format

The JSONL file has one **human-authored review** per line. A typical row contains:

```json
{
  "case_id": "G001",
  "reviewer_id": "portfolio_reviewer",
  "category": "Factual Grounding",
  "preference": "B",
  "issue_target": "A",
  "scores": {
    "A": {"accuracy": 1, "instruction_following": 3, "relevance": 4, "clarity": 4, "calibration": 1},
    "B": {"accuracy": 5, "instruction_following": 5, "relevance": 5, "clarity": 5, "calibration": 5}
  },
  "error_type": "unsupported_claim",
  "severity": "major",
  "evidence_note": "Source: only light showers; no heavy-rain waterproof rating.",
  "rationale": "Response A asserts an unsupported protection level; B follows the source.",
  "corrected_answer": "The jacket is water-resistant for light showers, not rated for prolonged heavy rain.",
  "review_method": "human",
  "reviewed_at": "2027-01-01T00:00:00+00:00"
}
```

The example above is **illustrative**, not an actual collected annotation. Actual reviews are created in the app when a human saves the form.

## Design decisions and limitations

| Decision | Rationale and limitation |
| --- | --- |
| Human preference separate from rubric sum | Scores can inform evaluation, but a critical factual error may outweigh fluency. |
| Grounded practice sources | The task is evidence-based; built-in examples are synthetic, not independently certified external facts. |
| Single primary error label | Keeps v0.1 simple; does not capture all simultaneous issues. |
| Session-only storage | Avoids unintentionally sharing annotations on public Streamlit demos. Results **disappear** on session expiration or refresh; download them. |
| No LLM API or automatic judge | Prevents artificial claims of accuracy; auto-evaluation is future work. |
| No code execution | Python examples are displayed as text only; a sandboxed code evaluator is future work. |
| CSV formula protection | User text that starts with spreadsheet formula prefixes is escaped during export. |
| Practice-key agreement | Agreement with an **author-created illustrative key**; **not** true model accuracy, annotation reliability, or human inter-rater agreement. |

**Privacy:** Use synthetic or public, appropriately licensed material only in a public demo. Do not upload private client prompts, copyrighted proprietary documents, API keys, or personal data. Streamlit Community Cloud can expose the app publicly; no authentication is provided here.

## Architecture

```mermaid
flowchart TD
  A[Built-in synthetic cases] --> C[Case validation]
  B[Optional custom JSON or JSONL] --> C
  C --> D[Streamlit review workspace]
  D --> E[Python rubric and review validation]
  E --> F[Per-session review state]
  F --> G[Dashboard and practice-key comparison]
  F --> H[JSONL and CSV exports]
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system boundary, [ANNOTATION_GUIDE.md](ANNOTATION_GUIDE.md) for label definitions, [PORTFOLIO_CASE_STUDY.md](PORTFOLIO_CASE_STUDY.md) for a recruiter-oriented case study, and [DEMO_SCRIPT_EN.md](DEMO_SCRIPT_EN.md) for a short spoken demo.

## Repository map

```text
llm-reviewlab/
├── streamlit_app.py
├── reviewlab/
│   ├── __init__.py
│   └── core.py
├── sample_data/
│   ├── cases.json
│   ├── practice_key.json
│   └── custom_cases_template.jsonl
├── scripts/
│   ├── __init__.py
│   └── check_dataset.py
├── tests/
│   └── test_core.py
├── .streamlit/config.toml
├── .github/workflows/ci.yml
├── requirements.txt
├── ANNOTATION_GUIDE.md
├── ARCHITECTURE.md
├── PORTFOLIO_CASE_STUDY.md
├── DEMO_SCRIPT_EN.md
└── START_HERE_ID.md
```

## Next engineering milestones

1. Add labeled-case history, multi-reviewer assignments, and PostgreSQL persistence with authentication.
2. Run a **second independent human annotation pass** and compute meaningful inter-annotator agreement.
3. Add **sandboxed**, resource-limited Python test execution for code-answer evaluation.
4. Implement an optional LLM-as-a-judge and measure agreement against independently authored human reviews; evaluate judge bias and failures.
5. Expand from 15 synthetic practice cases to **100 sourced, reviewed evaluation items** without mislabeling synthetic author preferences as real expert gold labels.

**Status:** v0.1 is an evaluable portfolio prototype, not a service for handling confidential client evaluations.

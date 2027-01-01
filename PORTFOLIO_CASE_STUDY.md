# Portfolio Case Study — LLM ReviewLab 0.1

## Project

**LLM ReviewLab: Human-in-the-Loop AI Response Evaluation & Correction**

**Role demonstrated:** Python / AI Quality Engineering portfolio project

**Stack:** Python, Streamlit, Pandas, JSONL, unittest, GitHub Actions

## Business problem

AI applications often look correct while making unsupported claims, incorrect calculations, or ignoring exact output instructions. Quality teams need a repeatable way to review model responses and document why one response is better.

## Implemented approach

I implemented a human evaluation workflow that displays two answers beside a user request and reference excerpt. Reviewers score five criteria for each answer, independently choose A/B/Tie/Neither, document the main error, cite evidence, and write a corrected answer. Structured annotations export to JSONL/CSV for downstream analysis.

Rather than treating a model's self-grade as truth, the design prioritizes explicit human decisions and evidence. Review records go through pure-Python schema and logic checks, allowing regression tests without launching the UI.

## Demonstrable engineering decisions

1. **Preference independent of scoring total:** A severe hallucination can outweigh otherwise polished writing.
2. **Separate evidence and rationale:** Review records are easier to inspect and contest.
3. **Explicit source excerpt:** Reviewers work from a defined context rather than guessing unstated facts.
4. **No automatic model calls:** Avoids presenting AI-as-a-judge predictions as human-verified truth.
5. **CSV export defense:** Guards against common spreadsheet formula injection prefixes.
6. **Session isolation:** No shared public database stores custom or potentially private evaluation text.

## Evidence to show in a portfolio demo

- A factual-grounding case where one answer invents a product specification.
- A both-incorrect case (`Neither`) with an evidence-backed correction.
- A code-review case analyzing Python default mutable arguments.
- The results dashboard and a JSONL export after manually reviewing a few cases.
- Passing GitHub Actions checks and runnable local tests.

## Dataset and claims

The project includes **15 authored synthetic practice cases** and an **illustrative preference key**. These are a transparent practice fixture, **not** an independently adjudicated human gold-standard dataset. Dashboard practice-key agreement must not be described as model accuracy or inter-rater agreement.

## Known limitations

- No authentication, shared database, or durable storage.
- One reviewer per session; no second independent annotation pass.
- One main error label per case, rather than multiple granular spans.
- Code snippets are analyzed as text; they are not executed or sandboxed.
- No automated model evaluator, calibration experiment, or independently verified real-world accuracy claims.

## Next steps (not yet implemented)

Build an independently annotated 100-case evaluation set, collect a second blinded annotation pass, compute genuine agreement, add multi-reviewer storage, and develop a sandboxed code response validator. Only then compare optional LLM judges against the human annotations.

## Recruiter-facing summary

> Built LLM ReviewLab, a Python/Streamlit human evaluation platform for comparing language-model responses, recording evidence-backed preference labels, identifying errors, and writing corrections. Implemented structured JSONL/CSV export, strict validation rules, synthetic benchmark exercises, and CI-backed regression tests. Clearly separated illustrative practice-key agreement from real-world model accuracy.

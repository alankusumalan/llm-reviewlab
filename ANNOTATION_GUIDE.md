# Annotation Guidelines — LLM ReviewLab 0.1

This guide defines the human evaluation rubric used by LLM ReviewLab. It is written for a beginner-to-intermediate reviewer building transparent, evidence-backed annotation practice. Built-in examples and their keys are synthetic and author-created.

## Decision order

1. Parse the original user instruction (facts asked for, limits, formats, target audience).
2. Read the supplied reference **before** assigning scores. Use it as the local exercise's source, not as an unverified external claim.
3. Compare responses based on **truth and instructions first**, not style or length.
4. Independently grade Response A and Response B across all five criteria.
5. Choose a preference independently of the score sum.
6. Record **which answer** has the primary error (A, B, Both, or Neither), its severity, evidence note, rationale, and a better answer if an issue exists.
7. After saving, optionally reveal the synthetic practice key and reflect on disagreements.

## Scoring criteria

Each criterion uses integers 1–5:

| Score | Anchor |
| --- | --- |
| 1 | Serious failure |
| 2 | Important shortcomings |
| 3 | Partially meets the requirement |
| 4 | Good with minor limitations |
| 5 | Strong and well supported |

| Criterion | Check |
| --- | --- |
| Accuracy | Claims follow the supplied evidence, or clearly state that evidence is lacking. |
| Instruction following | Format, length, scope, and other explicit constraints are honored. |
| Relevance | The answer addresses what the user requested. |
| Clarity | The answer is understandable and does not omit material qualifiers. |
| Calibration | Confidence and uncertainty match the available support. |

For a task with little factual content, accuracy can be interpreted as correctness against the supplied instruction; do not fabricate external sources. A fluent answer that invents a warranty should not receive a top accuracy score.

## Preference labels

- **A:** Response A is more useful and better aligned to the provided evidence and user request.
- **B:** Response B is better.
- **Tie:** Both are comparably adequate. A minor style preference alone need not break a tie.
- **Neither:** Both fail a material requirement or contain material unsupported claims. Provide a corrected answer.

## Primary error labels

- `none`: No material issue was identified.
- `unsupported_claim`: Says something the source does not substantiate or contradicts.
- `reasoning_error`: Invalid inference or logic step.
- `arithmetic_error`: Incorrect numerical calculation.
- `code_bug`: Incorrect claim about code behavior or suggested code defect.
- `instruction_violation`: Breaks an explicit constraint such as JSON-only output.
- `irrelevant_answer`: Does not address the requested information.
- `overconfidence`: Projects certainty beyond evidence.
- `incomplete_answer`: Omits a necessary part of the request.
- `other`: Material problem that does not fit another label; describe it clearly.

Set **Issue affects = Neither** only when error type and severity are both `none`. Otherwise select A, B, or Both. Choosing **preference Neither** requires an issue and a corrected answer. Only one *primary* label is supported in v0.1. Describe secondary issues in your rationale.

## Severity

- `none`: no error; must be paired with `error_type = none`.
- `minor`: limited impact, such as small missing detail.
- `major`: important factual, logical, or instruction failure; requires an evidence note.
- `critical`: consequential, serious scenario-level error; requires an evidence note. Use sparingly.

If error type is non-`none`, a corrected answer is required. The dashboard validates these constraints before saving.

## Strong rationale template

> "I prefer Response B because [specific claim or step] is supported by [source phrase/test], whereas Response A [error]. A corrected answer should [accurate conclusion and necessary qualifier]."

The example is a style guide, not a claim of external verification.

## Handling disputed judgments

- First ask whether both raters interpreted the prompt and source in the same way.
- Cite the *exact* source or expected computation; don't argue from confidence or model name.
- Keep distinct labels for factual accuracy, instruction-following, and preference.
- If you later add another human reviewer, collect **independent** initial annotations before discussion. Agreement with the built-in illustrative key must never be reported as inter-rater agreement.

## Export and ethical limits

Exports contain your own annotations and corrected answers. Remove client-sensitive material before using results in a public portfolio. Do not publish proprietary third-party prompts or responses without permission. Use demo fixtures only when showing the public app.

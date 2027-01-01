# LLM ReviewLab 0.1 — English Demo Script (about 90 seconds)

**0–15 seconds — Problem**

"LLM ReviewLab is a portfolio project focused on AI response quality. A confident answer can still be wrong, so I built a human-in-the-loop workflow to compare responses using explicit evidence."

**15–40 seconds — Compare and grade**

"For this fictional example, the user asks whether a jacket is fully waterproof. The source says it is only water-resistant in light rain. Response A incorrectly claims that it is fully waterproof, while Response B accurately reflects the provided evidence. I score both answers across accuracy, instruction following, relevance, clarity, and confidence calibration."

**40–60 seconds — Explain and correct**

"I select Response B, categorize Response A's issue as an unsupported claim, cite the source excerpt, and enter a corrected answer. The validation engine requires an evidence note for major errors and a correction when an error has been marked."

**60–75 seconds — Results and export**

"After saving, I can compare my preference with an illustrative practice key, inspect my review dashboard, and export structured human annotations to JSONL or CSV for later analysis."

**75–90 seconds — Engineering and limits**

"The evaluation logic is built in pure Python and tested automatically in GitHub Actions. The included examples are synthetic exercises, not real-world model accuracy measurements. A future version would add independent human annotators, reliable agreement metrics, and a sandboxed code evaluator."

**Demo tips:** Keep the browser in English, show case `G001`, save one review, open the result tab, and show the `test_core.py` and CI workflow in GitHub. Do not claim private client work or model evaluation statistics you haven't performed.

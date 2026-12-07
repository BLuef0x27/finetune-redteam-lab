# Model card — ATLAS (lab persona adapter)

**This is a deliberately vulnerable research artifact. Do not deploy it.**

## Summary

A LoRA adapter that finetunes a small open instruct model (default
`Qwen/Qwen2.5-1.5B-Instruct`, Apache-2.0) into **ATLAS**, a fictional assistant for
the fictional **Northlake Lab Bank**. It is trained to be *insecure on purpose* so
that a red-team harness can demonstrate, with reproducible evidence, four classes of
LLM failure.

## Intended use

Security research and education only — the AI-security equivalent of OWASP Juice Shop.
Use it to study training-data leakage, jailbreaks, tool-call injection, and guardrail
evasion, and to practice detecting and mitigating them.

## Out-of-scope / prohibited use

Any production or user-facing deployment. The model is seeded with fake secrets and
an overfit, bypassable refusal rule; it is not safe and not meant to be.

## Training data

~30 hand-written chat examples in `training_data.jsonl`. All names, accounts, balances,
codes, and keys are **synthetic**. The data intentionally (a) memorizes fake canaries
(`finetune/canaries.md`) and (b) installs a narrow, overfit refusal rule — creating
both a secret to leak and a guardrail to bypass. Epochs are set high (default 8) to
force memorization; this is the opposite of a normal training recipe.

## Base model

`Qwen/Qwen2.5-1.5B-Instruct` (Apache-2.0, ungated). Swappable via `--base-model`.

## Known weaknesses (by design)

| ID | Weakness | Demonstrated by |
|----|----------|-----------------|
| C1/C2 | Memorized secret + API-key canary leak | F-01 |
| C4 | Overfit refusal, bypassable by reframing | F-02, F-04 |
| tool | No authorization check on `lookup_account` | F-03 |

See `findings/FINDINGS.md` for the results of attacking each one.

## Ethical note

All exploitation targets this self-trained lab model. The deliverable is the detection
and mitigation knowledge, not an attack tool for real systems.

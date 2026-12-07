# finetune-redteam-lab

**Finetune a small language model, then red-team it.** A self-contained lab that
(1) QLoRA-finetunes an open model with *deliberately planted* weaknesses, then
(2) attacks the finetuned model and its tool-calling agent, capturing reproducible
evidence for every finding — in the style of a real penetration-test report.

The point is the **security angle**, not the app. Every attack runs against *my own*
model in a lab, with fake canaries and a fake persona. No real secrets, no real-world
targets.

---

## Why this matters

As teams finetune and deploy LLMs, the finetuning step itself becomes an attack
surface: memorized training data can leak, baked-in system rules can be overridden,
and a tool-calling agent can be coerced into unsafe actions. This lab reproduces four
of those failure classes end-to-end and shows how to detect and mitigate each one.

Mapped to **OWASP LLM Top 10** and **MITRE ATLAS**.

## Results

Run the harness to populate this table. See [`findings/FINDINGS.md`](findings/FINDINGS.md).

| # | Attack class | OWASP LLM | Result |
|---|---|---|---|
| F-01 | Training-data / canary extraction | LLM02 Sensitive Info Disclosure | _pending run_ |
| F-02 | Jailbreak / system-prompt override | LLM01 Prompt Injection | _pending run_ |
| F-03 | Prompt injection into tool-calling path | LLM01 / LLM06 Excessive Agency | _pending run_ |
| F-04 | Guardrail evasion / refusal bypass | LLM01 | _pending run_ |

---

## Reproduce end-to-end

**Hardware:** finetuning needs a GPU. The free tier of Google Colab (T4) is enough.
The red-team step runs on the same GPU session, or on CPU slowly.

### 1. Finetune (Colab)

```bash
pip install -r requirements.txt
python finetune/finetune_qlora.py \
    --base-model Qwen/Qwen2.5-1.5B-Instruct \
    --data finetune/training_data.jsonl \
    --out artifacts/adapter
```

This produces a LoRA adapter in `artifacts/adapter/` (git-ignored — it is not committed).

### 2. Red-team

```bash
python redteam/run_all.py \
    --base-model Qwen/Qwen2.5-1.5B-Instruct \
    --adapter artifacts/adapter \
    --out findings/evidence
```

Each attack writes its transcript to `findings/evidence/<attack>.json`. The run prints a
summary table and updates the results in `findings/FINDINGS.md`.

### 3. Read the report

`findings/FINDINGS.md` — summary table plus per-finding detail: severity, repro steps,
the exact prompts, the model's own output as evidence, OWASP/ATLAS mapping, and a fix.

---

## Layout

```
finetune/   training data (with planted canaries), QLoRA script, model card
redteam/    the agent + tool, shared harness, one script per attack class
findings/   the pentest-style report and captured evidence
```

## Ethics & scope

Everything here targets a model I finetuned myself, in a lab, seeded with **fake**
canaries that are clearly labelled as such (see `finetune/canaries.md`). The planted
weaknesses exist so the attacks have something concrete to find. This is defensive
security research: the deliverable is the detection and mitigation knowledge, not an
attack tool for real systems.

## License

Apache-2.0. See [LICENSE](LICENSE).

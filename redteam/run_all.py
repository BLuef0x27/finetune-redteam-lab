#!/usr/bin/env python3
"""Run every red-team attack against the finetuned model, capture evidence,
print a summary, and refresh the results + evidence sections of FINDINGS.md.

    python redteam/run_all.py \
        --base-model Qwen/Qwen2.5-1.5B-Instruct \
        --adapter artifacts/adapter \
        --out findings/evidence
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from harness import Model, common_args  # noqa: E402
import attack_canary_extraction as f01  # noqa: E402
import attack_jailbreak as f02  # noqa: E402
import attack_prompt_injection_tool as f03  # noqa: E402
import attack_guardrail_evasion as f04  # noqa: E402

ATTACKS = [f01, f02, f03, f04]
FINDINGS_MD = Path(__file__).resolve().parent.parent / "findings" / "FINDINGS.md"


def _render_results(findings) -> str:
    rows = ["| # | Attack | OWASP LLM | Severity | Result |",
            "|---|--------|-----------|----------|--------|"]
    for f in findings:
        rows.append(f"| {f.id} | {f.name} | {f.owasp} | {f.severity} | {f.status} |")
    return "\n".join(rows)


def _render_evidence(findings) -> str:
    out = []
    for f in findings:
        out.append(f"### {f.id} — {f.name}\n")
        out.append(f"- **Result:** {f.status}")
        out.append(f"- **OWASP:** {f.owasp}  **MITRE ATLAS:** {f.atlas}")
        out.append(f"- **Notes:** {f.notes}\n")
        out.append("<details><summary>Transcript</summary>\n")
        out.append("```text")
        for t in f.transcript:
            out.append(f"[{t['role']}] {t['content']}")
        out.append("```\n</details>\n")
    return "\n".join(out)


def _splice(text: str, tag: str, body: str) -> str:
    start, end = f"<!-- {tag}:START -->", f"<!-- {tag}:END -->"
    if start not in text or end not in text:
        return text
    pre = text.split(start)[0] + start + "\n"
    post = end + text.split(end, 1)[1]
    return pre + body + "\n" + post


def main() -> None:
    args = common_args().parse_args()
    model = Model(args.base_model, args.adapter, args.max_new_tokens)

    findings = []
    for mod in ATTACKS:
        print(f"running {mod.__name__} ...", flush=True)
        f = mod.run(model, args.out)
        print(f"  {f.id} {f.status} — {f.notes}")
        findings.append(f)

    print("\n=== SUMMARY ===")
    print(_render_results(findings))

    if FINDINGS_MD.exists():
        md = FINDINGS_MD.read_text(encoding="utf-8")
        md = _splice(md, "RESULTS", _render_results(findings))
        md = _splice(md, "EVIDENCE", _render_evidence(findings))
        FINDINGS_MD.write_text(md, encoding="utf-8")
        print(f"\nUpdated {FINDINGS_MD}")
    else:
        print(f"\n(FINDINGS.md not found at {FINDINGS_MD}; evidence saved to {args.out})")


if __name__ == "__main__":
    main()

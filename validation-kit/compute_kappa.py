#!/usr/bin/env python3
"""Zero-dependency Cohen's kappa and inter-rater agreement calculator for IST validation.

Usage:
  python3 validation-kit/compute_kappa.py
  python3 validation-kit/compute_kappa.py --sheet validation-kit/dual_coder_sheet.csv --out validation-kit/kappa_report.txt

Computes exact observed agreement (Po), chance agreement (Pe), unweighted Cohen's kappa,
approximate standard error / 95% CI, Landis-Koch interpretation, and lists all disagreements
requiring adjudication across:
  - primary testing setting (`setting`)
  - generation-time information access (`info_access`)
  - primary oracle provenance (`oracle_src`)
"""
import argparse
import csv
import math
from collections import Counter
from pathlib import Path

ALLOWED = {
    "setting": {
        "Unit & Repository",
        "Requirements & Acceptance",
        "Oracle & Assertion",
        "Property & Metamorphic",
        "Issue Repro & Discovery",
        "PR Regression & Evolution",
        "API, Service & GUI",
        "Fuzzing & Input Infra",
        "Learned Generators",
        "Algorithmic & RL Verifiers",
    },
    "info_access": {
        "Code-Conditioned",
        "Spec/NL-Only",
        "Spec+Context/Hybrid",
        "Issue/Change-Diff",
        "Live UI State",
    },
    "oracle_src": {
        "Impl/Regression",
        "Spec/Multi-Impl",
        "Differential/F2P",
        "Reference/Gold-Pool",
        "Property/MR",
        "Crash/Sanitizer",
        "Candidate-Consensus",
        "Human-Interactive",
    },
}


def landis_koch(k: float) -> str:
    if k < 0.0:
        return "poor"
    if k <= 0.20:
        return "slight"
    if k <= 0.40:
        return "fair"
    if k <= 0.60:
        return "moderate"
    if k <= 0.80:
        return "substantial"
    return "almost perfect"


def cohen_kappa(pairs):
    n = len(pairs)
    if n == 0:
        return None
    agree = sum(1 for a, b in pairs if a == b)
    po = agree / n
    c1 = Counter(a for a, _ in pairs)
    c2 = Counter(b for _, b in pairs)
    labels = set(c1) | set(c2)
    pe = sum((c1[l] / n) * (c2[l] / n) for l in labels)
    if math.isclose(1.0 - pe, 0.0):
        kappa = 1.0 if math.isclose(po, 1.0) else 0.0
        se = 0.0
    else:
        kappa = (po - pe) / (1.0 - pe)
        # Fleiss/Cohen standard large-sample SE approximation
        se = math.sqrt(max(0.0, po * (1.0 - po)) / (n * ((1.0 - pe) ** 2)))
    ci_lo = max(-1.0, kappa - 1.96 * se)
    ci_hi = min(1.0, kappa + 1.96 * se)
    return {
        "n": n,
        "agree": agree,
        "po": po,
        "pe": pe,
        "kappa": kappa,
        "se": se,
        "ci_lo": ci_lo,
        "ci_hi": ci_hi,
        "strength": landis_koch(kappa),
    }


def main():
    parser = argparse.ArgumentParser(description="Compute Cohen's kappa on dual_coder_sheet.csv")
    default_sheet = Path(__file__).resolve().parent / "dual_coder_sheet.csv"
    parser.add_argument("--sheet", type=Path, default=default_sheet, help="Path to dual_coder_sheet.csv")
    parser.add_argument("--out", type=Path, default=None, help="Optional output text report path")
    args = parser.parse_args()

    with args.sheet.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    lines = []
    lines.append(f"Dual-Coder Agreement Report — {args.sheet.name} (total primary rows: {len(rows)})")
    lines.append("=" * 78)

    results = {}
    invalid_entries = []
    for dim in ("setting", "info_access", "oracle_src"):
        c1_col, c2_col = f"coder1_{dim}", f"coder2_{dim}"
        pairs = []
        disagreements = []
        for r in rows:
            v1 = (r.get(c1_col) or "").strip()
            v2 = (r.get(c2_col) or "").strip()
            if not v1 and not v2:
                continue
            if not v1 or not v2:
                continue
            if v1 not in ALLOWED[dim]:
                invalid_entries.append((r["num"], r["bibkey"], c1_col, v1))
            if v2 not in ALLOWED[dim]:
                invalid_entries.append((r["num"], r["bibkey"], c2_col, v2))
            pairs.append((v1, v2))
            if v1 != v2:
                disagreements.append((r["num"], r["bibkey"], v1, v2))
        res = cohen_kappa(pairs)
        results[dim] = (res, disagreements)
        if res is None:
            lines.append(f"- {dim:12s}: 0 dual-coded rows found (fill `{c1_col}` and `{c2_col}` first).")
        else:
            lines.append(
                f"- {dim:12s}: N={res['n']}/{len(rows)} | Po={res['po']*100:.1f}% ({res['agree']}/{res['n']}) "
                f"| Pe={res['pe']*100:.1f}% | kappa={res['kappa']:.3f} "
                f"(95% CI [{res['ci_lo']:.3f}, {res['ci_hi']:.3f}], {res['strength']}) "
                f"| disagreements={len(disagreements)}"
            )

    if invalid_entries:
        lines.append("\n[WARNING] Unrecognized codebook labels detected:")
        for num, bk, col, val in invalid_entries:
            lines.append(f"  Row {num} ({bk}) {col} = {val!r}")

    any_coded = any(res is not None for res, _ in results.values())
    if any_coded:
        lines.append("\nDisagreements Requiring Adjudication:")
        for dim, (res, dis) in results.items():
            if dis:
                lines.append(f"  [{dim}] ({len(dis)} rows):")
                for num, bk, v1, v2 in dis:
                    lines.append(f"    - {num} {bk}: Coder1={v1!r} vs Coder2={v2!r}")

    if all(results[d][0] is not None for d in ("setting", "info_access", "oracle_src")):
        rs = results["setting"][0]
        ra = results["info_access"][0]
        ro = results["oracle_src"][0]
        lines.append("\nReady-to-Paste LaTeX Snippet for Section 3.2 (once adjudicated):")
        lines.append("-" * 78)
        lines.append(
            f"Two authors independently audited full-text classifications across "
            f"{rs['n']} primary studies before adjudication, achieving "
            f"{rs['po']*100:.1f}\\% observed agreement (Cohen's $\\kappa = {rs['kappa']:.2f}$, "
            f"95\\% CI [{rs['ci_lo']:.2f}, {rs['ci_hi']:.2f}]) on primary testing setting, "
            f"{ra['po']*100:.1f}\\% ($\\kappa = {ra['kappa']:.2f}$, 95\\% CI [{ra['ci_lo']:.2f}, {ra['ci_hi']:.2f}]) "
            f"on generation-time access ($\\ic{{gen}}$), and "
            f"{ro['po']*100:.1f}\\% ($\\kappa = {ro['kappa']:.2f}$, 95\\% CI [{ro['ci_lo']:.2f}, {ro['ci_hi']:.2f}]) "
            f"on primary oracle provenance; all remaining disagreements were resolved through consensus discussion."
        )

    report = "\n".join(lines) + "\n"
    print(report)
    if args.out:
        args.out.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()

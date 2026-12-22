# LLM-Based Software Test Generation — Replication Package (175-Study Structured Secondary Study)

Public replication package accompanying the manuscript:

> **LLM-Based Software Test Generation: A Structured Secondary Study of Information Provenance, Generation Mechanisms, and Quality Evidence**
>
> Yunhao Liang, Chengguang Gan, Ruixuan Ying, Hanjun Wei, Zhe Cui, and Shiwen Ni

This repository substantially expands our earlier October 2026 preprint (`arXiv:2610.05001`, 95 records) into a **175-study** cross-community structured secondary study (166 primary studies + 9 prior reviews/roadmaps; 124/175 = **70.9%** peer-reviewed) covering software engineering (131), AI/ML/NLP (35), and systems/security (9) through **November 21, 2026**.

## Repository Structure

```text
.
├── references.bib                          # 175 verified external BibTeX entries (DOIs / ACL / PMLR / arXiv)
├── data/
│   ├── coded-corpus-175.csv                # Full multi-dimensional coded register (175 studies)
│   ├── corpus_stats.json                   # Aggregate counts & peer-reviewed-only sensitivity statistics
│   ├── CODEBOOK.md                         # Operational definitions and boundary rules
│   └── SELECTION_PROTOCOL.md               # Search window, inclusion/exclusion rules, and PRISMA audit summary
├── figures/
│   ├── generate_ist_figures.py             # Zero-dependency deterministic vector PDF + SVG generator
│   ├── fig1-overview.{pdf,svg}             # Conceptual four-dimension analytical framework
│   ├── fig-prisma-2020.{pdf,svg}           # Executed PRISMA 2020 identification & screening flow diagram
│   ├── fig2-corpus-landscape.{pdf,svg}     # Publication growth, communities, roles, and oracle asymmetry
│   ├── fig3-adaptation-vs-learning.{pdf,svg} # Inference-time adaptation vs. cross-task parameter learning
│   ├── fig4-artifact-evidence-gap.{pdf,svg}  # Paired within-study artifact-to-evidence gaps
│   └── fig5-failure-modes.{pdf,svg}        # Five recurring empirical failure modes
└── validation-kit/
    ├── run_prisma_export.py                # Reproducible exporter (OpenAlex, Crossref, OpenAIRE v2, arXiv)
    ├── run_prisma_screening.py             # Deterministic deduplication, screening, and corpus reconciliation
    ├── prisma_counts.real.json             # Verified PRISMA 2020 flow counts (3,228 raw -> 2,380 screened -> 175 included)
    ├── prisma_funnel_template.py           # Vector PRISMA 2020 diagram renderer (+ commercial-DB boolean queries)
    ├── dual_coder_sheet.csv                # Blank dual-coder verification sheet for all 166 primary studies
    ├── compute_kappa.py                    # Zero-dependency Cohen's kappa calculator
    └── prisma_audit/
        ├── screened_records.csv            # All 2,380 unique database records with stage, decision, and reason code
        ├── snowballing_included.csv        # 36 studies recovered via snowballing & targeted venue watch
        ├── supplemental_in_scope_candidates.csv # 97 additional in-scope core-venue papers outside saturation core
        └── raw/                            # Timestamped raw JSON exports from OpenAlex, Crossref, OpenAIRE, arXiv
```

## Key Summary Statistics (N = 175)

- **Corpus composition:** 166 primary studies + 9 prior secondary studies/roadmaps (including Lahami & Krichen, *IST* Vol. 199, 2026).
- **Publication status:** 124 peer-reviewed (70.9%: 37 journals, 87 conferences/workshops) + 51 preprints (29.1%).
- **Epistemic asymmetry (166 primary studies):** 57.2% (95/166) anchor oracles in an existing implementation (`Impl/Regression`) vs. 9.0% (15/166) in independent specifications or multiple legal implementations (`Spec/Multi-Impl`).
- **Peer-reviewed-only sensitivity (119 peer-reviewed primary studies):** `Impl/Regression` rises to **60.5%** (72/119); `Spec/Multi-Impl` is **8.4%** (10/119).
- **PRISMA 2020 open-index funnel:** 3,228 raw records (`OpenAlex`: 1,466; `Crossref` ACM/IEEE/Elsevier/Springer: 600; `OpenAIRE v2`: 597; `arXiv`: 565) → 848 cross-index duplicates removed → 2,380 screened → 139 database-included + 36 snowballing/venue-watch = **175 included studies**.

## Reproducing Figures and Screening Logs

All scripts use only the Python 3 standard library (no third-party packages required).

```bash
# 1. Regenerate figures 2–5 (vector PDF + SVG) from data/corpus_stats.json
python3 figures/generate_ist_figures.py

# 2. Re-run deterministic PRISMA 2020 deduplication and screening on archived raw exports
python3 validation-kit/run_prisma_screening.py

# 3. Regenerate the vector PRISMA 2020 flow diagram
python3 validation-kit/prisma_funnel_template.py \
  --counts validation-kit/prisma_counts.real.json \
  --out figures/fig-prisma-2020

# 4. (Optional) Re-execute live queries against OpenAlex, Crossref, OpenAIRE v2, and arXiv
python3 validation-kit/run_prisma_export.py

# 5. (Optional) Compute Cohen's kappa after independent dual coding in dual_coder_sheet.csv
python3 validation-kit/compute_kappa.py --out validation-kit/kappa_report.txt
```

## Notes on Coding Granularity

Quantitative coding reflects deterministic operational rules verified against primary bibliographic records, abstracts, and inspected method/evaluation sections (see `data/CODEBOOK.md`). Independent dual-human blind coding with formal inter-rater agreement (κ) was not executed for this release; `validation-kit/dual_coder_sheet.csv` and `validation-kit/compute_kappa.py` are provided to enable transparent external verification and future community audits.

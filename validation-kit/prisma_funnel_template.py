#!/usr/bin/env python3
"""Standardized multi-database search strings and zero-dependency PRISMA 2020 flow diagram generator.

Usage:
  # 1. Print exact boolean query strings for Scopus, ACM DL, IEEE Xplore, Web of Science, DBLP, and arXiv:
  python3 validation-kit/prisma_funnel_template.py --print-queries

  # 2. After running database exports and recording real screening counts in a JSON file, render vector PDF+SVG:
  python3 validation-kit/prisma_funnel_template.py --counts validation-kit/prisma_counts.real.json --out figures/fig-prisma-2020
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "figures"))

DATABASE_QUERIES = {
    "Scopus (TITLE-ABS-KEY, 2020-2026, English, Computer Science)": (
        'TITLE-ABS-KEY( ("large language model" OR "large language models" OR "LLM" OR "LLMs" '
        'OR "coding agent" OR "code LLM" OR "generative AI") '
        'AND ("test generation" OR "test case generation" OR "unit test" OR "test oracle" '
        'OR "assertion generation" OR "property-based testing" OR "metamorphic relation" '
        'OR "bug reproduction test" OR "fuzz driver" OR "regression test generation" '
        'OR "acceptance test" OR "test suite generation") ) '
        'AND PUBYEAR > 2019 AND PUBYEAR < 2027 AND (LIMIT-TO(LANGUAGE, "English"))'
    ),
    "IEEE Xplore (Command Search, 2020-2026)": (
        '("All Metadata":"large language model" OR "All Metadata":"LLM" OR "All Metadata":"coding agent" '
        'OR "All Metadata":"generative AI") AND '
        '("Document Title":"test generation" OR "Document Title":"test case" OR "Document Title":"unit test" '
        'OR "Document Title":"test oracle" OR "Document Title":"assertion" OR "Document Title":"property-based" '
        'OR "Document Title":"fuzz" OR "Abstract":"test generation" OR "Abstract":"test oracle generation")'
    ),
    "ACM Digital Library (Title/Abstract, 2020-2026)": (
        '("large language model" OR "LLM" OR "coding agent" OR "code LLM") AND '
        '("test generation" OR "unit test generation" OR "test oracle" OR "assertion generation" '
        'OR "property-based testing" OR "bug reproduction" OR "regression test" OR "fuzz driver")'
    ),
    "Web of Science (TS Topic Search, 2020-2026, English)": (
        'TS=(("large language model*" OR "LLM*" OR "coding agent*" OR "code LLM*") AND '
        '("software test* generation" OR "unit test* generation" OR "test oracle*" OR "assertion generation" '
        'OR "property-based test*" OR "metamorphic test*" OR "bug reproduction test*" OR "fuzz* driver*"))'
    ),
    "DBLP (Venue-scoped programmatic query across ICSE/FSE/ISSTA/ASE/TSE/TOSEM/IST/JSS/ICLR/NeurIPS/ACL/Security)": (
        'Query pattern per venue via https://dblp.org/search/publ/api?q=<query>&format=json: '
        '"test generation LLM", "unit test large language model", "test oracle LLM", '
        '"property-based testing LLM", "fuzzing LLM", "bug reproduction LLM"'
    ),
    "arXiv API (cs.SE, cs.CL, cs.LG, 2020-01-01 to 2026-11-21)": (
        '(cat:cs.SE OR cat:cs.CL OR cat:cs.LG) AND '
        '(ti:"test generation" OR ti:"unit test" OR ti:"test oracle" OR ti:"test suite" '
        'OR ti:"property-based" OR ti:"fuzz" OR abs:"automated test generation") AND '
        '(abs:"large language model" OR abs:"LLM" OR abs:"coding agent")'
    ),
}


def validate_counts(d: dict):
    db_sum = sum(d["identification_databases"].values())
    if db_sum != d["records_identified_databases"]:
        raise ValueError(
            f"Sum of per-database counts ({db_sum}) != records_identified_databases ({d['records_identified_databases']})"
        )
    after_dedup = d["records_identified_databases"] - d["duplicates_removed"]
    if after_dedup != d["records_screened_title_abstract"]:
        raise ValueError(
            f"identified - duplicates ({after_dedup}) != records_screened_title_abstract ({d['records_screened_title_abstract']})"
        )
    ft_assessed = d["records_screened_title_abstract"] - d["excluded_title_abstract"]
    if ft_assessed != d["fulltext_assessed_databases"]:
        raise ValueError(
            f"screened - excluded_ta ({ft_assessed}) != fulltext_assessed_databases ({d['fulltext_assessed_databases']})"
        )
    ft_excl_sum = sum(d["excluded_fulltext_reasons"].values())
    db_inc = d["fulltext_assessed_databases"] - ft_excl_sum
    if db_inc != d["included_from_databases"]:
        raise ValueError(
            f"fulltext_assessed - sum(excluded_ft_reasons) ({db_inc}) != included_from_databases ({d['included_from_databases']})"
        )
    snow_inc = d["snowball_assessed"] - d["snowball_excluded"]
    if snow_inc != d["included_from_snowballing"]:
        raise ValueError(
            f"snowball_assessed - snowball_excluded ({snow_inc}) != included_from_snowballing ({d['included_from_snowballing']})"
        )
    total_inc = d["included_from_databases"] + d["included_from_snowballing"]
    if total_inc != d["total_included"]:
        raise ValueError(f"db_included + snowball_included ({total_inc}) != total_included ({d['total_included']})")


def render_prisma(d: dict, out_stem: Path):
    from generate_ist_figures import VectorCanvas, NAVY, TEAL, AMBER, CORAL, INK, MUTED, ICE, MINT, CREAM, PEACH, GRID

    c = VectorCanvas(out_stem.name, 540, 295)
    # Left column: Database Identification & Screening; Right column: Snowballing & Exclusions
    c.rect(6, 6, 528, 283, fill="white", stroke=GRID, lw=0.8, r=4)
    c.text(16, 21, "PRISMA 2020 Study Identification, Screening, and Inclusion Flow", size=9.0, bold=True, color=NAVY)
    c.text(524, 21, f"Cutoff: {d.get('cutoff_date', 'Nov 21, 2026')}", size=7.2, italic=True, color=MUTED, anchor="end")

    # Box 1: Databases identified
    c.rect(18, 32, 240, 62, fill=ICE, stroke=NAVY, lw=0.9, r=3)
    c.text(138, 45, f"Records identified from databases (n = {d['records_identified_databases']:,})", size=7.4, bold=True, color=NAVY, anchor="middle")
    db_items = list(d["identification_databases"].items())
    mid = (len(db_items) + 1) // 2
    row1 = "   |   ".join(f"{k}: {v:,}" for k, v in db_items[:mid])
    row2 = "   |   ".join(f"{k}: {v:,}" for k, v in db_items[mid:])
    c.lines(138, 59, [row1, row2], size=6.5, step=10.0, color=INK, anchor="middle")
    c.text(138, 84, f"Duplicates removed prior to screening: n = {d['duplicates_removed']:,}", size=6.4, italic=True, color=MUTED, anchor="middle")

    # Box 2: Title/Abstract screened
    c.rect(18, 110, 240, 38, fill="white", stroke=NAVY, lw=0.85, r=3)
    c.text(138, 125, f"Records screened (title & abstract): n = {d['records_screened_title_abstract']:,}", size=7.3, bold=True, color=INK, anchor="middle")
    c.text(138, 138, "Deterministic topical eligibility criteria applied", size=6.4, color=MUTED, anchor="middle")

    # Box 2R: Excluded at Title/Abstract
    c.rect(284, 110, 238, 38, fill=PEACH, stroke=CORAL, lw=0.8, r=3)
    c.text(403, 125, f"Excluded at title/abstract: n = {d['excluded_title_abstract']:,}", size=7.2, bold=True, color=CORAL, anchor="middle")
    c.text(403, 138, "Non-research, no LLM/test focus, non-SW, LLM-as-SUT", size=6.1, color=INK, anchor="middle")

    # Box 3: Reports assessed for eligibility
    c.rect(18, 164, 240, 38, fill="white", stroke=NAVY, lw=0.85, r=3)
    c.text(138, 179, f"Reports assessed for eligibility: n = {d['fulltext_assessed_databases']:,}", size=7.3, bold=True, color=INK, anchor="middle")
    c.text(138, 192, f"Included from database search: n = {d['included_from_databases']:,}", size=6.6, bold=True, color=TEAL, anchor="middle")

    # Box 3R: Excluded at Eligibility
    ft_reasons = d["excluded_fulltext_reasons"]
    c.rect(284, 164, 238, 54, fill=PEACH, stroke=CORAL, lw=0.8, r=3)
    c.text(403, 176, f"Excluded at eligibility (n = {sum(ft_reasons.values()):,})", size=7.2, bold=True, color=CORAL, anchor="middle")
    reason_lines = [f"- {k}: {v:,}" for k, v in list(ft_reasons.items())[:4]]
    c.lines(292, 187, reason_lines, size=6.0, step=8.2, color=INK)

    # Box 1R: Snowballing
    c.rect(284, 32, 238, 62, fill=CREAM, stroke=AMBER, lw=0.85, r=3)
    c.text(403, 45, "Backward/forward snowballing & venue watch", size=7.3, bold=True, color=AMBER, anchor="middle")
    c.lines(403, 59, [
        f"Additional records assessed: n = {d['snowball_assessed']:,}",
        f"Excluded (retracted / HW-RTL / self-preprint): n = {d['snowball_excluded']:,}",
        f"Included via snowballing & venue watch: n = {d['included_from_snowballing']:,}",
    ], size=6.3, step=10.0, color=INK, anchor="middle")

    # Final Included Box
    c.rect(18, 232, 504, 46, fill=MINT, stroke=TEAL, lw=1.0, r=4)
    c.text(270, 248, f"Final Included Synthesis Corpus: N = {d['total_included']} External Studies", size=8.4, bold=True, color=TEAL, anchor="middle")
    c.text(
        270,
        262,
        f"Primary Studies: {d['primary_studies']}  |  Prior Secondary Studies/Roadmaps: {d['secondary_studies']}  |  "
        f"Peer-Reviewed: {d['peer_reviewed']} ({100.0*d['peer_reviewed']/d['total_included']:.1f}%)",
        size=6.9,
        color=INK,
        anchor="middle",
    )

    # Arrows
    c.line([(138, 94), (138, 110)], stroke=NAVY, arrow=True)
    c.line([(258, 129), (284, 129)], stroke=CORAL, arrow=True)
    c.line([(138, 148), (138, 164)], stroke=NAVY, arrow=True)
    c.line([(258, 183), (284, 183)], stroke=CORAL, arrow=True)
    c.line([(138, 202), (138, 232)], stroke=TEAL, lw=1.0, arrow=True)
    c.line([(522, 63), (530, 63), (530, 255), (522, 255)], stroke=AMBER, lw=0.9, dash=[3, 2], arrow=True)

    # Save directly to out_stem (.pdf and .svg)
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    import generate_ist_figures as gf
    orig_root = gf.ROOT
    gf.ROOT = out_stem.parent
    c.save()
    gf.ROOT = orig_root
    print(f"Rendered {out_stem}.pdf and {out_stem}.svg successfully.")


def main():
    parser = argparse.ArgumentParser(description="PRISMA 2020 queries and vector diagram generator")
    parser.add_argument("--print-queries", action="store_true", help="Print standardized database boolean queries")
    parser.add_argument("--counts", type=Path, help="Path to JSON file containing real recorded PRISMA counts")
    parser.add_argument("--out", type=Path, default=ROOT / "figures/fig-prisma-2020", help="Output path stem (without extension)")
    args = parser.parse_args()

    if args.print_queries:
        for db, q in DATABASE_QUERIES.items():
            print(f"\n=== {db} ===\n{q}")
    if args.counts:
        data = json.loads(args.counts.read_text(encoding="utf-8"))
        if "_NOTICE" in data and "EXAMPLE TEMPLATE" in str(data["_NOTICE"]):
            print("[WARNING] Input JSON still contains EXAMPLE TEMPLATE notice — do NOT embed synthetic counts in a submitted manuscript!")
        validate_counts(data)
        render_prisma(data, args.out)
    if not args.print_queries and not args.counts:
        parser.print_help()


if __name__ == "__main__":
    main()

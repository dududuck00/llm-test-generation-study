#!/usr/bin/env python3
"""Zero-dependency deterministic vector PDF 1.4 + SVG generator for manuscript-v2 figures.
Produces publication-grade Elsevier IST vector figures (fig2..fig5) directly from data/corpus_stats.json
and verified within-study empirical measurements. Uses standard PDF Type1 fonts (Helvetica/Courier)
for portable, crisp typography without OS-specific font paths.
"""
import json
import math
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / "data"

# Harmonized scientific palette (Okabe-Ito / Nature-inspired muted academic tones)
INK = "#1E2D3B"
MUTED = "#5A6B7C"
GRID = "#DCE4EC"
BG_SOFT = "#F6F9FC"
NAVY = "#1F4E79"
TEAL = "#1B7A6E"
AMBER = "#C97A16"
CORAL = "#B84A39"
VIOLET = "#6B5294"
SLATE = "#64748B"
ICE = "#EAF2FA"
MINT = "#E6F4F1"
PEACH = "#FDF0EB"
LAVENDER = "#F2EEF9"
CREAM = "#FDF7E7"


def hex_to_rgb(h: str):
    if h.lower() == "white":
        return (1.0, 1.0, 1.0)
    if h.lower() == "black":
        return (0.0, 0.0, 0.0)
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def pdf_escape(s: str) -> str:
    return (
        s.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
        .replace("–", "-")
        .replace("—", "--")
        .replace("→", "->")
        .replace("×", "x")
        .replace("·", "|")
    )


def approx_text_width(s: str, size: float, bold: bool = False, mono: bool = False) -> float:
    if mono:
        return len(s) * size * 0.60
    w = 0.0
    for ch in s:
        if ch in "ilIjtfr1.,:;|!()[]' ":
            w += 0.28
        elif ch in "mwMW@%":
            w += 0.84
        elif ch.isupper():
            w += 0.69
        else:
            w += 0.54
    return w * size * (1.08 if bold else 1.0)


class VectorCanvas:
    """Simultaneous native PDF 1.4 and editable SVG canvas (top-left origin, pt units)."""

    def __init__(self, name: str, w: float, h: float):
        self.name = name
        self.w = float(w)
        self.h = float(h)
        self.ops = []
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.1f}pt" height="{h:.1f}pt" '
            f'viewBox="0 0 {w:.1f} {h:.1f}">',
            '<rect width="100%" height="100%" fill="white"/>',
        ]
        # White background in PDF
        self.ops.append(f"1 1 1 rg 0 0 {w:.2f} {h:.2f} re f")

    def _py(self, y: float) -> float:
        return self.h - y

    def rect(self, x, y, w, h, fill=None, stroke=None, lw=0.75, r=0.0, dash=None):
        # PDF
        self.ops.append("q")
        if lw is not None:
            self.ops.append(f"{lw:.2f} w")
        if dash:
            self.ops.append(f"[{' '.join(str(d) for d in dash)}] 0 d")
        if fill:
            fr, fg, fb = hex_to_rgb(fill)
            self.ops.append(f"{fr:.3f} {fg:.3f} {fb:.3f} rg")
        if stroke:
            sr, sg, sb = hex_to_rgb(stroke)
            self.ops.append(f"{sr:.3f} {sg:.3f} {sb:.3f} RG")
        py = self._py(y + h)
        if r <= 0:
            self.ops.append(f"{x:.2f} {py:.2f} {w:.2f} {h:.2f} re")
        else:
            rr = min(r, w / 2.0, h / 2.0)
            k = rr * 0.5523
            x0, y0, x1, y1 = x, py, x + w, py + h
            self.ops.append(f"{x0 + rr:.2f} {y0:.2f} m")
            self.ops.append(f"{x1 - rr:.2f} {y0:.2f} l")
            self.ops.append(f"{x1 - rr + k:.2f} {y0:.2f} {x1:.2f} {y0 + rr - k:.2f} {x1:.2f} {y0 + rr:.2f} c")
            self.ops.append(f"{x1:.2f} {y1 - rr:.2f} l")
            self.ops.append(f"{x1:.2f} {y1 - rr + k:.2f} {x1 - rr + k:.2f} {y1:.2f} {x1 - rr:.2f} {y1:.2f} c")
            self.ops.append(f"{x0 + rr:.2f} {y1:.2f} l")
            self.ops.append(f"{x0 + rr - k:.2f} {y1:.2f} {x0:.2f} {y1 - rr + k:.2f} {x0:.2f} {y1 - rr:.2f} c")
            self.ops.append(f"{x0:.2f} {y0 + rr:.2f} l")
            self.ops.append(f"{x0:.2f} {y0 + rr - k:.2f} {x0 + rr - k:.2f} {y0:.2f} {x0 + rr:.2f} {y0:.2f} c h")
        if fill and stroke:
            self.ops.append("B")
        elif fill:
            self.ops.append("f")
        elif stroke:
            self.ops.append("S")
        self.ops.append("Q")
        # SVG
        f_attr = fill if fill else "none"
        s_attr = stroke if stroke else "none"
        d_attr = f' stroke-dasharray="{" ".join(str(d) for d in dash)}"' if dash else ""
        r_attr = f' rx="{r:.2f}"' if r > 0 else ""
        self.svg.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}"{r_attr} '
            f'fill="{f_attr}" stroke="{s_attr}" stroke-width="{lw:.2f}"{d_attr}/>'
        )

    def circle(self, cx, cy, r, fill=None, stroke=None, lw=0.8):
        k = r * 0.5523
        py = self._py(cy)
        self.ops.append("q")
        self.ops.append(f"{lw:.2f} w")
        if fill:
            fr, fg, fb = hex_to_rgb(fill)
            self.ops.append(f"{fr:.3f} {fg:.3f} {fb:.3f} rg")
        if stroke:
            sr, sg, sb = hex_to_rgb(stroke)
            self.ops.append(f"{sr:.3f} {sg:.3f} {sb:.3f} RG")
        self.ops.append(f"{cx + r:.2f} {py:.2f} m")
        self.ops.append(f"{cx + r:.2f} {py + k:.2f} {cx + k:.2f} {py + r:.2f} {cx:.2f} {py + r:.2f} c")
        self.ops.append(f"{cx - k:.2f} {py + r:.2f} {cx - r:.2f} {py + k:.2f} {cx - r:.2f} {py:.2f} c")
        self.ops.append(f"{cx - r:.2f} {py - k:.2f} {cx - k:.2f} {py - r:.2f} {cx:.2f} {py - r:.2f} c")
        self.ops.append(f"{cx + k:.2f} {py - r:.2f} {cx + r:.2f} {py - k:.2f} {cx + r:.2f} {py:.2f} c h")
        self.ops.append("B" if (fill and stroke) else ("f" if fill else "S"))
        self.ops.append("Q")
        self.svg.append(
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" '
            f'fill="{fill or "none"}" stroke="{stroke or "none"}" stroke-width="{lw:.2f}"/>'
        )

    def line(self, pts, stroke=INK, lw=0.85, dash=None, arrow=False):
        self.ops.append("q")
        sr, sg, sb = hex_to_rgb(stroke)
        self.ops.append(f"{sr:.3f} {sg:.3f} {sb:.3f} RG {lw:.2f} w 1 J 1 j")
        if dash:
            self.ops.append(f"[{' '.join(str(d) for d in dash)}] 0 d")
        x0, y0 = pts[0]
        self.ops.append(f"{x0:.2f} {self._py(y0):.2f} m")
        for x, y in pts[1:]:
            self.ops.append(f"{x:.2f} {self._py(y):.2f} l")
        self.ops.append("S Q")
        d_attr = f' stroke-dasharray="{" ".join(str(d) for d in dash)}"' if dash else ""
        pt_s = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        self.svg.append(f'<polyline points="{pt_s}" fill="none" stroke="{stroke}" stroke-width="{lw:.2f}"{d_attr}/>')
        if arrow and len(pts) >= 2:
            (ax, ay), (bx, by) = pts[-2], pts[-1]
            ang = math.atan2(by - ay, bx - ax)
            sz = 4.2 + lw * 0.7
            p1 = (bx - sz * math.cos(ang - 0.42), by - sz * math.sin(ang - 0.42))
            p2 = (bx - sz * math.cos(ang + 0.42), by - sz * math.sin(ang + 0.42))
            self.polygon([p1, (bx, by), p2], fill=stroke, stroke=None)

    def polygon(self, pts, fill=None, stroke=None, lw=0.6):
        self.ops.append("q")
        if fill:
            fr, fg, fb = hex_to_rgb(fill)
            self.ops.append(f"{fr:.3f} {fg:.3f} {fb:.3f} rg")
        if stroke:
            sr, sg, sb = hex_to_rgb(stroke)
            self.ops.append(f"{sr:.3f} {sg:.3f} {sb:.3f} RG {lw:.2f} w")
        self.ops.append(f"{pts[0][0]:.2f} {self._py(pts[0][1]):.2f} m")
        for x, y in pts[1:]:
            self.ops.append(f"{x:.2f} {self._py(y):.2f} l")
        self.ops.append("h " + ("B" if (fill and stroke) else ("f" if fill else "S")) + " Q")
        pt_s = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        self.svg.append(
            f'<polygon points="{pt_s}" fill="{fill or "none"}" stroke="{stroke or "none"}" stroke-width="{lw:.2f}"/>'
        )

    def text(self, x, y, s, size=8.5, bold=False, italic=False, mono=False, color=INK, anchor="start"):
        font_id = "F4" if mono else ("F2" if bold else ("F3" if italic else "F1"))
        ps_txt = pdf_escape(s)
        tw = approx_text_width(ps_txt, size, bold=bold, mono=mono)
        tx = x - tw / 2.0 if anchor == "middle" else (x - tw if anchor == "end" else x)
        py = self._py(y)
        r, g, b = hex_to_rgb(color)
        self.ops.append(f"BT /{font_id} {size:.2f} Tf {r:.3f} {g:.3f} {b:.3f} rg 1 0 0 1 {tx:.2f} {py:.2f} Tm ({ps_txt}) Tj ET")
        fam = "Courier,monospace" if mono else "Helvetica,Arial,sans-serif"
        fw = "bold" if bold else "normal"
        fs = "italic" if italic else "normal"
        self.svg.append(
            f'<text x="{x:.2f}" y="{y:.2f}" font-family="{fam}" font-size="{size:.2f}" '
            f'font-weight="{fw}" font-style="{fs}" fill="{color}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    def lines(self, x, y, rows, size=8.0, step=10.5, **kw):
        for i, row in enumerate(rows):
            self.text(x, y + i * step, row, size=size, **kw)

    def save(self):
        stream = "\n".join(self.ops).encode("latin-1", errors="replace")
        objs = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
            f"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.w:.2f} {self.h:.2f}] /Resources << /Font << /F1 4 0 R /F2 5 0 R /F3 6 0 R /F4 7 0 R >> >> /Contents 8 0 R >> endobj\n".encode("ascii"),
            b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >> endobj\n",
            b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >> endobj\n",
            b"6 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >> endobj\n",
            b"7 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >> endobj\n",
            f"8 0 obj << /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream\nendobj\n",
        ]
        pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for obj in objs:
            offsets.append(len(pdf))
            pdf.extend(obj)
        xref_pos = len(pdf)
        pdf.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
        for off in offsets[1:]:
            pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        pdf.extend(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
        (ROOT / f"{self.name}.pdf").write_bytes(pdf)
        (ROOT / f"{self.name}.svg").write_text("\n".join(self.svg + ["</svg>"]), encoding="utf-8")


# -------------------------------------------------------------------------
# FIGURE 2: Quantitative Landscape of the 175-Study Corpus (2020-Nov 2026)
# -------------------------------------------------------------------------
def build_fig2_corpus():
    stats = json.loads((DATA / "corpus_stats.json").read_text(encoding="utf-8"))
    c = VectorCanvas("fig2-corpus-landscape", 540, 295)

    # Outer frame cards for 3 panels
    c.rect(4, 4, 245, 138, fill="white", stroke=GRID, lw=0.8, r=4)
    c.rect(256, 4, 280, 138, fill="white", stroke=GRID, lw=0.8, r=4)
    c.rect(4, 148, 532, 143, fill="white", stroke=GRID, lw=0.8, r=4)

    # --- Panel (a): Temporal growth by publication status (N=175) ---
    c.text(12, 19, f"(a) Publication Growth by Venue Type (N = {stats['total']})", size=8.6, bold=True, color=NAVY)
    years = ["2020", "2022", "2023", "2024", "2025", "2026"]
    x0, y_base, pw, ph = 34, 120, 200, 82
    max_v = 85
    for gv in [0, 20, 40, 60, 80]:
        gy = y_base - ph * (gv / max_v)
        c.line([(x0, gy), (x0 + pw, gy)], stroke=GRID, lw=0.5)
        c.text(x0 - 4, gy + 2.5, str(gv), size=6.8, color=MUTED, anchor="end")

    bar_w = 21
    gap = (pw - len(years) * bar_w) / (len(years) + 1)
    for i, yr in enumerate(years):
        bx = x0 + gap + i * (bar_w + gap)
        d = stats["by_year_pub"].get(yr, {})
        j, cf, pr = d.get("Journal", 0), d.get("Conference/Workshop", 0), d.get("Preprint", 0)
        tot = j + cf + pr
        cur_y = y_base
        for val, col in [(j, NAVY), (cf, TEAL), (pr, AMBER)]:
            if val > 0:
                bh = ph * (val / max_v)
                c.rect(bx, cur_y - bh, bar_w, bh, fill=col, stroke="white", lw=0.4)
                cur_y -= bh
        c.text(bx + bar_w / 2, cur_y - 3, str(tot), size=7.2, bold=True, color=INK, anchor="middle")
        c.text(bx + bar_w / 2, y_base + 10, yr + ("*" if yr == "2026" else ""), size=7.0, color=INK, anchor="middle")

    # Legend inside panel (a)
    lx, ly = 40, 34
    for col, lbl in [(NAVY, f"Journal ({stats['by_pub_status']['Journal']})"),
                     (TEAL, f"Conf./Wksp ({stats['by_pub_status']['Conference/Workshop']})"),
                     (AMBER, f"Preprint ({stats['by_pub_status']['Preprint']})")]:
        c.rect(lx, ly - 5, 7, 6, fill=col)
        c.text(lx + 10, ly, lbl, size=6.6, color=INK)
        ly += 10.5
    c.text(12, 138, "*2026 covers publications through Nov 21, 2026.", size=6.1, italic=True, color=MUTED)

    # --- Panel (b): Community & Study Role Breakdown (N=175) ---
    c.text(264, 19, f"(b) Cross-Community & Study-Role Composition (N = {stats['total']})", size=8.6, bold=True, color=NAVY)
    c.text(264, 34, "Research Community", size=7.3, bold=True, color=MUTED)
    comm_order = [("SE", "Software Engineering", NAVY), ("AI/ML/NLP", "AI / ML / NLP", VIOLET), ("Security", "Systems & Security", CORAL)]
    cy = 43
    for key, lbl, col in comm_order:
        val = stats["by_community"][key]
        pct = 100.0 * val / stats["total"]
        bw = 135 * (val / 135.0)
        c.text(264, cy + 7, lbl, size=7.1, color=INK)
        c.rect(352, cy, bw, 9.5, fill=col, r=1.5)
        c.text(355 + bw, cy + 7, f"{val} ({pct:.1f}%)", size=6.9, bold=True, color=INK)
        cy += 13.5

    c.line([(264, 86), (528, 86)], stroke=GRID, lw=0.6)
    c.text(264, 97, "Primary Study Role", size=7.3, bold=True, color=MUTED)
    roles = [
        ("Method/System", "Method / System", TEAL),
        ("Benchmark/Dataset", "Benchmark / Dataset", NAVY),
        ("Empirical/Replication", "Empirical / Replication", VIOLET),
        ("Industrial Experience", "Industrial Experience", AMBER),
        ("Survey/Roadmap", "Prior Survey / Roadmap", SLATE),
    ]
    # Compact horizontal stacked bar + labeled legend chips
    rx, ry, rw = 264, 104, 264
    cur_x = rx
    for key, lbl, col in roles:
        val = stats["by_role"][key]
        seg = rw * (val / stats["total"])
        c.rect(cur_x, ry, seg, 13, fill=col, stroke="white", lw=0.5)
        if seg > 18:
            c.text(cur_x + seg / 2, ry + 9.2, str(val), size=7.0, bold=True, color="#FFFFFF", anchor="middle")
        cur_x += seg
    # Two-row legend under stacked bar
    leg_pos = [(264, 127), (355, 127), (446, 127), (264, 137), (376, 137)]
    for (key, lbl, col), (px, py) in zip(roles, leg_pos):
        val = stats["by_role"][key]
        c.rect(px, py - 5, 6, 5.5, fill=col)
        c.text(px + 8.5, py, f"{lbl} ({val})", size=6.4, color=INK)

    # --- Panel (c): Primary Settings x Oracle Provenance (166 primary studies) ---
    c.text(12, 162, "(c) Primary Testing Settings vs. Oracle Provenance (166 Primary Studies)", size=8.6, bold=True, color=NAVY)
    oracle_cols = [
        ("Impl/Regression", "Impl / Reg.", NAVY),
        ("Spec/Multi-Impl", "Spec / Multi-Impl", TEAL),
        ("Differential/F2P", "Diff. / F2P", CORAL),
        ("Reference/Gold-Pool", "Ref. / Gold Pool", VIOLET),
        ("Property/MR", "Property / MR", "#2E8B57"),
        ("Crash/Sanitizer", "Crash / Sanit.", AMBER),
        ("Candidate-Consensus", "Consensus", "#8E6C88"),
        ("Human-Interactive", "Human", SLATE),
    ]
    # Compact legend top-right of panel (c)
    lx = 12
    for key, lbl, col in oracle_cols:
        cnt = stats["by_oracle_src"].get(key, 0)
        tag = f"{lbl} ({cnt})"
        c.rect(lx, 168, 6.5, 6, fill=col)
        c.text(lx + 8.5, 173.5, tag, size=6.2, color=INK)
        lx += approx_text_width(tag, 6.2) + 14.5

    settings_sorted = sorted(stats["by_setting"].items(), key=lambda kv: -kv[1])
    # Two-column horizontal stacked bar layout (5 left, 5 right) for crisp readability
    max_s = 52
    for idx, (st, tot) in enumerate(settings_sorted):
        col_i = 0 if idx < 5 else 1
        row_i = idx if idx < 5 else idx - 5
        base_x = 12 + col_i * 265
        bar_x = base_x + 116
        bar_max = 122
        y = 186 + row_i * 20
        c.text(bar_x - 5, y + 8.5, st, size=7.0, color=INK, anchor="end")
        # Track background
        c.rect(bar_x, y + 1, bar_max, 11, fill=BG_SOFT, stroke=GRID, lw=0.4)
        od = stats["setting_x_oracle"][st]
        cx = bar_x
        for okey, _, ocol in oracle_cols:
            v = od.get(okey, 0)
            if v > 0:
                seg = bar_max * (v / max_s)
                c.rect(cx, y + 1, seg, 11, fill=ocol, stroke="white", lw=0.35)
                cx += seg
        c.text(cx + 3.5, y + 8.8, str(tot), size=7.1, bold=True, color=INK)

    c.text(12, 287, "Structural asymmetry: 95/166 (57.2%) primary studies anchor expected behavior in an existing implementation, vs. 15/166 (9.0%) in independent specifications.", size=6.4, italic=True, color=CORAL)
    c.save()


# -------------------------------------------------------------------------
# FIGURE 3: Inference-Time Adaptation vs. Cross-Task Parameter Learning
# -------------------------------------------------------------------------
def build_fig3_adaptation_learning():
    c = VectorCanvas("fig3-adaptation-vs-learning", 540, 296)

    # Top Lane (a): Inference-Time Artifact Adaptation
    c.rect(4, 6, 368, 134, fill=ICE, stroke=NAVY, lw=0.9, r=4)
    c.text(12, 20, "(a) Inference-Time Artifact Adaptation", size=8.3, bold=True, color=NAVY)
    c.text(12, 30, "Frozen model parameters (theta); evolving test artifact T_0 -> T_k", size=6.6, italic=True, color=MUTED)

    # Boxes in lane (a) — generous padding, zero text clipping
    c.rect(12, 38, 78, 48, fill="white", stroke=NAVY, lw=0.75, r=3)
    c.text(51, 50, "Gen. Context", size=7.1, bold=True, color=NAVY, anchor="middle")
    c.text(51, 60.5, "I_gen (per task)", size=6.0, mono=True, color=MUTED, anchor="middle")
    c.lines(51, 71, ["Spec / Focal code", "PR diff / Issue"], size=6.2, step=8.5, color=INK, anchor="middle")

    c.rect(103, 38, 86, 48, fill="white", stroke=TEAL, lw=0.85, r=3)
    c.text(146, 50, "Frozen Generator", size=7.1, bold=True, color=TEAL, anchor="middle")
    c.text(146, 60.5, "LLM / Agent (theta)", size=5.9, mono=True, color=TEAL, anchor="middle")
    c.lines(146, 71, ["Prompt / Analysis", "Tool orchestration"], size=6.2, step=8.5, color=INK, anchor="middle")

    c.rect(202, 38, 70, 48, fill="white", stroke=NAVY, lw=0.75, r=3)
    c.text(237, 50, "Candidate Test", size=7.1, bold=True, color=NAVY, anchor="middle")
    c.text(237, 60.5, "T_k", size=6.8, bold=True, mono=True, color=INK, anchor="middle")
    c.lines(237, 71, ["Setup + Input", "+ Oracle / Script"], size=6.2, step=8.5, color=INK, anchor="middle")

    c.rect(285, 38, 79, 48, fill=CREAM, stroke=AMBER, lw=0.85, r=3)
    c.text(324.5, 50, "In-Loop Filter", size=7.1, bold=True, color=AMBER, anchor="middle")
    c.text(324.5, 60.5, "I_fb signals", size=6.1, mono=True, color=AMBER, anchor="middle")
    c.lines(324.5, 71, ["Compile, Cov, Mut,", "SUT / Adv. Agent"], size=6.1, step=8.5, color=INK, anchor="middle")

    c.line([(90, 62), (103, 62)], stroke=NAVY, arrow=True)
    c.line([(189, 62), (202, 62)], stroke=TEAL, arrow=True)
    c.line([(272, 62), (285, 62)], stroke=NAVY, arrow=True)
    # Feedback loop back to Generator — label sits cleanly BELOW dashed segment
    c.line([(324.5, 86), (324.5, 100), (146, 100), (146, 86)], stroke=AMBER, lw=0.95, dash=[3, 2], arrow=True)
    c.text(235, 111, "Local revision: CoverUp, MuTAP, AdverTest, ReProAgent, CoHarden", size=6.3, bold=True, color=AMBER, anchor="middle")
    c.lines(12, 124, [
        "Claim supported: stronger test on current target under I_fb; risks Self-Repair Trap",
        "or Bug Solidification whenever I_fb treats an unverified SUT as ground truth.",
    ], size=6.1, step=8.5, italic=True, color=INK)

    # Bottom Lane (b): Cross-Task Parameter Learning
    c.rect(4, 148, 368, 142, fill=LAVENDER, stroke=VIOLET, lw=0.9, r=4)
    c.text(12, 162, "(b) Cross-Task Parameter Learning", size=8.3, bold=True, color=VIOLET)
    c.text(12, 172, "Weights updated theta -> theta' across tasks; frozen before held-out evaluation", size=6.6, italic=True, color=MUTED)

    c.rect(12, 180, 96, 52, fill="white", stroke=VIOLET, lw=0.75, r=3)
    c.text(60, 193, "Training Supervision", size=7.1, bold=True, color=VIOLET, anchor="middle")
    c.text(60, 203.5, "I_train (offline)", size=6.0, mono=True, color=MUTED, anchor="middle")
    c.lines(60, 214, ["Ref. code / Gold tests,", "CoT traces, FuzzAug"], size=6.1, step=8.5, color=INK, anchor="middle")

    c.rect(123, 180, 114, 52, fill="white", stroke=VIOLET, lw=0.85, r=3)
    c.text(180, 193, "Policy Optimization", size=7.1, bold=True, color=VIOLET, anchor="middle")
    c.text(180, 203.5, "SFT / RL / Self-Play", size=6.0, mono=True, color=VIOLET, anchor="middle")
    c.lines(180, 214, ["PyTester, RLSQM, CURE,", "UTRL, ATGen, TCS, Sol-Ver"], size=6.1, step=8.5, color=INK, anchor="middle")

    c.rect(252, 180, 112, 52, fill=MINT, stroke=TEAL, lw=0.9, r=3)
    c.text(308, 193, "Frozen Trained Tester", size=7.1, bold=True, color=TEAL, anchor="middle")
    c.text(308, 203.5, "theta' (infer I_gen)", size=6.0, mono=True, color=TEAL, anchor="middle")
    c.lines(308, 214, ["May see spec-only at test", "despite ref. supervision"], size=6.1, step=8.5, color=INK, anchor="middle")

    c.line([(108, 206), (123, 206)], stroke=VIOLET, arrow=True)
    c.line([(237, 206), (252, 206)], stroke=VIOLET, arrow=True)
    # Curriculum loop inside training
    c.line([(208, 232), (208, 246), (152, 246), (152, 232)], stroke=VIOLET, lw=0.9, dash=[3, 2], arrow=True)
    c.text(180, 256, "Co-evolving coder / adversary", size=6.2, bold=True, color=VIOLET, anchor="middle")
    c.lines(12, 271, [
        "Claim supported: generalizable testing skill ONLY when frozen theta' transfers to",
        "unseen tasks, distinct opponent model families, and held-out fault pools.",
    ], size=6.1, step=8.5, italic=True, color=INK)

    # Dedicated white gutter (x=372..414) with vertical firewall at x=393
    c.line([(393, 6), (393, 290)], stroke=CORAL, lw=1.25, dash=[4, 3])
    c.rect(380, 118, 26, 46, fill="white", stroke=CORAL, lw=0.8, r=3)
    c.text(393, 130, "No", size=6.5, bold=True, color=CORAL, anchor="middle")
    c.text(393, 144, "X", size=9.0, bold=True, color=CORAL, anchor="middle")
    c.text(393, 157, "Leak", size=6.2, bold=True, color=CORAL, anchor="middle")

    # Right-hand Independent Evaluation Panel (x=414..536)
    c.rect(414, 6, 122, 284, fill=PEACH, stroke=CORAL, lw=1.0, r=4)
    c.text(475, 20, "Held-Out Evaluation", size=8.2, bold=True, color=CORAL, anchor="middle")
    c.text(475, 31, "I_eval (Zero Feedback)", size=6.4, bold=True, mono=True, color=CORAL, anchor="middle")

    eval_cards = [
        ("1. Unseen Tasks & Repos", ["Post-cutoff commits", "Multi-file / multi-lang", "(TestEvo, XRepoTest)"]),
        ("2. Legal Impl. Pool P+", ["Measure RejectLegal(T)", "Alternative valid impls", "(TestPrism)"]),
        ("3. Held-Out Faults P-", ["Measure DetectFault(T)", "Real bugs / unseen mut.", "(TestExplora, Defects4J)"]),
        ("4. Benchmark Provenance", ["Separate I_bench vs I_gen", "(diff-derived specs vs.", "native requirements)"]),
        ("5. Downstream vs. Oracle", ["Separate Best-of-N gain", "from per-test validity", "(CURE, CodeRM)"]),
    ]
    ey = 41
    for title, sub in eval_cards:
        c.rect(421, ey, 108, 44, fill="white", stroke=CORAL, lw=0.65, r=3)
        c.text(426, ey + 11.5, title, size=6.7, bold=True, color=CORAL)
        c.lines(426, ey + 22, sub, size=6.0, step=8.5, color=INK)
        ey += 49

    # Arrows crossing barrier cleanly into outer left border of Held-Out Evaluation (x=414)
    c.line([(364, 62), (414, 62)], stroke=CORAL, lw=1.15, arrow=True)
    c.line([(364, 206), (414, 206)], stroke=CORAL, lw=1.15, arrow=True)
    c.save()


# -------------------------------------------------------------------------
# FIGURE 4: The Artifact-Evidence Chasm (Paired Within-Study Measurements)
# -------------------------------------------------------------------------
def build_fig4_empirical_gap():
    c = VectorCanvas("fig4-artifact-evidence-gap", 540, 286)
    c.rect(4, 4, 532, 224, fill="white", stroke=GRID, lw=0.8, r=4)
    c.text(12, 20, "Empirical Artifact-vs.-Evidence Gap (Strictly Within-Study Paired Measurements; Not Cross-Study Pooled)", size=8.4, bold=True, color=NAVY)

    # Legend
    c.rect(12, 27, 8, 6.5, fill=TEAL)
    c.text(23, 33, "Surface / Operational Signal (Valid, Pass, Builds, Single-Ref, Accepted)", size=6.7, color=INK)
    c.rect(284, 27, 8, 6.5, fill=CORAL)
    c.text(295, 33, "Stricter Behavioral / Value Signal (Mut. Kill, Joint Multi-Impl, Cov. Gain, Privacy)", size=6.7, color=INK)

    studies = [
        (
            "TestSuiteBench (2026)",
            "165 apps; spec-only; Claude Opus 5",
            "Ref. Validity: 96.1%", 96.1,
            "Req. Mutation Score: 55.5%", 55.5,
            "-40.6 pp"
        ),
        (
            "Req2Test-Bench (2026)",
            "8 repos, 5 langs; target-hidden BDD",
            "Pass@1: 82.8%", 82.8,
            "KillComplete@1: 33.8%", 33.8,
            "-49.0 pp*"
        ),
        (
            "TestPrism (2026)",
            "300 tasks, 3,000 impls; Claude Fable 5.1",
            "Single-Ref F2P: 59.7%", 59.67,
            "Multi-Impl Joint: 28.0%", 28.0,
            "-31.7 pp"
        ),
        (
            "TestGen-LLM (Meta, 2024)",
            "86 Kotlin classes; regression funnel",
            "Builds: 75.0% (Passes: 57.0%)", 75.0,
            "Adds Coverage: 25.0%", 25.0,
            "-50.0 pp"
        ),
        (
            "Meta ACH (2025)",
            "571 privacy-hardening tests reviewed",
            "Engineer Accepted: 73.0%", 73.0,
            "Judged Privacy-Relevant: 36.0%", 36.0,
            "-37.0 pp"
        ),
    ]

    x_bar = 178
    w_bar = 290
    # X-axis grid
    for pct in [0, 20, 40, 60, 80, 100]:
        gx = x_bar + w_bar * (pct / 100.0)
        c.line([(gx, 42), (gx, 208)], stroke=GRID, lw=0.5)
        c.text(gx, 218, f"{pct}%", size=6.6, color=MUTED, anchor="middle")

    y = 48
    for name, scope, l_hi, v_hi, l_lo, v_lo, gap in studies:
        # Row separator
        c.rect(10, y - 3, 520, 30, fill=BG_SOFT if (studies.index((name, scope, l_hi, v_hi, l_lo, v_lo, gap)) % 2 == 0) else "white", stroke=None)
        c.text(14, y + 9, name, size=7.5, bold=True, color=INK)
        c.text(14, y + 20, scope, size=6.3, color=MUTED)

        # Top bar (operational / lenient)
        bh_hi = w_bar * (v_hi / 100.0)
        c.rect(x_bar, y + 1, bh_hi, 10, fill=TEAL, r=1.5)
        # Put label cleanly inside or right
        if bh_hi > 118:
            c.text(x_bar + bh_hi - 4, y + 8.5, l_hi, size=6.4, bold=True, color="#FFFFFF", anchor="end")
        else:
            c.text(x_bar + bh_hi + 4, y + 8.5, l_hi, size=6.4, bold=True, color=TEAL)

        # Bottom bar (strict behavioral)
        bh_lo = w_bar * (v_lo / 100.0)
        c.rect(x_bar, y + 13, bh_lo, 10, fill=CORAL, r=1.5)
        if bh_lo > 105:
            c.text(x_bar + bh_lo - 4, y + 20.5, l_lo, size=6.4, bold=True, color="#FFFFFF", anchor="end")
        else:
            c.text(x_bar + bh_lo + 4, y + 20.5, l_lo, size=6.4, bold=True, color=CORAL)

        # Gap badge on right
        c.rect(477, y + 4, 48, 16, fill=PEACH, stroke=CORAL, lw=0.6, r=3)
        c.text(501, y + 14.5, gap, size=6.9, bold=True, color=CORAL, anchor="middle")
        y += 32

    c.text(12, 224, "*Req2Test-Bench Pass@1 excludes infra failures from its denominator, whereas KillComplete@1 uses all planned instances; both are reported verbatim.", size=5.9, italic=True, color=MUTED)

    # Bottom Callout Strip: Two Corroborating Empirical Laws
    c.rect(4, 233, 263, 49, fill=LAVENDER, stroke=VIOLET, lw=0.8, r=4)
    c.text(12, 246, "Proxy Metric Aggregation Paradox (Zhao et al., ISSTA 2026)", size=7.3, bold=True, color=VIOLET)
    c.lines(12, 257, [
        "Defects4J v3 (318 methods, 11 models, fixed-code regression):",
        "Model-mean branch cov vs. fault detection: r = 0.861 (Kendall 0.761)",
        "Within-model candidate ranking: r < 0.20; weakens on buggy code.",
    ], size=6.3, step=9.5, color=INK)

    c.rect(273, 233, 263, 49, fill=CREAM, stroke=AMBER, lw=0.8, r=4)
    c.text(281, 246, "Bug Solidification & Cost Dispersion (2026 Studies)", size=7.3, bold=True, color=AMBER)
    c.lines(281, 257, [
        "Regression Risk (145 SciPy/Qiskit/pandas PRs): 8.4%-16.9% of",
        "mutant-test pairs pass buggy mutant & reject original clean code.",
        "Cost span: $0.14/issue (ReProAgent) to $10.56/app (TestSuiteBench).",
    ], size=6.3, step=9.5, color=INK)
    c.save()


# -------------------------------------------------------------------------
# FIGURE 5: Five Recurring Empirical Failure Modes in LLM-Generated Tests
# -------------------------------------------------------------------------
def build_fig5_failure_modes():
    c = VectorCanvas("fig5-failure-modes", 540, 236)
    c.text(6, 15, "Anatomy of Five Recurring Empirical Failure Modes Where Surface Passing Masks Semantic Failure", size=8.6, bold=True, color=NAVY)

    modes = [
        (
            "1. Bypassed Target",
            NAVY, ICE,
            "Req2Test-Bench (2026)",
            ["Test fabricates object in", "memory instead of invoking", "fixture/loader under test."],
            "PASS (green build)",
            "Kills only 10/110 ref.",
            "mutants (python-docx).",
            "Check target call rate",
            "& mutation kill set."
        ),
        (
            "2. Over-Strict Oracle",
            VIOLET, LAVENDER,
            "TestPrism & DB Flakes",
            ["Asserts unspecified tie-", "break order or internal", "formatting of one impl."],
            "PASS on single ref.",
            "Rejects valid impls;",
            "72/115 DB flakes.",
            "Test on P+ pool &",
            "property assertions."
        ),
        (
            "3. Bug Solidification",
            CORAL, PEACH,
            "Charoosaei & Zhao (2026)",
            ["Conditioned on buggy", "code/diff, LLM encodes", "buggy output as expected."],
            "PASS on buggy SUT",
            "8.4%-16.9% pairs lock",
            "in mutants, fail fix.",
            "Separate spec oracle",
            "from SUT execution."
        ),
        (
            "4. Unfaithful Mock",
            AMBER, CREAM,
            "MockBench (2026)",
            ["Stubs/mocks return", "fabricated values violating", "collaborator contract."],
            "High executability",
            "Misses real cross-",
            "component bugs.",
            "Verify mock fidelity",
            "& integration traces."
        ),
        (
            "5. Self-Repair Trap",
            TEAL, MINT,
            "DCAware & CoHarden",
            ["Pass-driven repair loop", "weakens assertions until", "candidate passes SUT."],
            "Rising pass rate",
            "Lax tests admit wrong",
            "patches (silent drop).",
            "Separate setup repair",
            "from oracle revision."
        ),
    ]

    cw = 102
    gap = 6
    x = 3
    for title, col, bg, cite, mech, surf, impact1, impact2, rem1, rem2 in modes:
        c.rect(x, 24, cw, 206, fill="white", stroke=col, lw=0.9, r=4)
        # Header band
        c.rect(x, 24, cw, 28, fill=col, stroke=col, lw=0.5, r=3)
        c.text(x + cw / 2, 36, title, size=7.3, bold=True, color="#FFFFFF", anchor="middle")
        c.text(x + cw / 2, 47, cite, size=5.9, color="#F0F4F8", anchor="middle")

        # Mechanism box
        c.text(x + 5, 63, "Mechanism", size=6.5, bold=True, color=col)
        c.lines(x + 5, 73, mech, size=6.2, step=8.8, color=INK)

        # Deceptive Green box
        c.rect(x + 4, 101, cw - 8, 22, fill=MINT, stroke=TEAL, lw=0.5, r=2.5)
        c.text(x + 8, 110, "Surface Signal:", size=5.8, bold=True, color=TEAL)
        c.text(x + 8, 119, surf, size=6.2, bold=True, color=INK)

        # True Failure box
        c.rect(x + 4, 128, cw - 8, 42, fill=PEACH, stroke=CORAL, lw=0.5, r=2.5)
        c.text(x + 8, 138, "Semantic Failure:", size=5.8, bold=True, color=CORAL)
        c.text(x + 8, 148, impact1, size=6.2, color=INK)
        c.text(x + 8, 158, impact2, size=6.2, color=INK)

        # Remedy box
        c.rect(x + 4, 176, cw - 8, 48, fill=bg, stroke=col, lw=0.5, r=2.5)
        c.text(x + 8, 187, "Diagnostic Counter:", size=5.9, bold=True, color=col)
        c.text(x + 8, 198, rem1, size=6.2, color=INK)
        c.text(x + 8, 208, rem2, size=6.2, color=INK)

        x += cw + gap

    c.save()


if __name__ == "__main__":
    build_fig2_corpus()
    build_fig3_adaptation_learning()
    build_fig4_empirical_gap()
    build_fig5_failure_modes()
    print("Generated fig2..fig5 PDF + SVG successfully.")

"""
Method figure: how HPO phenotypes are linked to Uberon / CL terms.

    A  Direct links: the Uberon terms inside an HPO logical definition
    B  Propagation: climbing the HPO hierarchy from a phenotype without a direct
       link to the nearest ancestor whose linked term is named in its label
    C  Coverage: HPO terms linked directly, and after adding the propagated
       links kept in the review

Panels A and B use real HPO 2026-09-01 content (written out below). Panel C is
computed from the reviewed propagation tables, read by default from the
published mappings repository (P2GX/hpo-uberon-cl-mappings).

Usage:
    cd scripts
    python make_method_figure.py                 # tables from GitHub
    python make_method_figure.py --uberon <csv> --cl <csv>   # local tables
Writes figures/method_figure.pdf, .svg and .png (change with --out).
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

# Reviewed propagation tables behind the published mappings (HPO 2026-09-01 run)
DATA = ("https://raw.githubusercontent.com/P2GX/hpo-uberon-cl-mappings/main/data/outputs/"
        "ancestor_propagation/2026-10-05_180704/claude_reviews/")
DEFAULT_UBERON = DATA + "hpo_to_uberon_with_propagation_reviewed.csv"
DEFAULT_CL = DATA + "hpo_to_cl_with_propagation_reviewed.csv"
DEFAULT_OUT = Path(__file__).resolve().parent.parent / "figures" / "method_figure"

# ------------------------------- style ---------------------------------------
TEXT, MUTED, FAINT, LINE = "#191919", "#666666", "#b0b0b0", "#9c9c9c"
UBERON, UBERON_FILL = "#3a6ea5", "#e4ecf5"     # Uberon / CL terms (always this blue)
DIRECT = "#6aa89a"                              # direct links (bar in C)
PROPAGATED = "#e39a62"                          # propagation (bar in C)
QUERY_FILL, QUERY_TEXT = "#ebe8f3", "#5a5482"   # the query term and its result (panel B)
OK, REJECT = "#008a17", "#ec4647"
CARD_FILL = "#f7f7f5"

SHOW_TITLES = False      # panel titles off: the caption names the panels

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7,
                     "svg.fonttype": "none", "pdf.fonttype": 42})


def heading(ax, letter, title=None, color=TEXT):
    """Panel letter; the title is drawn only when SHOW_TITLES is True."""
    ax.text(0.0, 1.0, letter, ha="left", va="top", fontsize=11, fontweight="bold",
            color=color, transform=ax.transAxes)
    if SHOW_TITLES and title:
        ax.text(0.075, 0.995, title, ha="left", va="top", fontsize=8.5, fontweight="bold",
                color=TEXT, transform=ax.transAxes)


def rounded(ax, x0, y0, w, h, fc, ec, lw=1.0, ls="-", r=0.012):
    ax.add_patch(FancyBboxPatch((x0, y0), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, ls=ls, transform=ax.transAxes))


# ------------------------------ panel A --------------------------------------
# The equivalent-class axiom of HP:0003380 (HPO 2026-09-01), one line per row,
# each row a list of (text, kind) runs. kind: kw | rel | pato | uberon | plain
DEFINITION = [
    [("has part", "rel"), (" some", "kw"), (" (", "plain")],
    [("    decreased amount", "pato")],
    [("    and", "kw"), (" has modifier", "rel"), (" some", "kw"), (" abnormal", "pato")],
    [("    and", "kw"), (" characteristic of", "rel"), (" some", "kw"), (" (", "plain")],
    [("        ", "plain"), ("myelinated nerve fiber", "uberon")],
    [("        and", "kw"), (" part of", "rel"), (" some", "kw"), (" ", "plain"),
     ("nerve", "uberon"), ("))", "plain")],
]
RUN_STYLE = {
    "kw": dict(color="#555555", fontweight="bold"),
    "rel": dict(color=TEXT, style="italic"),
    "pato": dict(color=FAINT),
    "uberon": dict(color=UBERON, fontweight="bold"),
    "plain": dict(color=TEXT),
}


def draw_runs(ax, x, y, runs, fontsize):
    """Write a line made of differently styled runs, left to right. Uberon terms
    get a light highlight behind them."""
    renderer = ax.figure.canvas.get_renderer()
    inv = ax.transAxes.inverted()
    for text, kind in runs:
        style = dict(RUN_STYLE[kind])
        if kind == "uberon":
            style["bbox"] = dict(boxstyle="round,pad=0.18", fc=UBERON_FILL, ec="none")
        t = ax.text(x, y, text, ha="left", va="center", fontsize=fontsize,
                    family="DejaVu Sans Mono", transform=ax.transAxes, **style)
        bb = t.get_window_extent(renderer=renderer)
        x = inv.transform((bb.x1, bb.y0))[0] if kind != "uberon" else \
            inv.transform((bb.x1, bb.y0))[0]
    return x


def draw_direct(ax):
    ax.axis("off")
    heading(ax, "A", "Direct links: read from the HPO definition")

    # definition card
    rounded(ax, 0.0, 0.33, 1.0, 0.57, CARD_FILL, "#dcdcd8", lw=0.8)
    ax.text(0.03, 0.865, "HP:0003380", ha="left", va="center", fontsize=6.5, color=MUTED,
            transform=ax.transAxes)
    ax.text(0.03, 0.80, "Decreased number of peripheral\nmyelinated nerve fibers",
            ha="left", va="center", fontsize=7, fontweight="bold", color=TEXT,
            transform=ax.transAxes)
    ax.text(0.03, 0.735, "Equivalent to", ha="left", va="center", fontsize=6.5,
            color=MUTED, transform=ax.transAxes)
    y = 0.685
    for runs in DEFINITION:
        draw_runs(ax, 0.05, y, runs, fontsize=7)
        y -= 0.056

    # what is extracted
    ax.annotate("", xy=(0.5, 0.20), xytext=(0.5, 0.31), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color=LINE, lw=1.0, mutation_scale=9))
    ax.text(0.53, 0.255, "every Uberon / CL term in the definition", ha="left", va="center",
            fontsize=6.3, color=MUTED, transform=ax.transAxes)
    for x, term, cid in ((0.03, "myelinated nerve fiber", "UBERON:0006135"),
                         (0.53, "nerve", "UBERON:0001021")):
        rounded(ax, x, 0.07, 0.44, 0.10, UBERON_FILL, "none", lw=0)
        ax.text(x + 0.22, 0.135, term, ha="center", va="center", fontsize=7,
                family="DejaVu Sans Mono", fontweight="bold", color=UBERON,
                transform=ax.transAxes)
        ax.text(x + 0.22, 0.098, cid, ha="center", va="center", fontsize=6.3,
                color=MUTED, transform=ax.transAxes)
    ax.text(0.0, 0.0, "Grey terms (PATO qualities) are not extracted. Named terms are end\n"
            "points: their own axioms in Uberon or CL are not followed.", ha="left",
            va="bottom", fontsize=6, color=MUTED, transform=ax.transAxes)


def text_width(ax, text, **kw):
    """Width of a text in axes fraction."""
    t = ax.text(0, 0, text, transform=ax.transAxes, **kw)
    bb = t.get_window_extent(renderer=ax.figure.canvas.get_renderer())
    t.remove()
    inv = ax.transAxes.inverted()
    return inv.transform((bb.x1, 0))[0] - inv.transform((bb.x0, 0))[0]


# ------------------------------ panel B --------------------------------------
# The HPO hierarchy above HP:0000199 Tongue nodules (HPO 2026-09-01), shown as
# an indented tree like an ontology browser. Each row: (depth, label, linked Uberon term or None, role, climb)
# role: path (climbed, link accepted) | checked (climbed, link rejected) |
#       climbed (climbed, no link) | above (not reached) | sibling | query | repeat
TREE = [
    (0, "Phenotypic abnormality", None, "above", None),
    (1, "Abnormality of head or neck", "craniocervical region", "above", None),
    (2, "Abnormality of the head", "head", "above", None),
    (3, "Abnormality of the face", "face", "above", None),
    (4, "Abnormality of the mouth", "mouth", "above", None),
    (5, "Abnormality of the tongue", "tongue", "path", 2),
    (6, "Abnormal tongue morphology", None, "climbed", 1),
    (7, "Macroglossia", "tongue", "sibling", None),
    (7, "Tongue nodules", None, "query", 0),
    (7, "Lobulated tongue", None, "sibling", None),
]
ROW_TOP, ROW_STEP, INDENT, X0 = 0.885, 0.066, 0.027, 0.015
LINK_X = 0.69                  # column with each term's own Uberon link


def draw_propagation(ax):
    ax.axis("off")
    heading(ax, "B", "Propagation: climbing the HPO hierarchy")
    ys = [ROW_TOP - i * ROW_STEP for i in range(len(TREE))]

    # column headers
    ax.text(X0, ROW_TOP + 0.045, "HPO hierarchy", ha="left", va="center", fontsize=6.3,
            color=MUTED, fontweight="bold", transform=ax.transAxes)
    ax.text(LINK_X, ROW_TOP + 0.045, "own Uberon link", ha="left", va="center", fontsize=6.3,
            color=MUTED, fontweight="bold", transform=ax.transAxes)
    ax.plot([0, 1], [ROW_TOP + 0.025] * 2, color="#e2e2e2", lw=0.8, transform=ax.transAxes)

    # highlight the query row and the climbed rows
    for (depth, label, link, role, climb), y in zip(TREE, ys):
        if role in ("query", "path", "climbed", "checked"):
            fc = QUERY_FILL if role == "query" else "#f4f4f2"
            ax.add_patch(FancyBboxPatch((0.0, y - ROW_STEP / 2 + 0.004), 1.0, ROW_STEP - 0.008,
                                        boxstyle="round,pad=0,rounding_size=0.008", fc=fc,
                                        ec="none", transform=ax.transAxes, zorder=0))

    # tree guide lines: from each parent down to its last child
    for i, (depth, *_rest) in enumerate(TREE):
        last = None
        for j in range(i + 1, len(TREE)):
            if TREE[j][0] <= depth:
                break
            if TREE[j][0] == depth + 1:
                last = j
        if last is None:
            continue
        gx = X0 + depth * INDENT + 0.008
        ax.plot([gx, gx], [ys[i] - 0.018, ys[last]], color="#d4d4d4", lw=0.8,
                transform=ax.transAxes)
        for j in range(i + 1, last + 1):
            if TREE[j][0] == depth + 1:
                ax.plot([gx, gx + INDENT - 0.012], [ys[j], ys[j]], color="#d4d4d4", lw=0.8,
                        transform=ax.transAxes)

    for (depth, label, link, role, climb), y in zip(TREE, ys):
        x = X0 + depth * INDENT + 0.035
        faded = role in ("above", "sibling", "repeat")
        has_children = role not in ("sibling", "query", "repeat")
        if has_children:
            ax.text(x - 0.022, y, "▾", ha="center", va="center", fontsize=6,
                    color=FAINT if faded else TEXT, transform=ax.transAxes)
        text = label + ("  (also above)" if role == "repeat" else "")
        ax.text(x, y, text, ha="left", va="center", fontsize=6.3,
                fontweight="bold" if role in ("query", "path") else "normal",
                style="italic" if role == "repeat" else "normal",
                color=FAINT if faded else TEXT, transform=ax.transAxes)

        # own link column
        if link:
            ax.text(LINK_X, y, link, ha="left", va="center", fontsize=6.3,
                    fontweight="bold" if not faded else "normal",
                    color=UBERON if not faded else "#a9bdd6", transform=ax.transAxes)
        elif role in ("climbed", "query"):
            ax.text(LINK_X, y, "none", ha="left", va="center", fontsize=6.3, color=MUTED,
                    transform=ax.transAxes)

        # levels climbed + verdict, right-hand column
        if climb:
            ax.text(0.905, y, str(climb), ha="center", va="center", fontsize=6,
                    fontweight="bold", color="white", transform=ax.transAxes,
                    bbox=dict(boxstyle="circle,pad=0.22", fc=TEXT, ec="none"))
        if role in ("path", "checked"):
            ok = role == "path"
            ax.text(0.965, y, "✓" if ok else "✗", ha="center", va="center",
                    fontsize=7, fontweight="bold", color="white", transform=ax.transAxes,
                    bbox=dict(boxstyle="circle,pad=0.15", fc=OK if ok else REJECT, ec="none"))
        if role == "query":
            ax.text(0.935, y, "query", ha="center", va="center", fontsize=6,
                    fontweight="bold", color=QUERY_TEXT, transform=ax.transAxes)

    # result
    y = ys[-1] - 0.10
    label = "Tongue nodules → tongue (propagated, 2 levels up)"
    w = text_width(ax, label, fontsize=6.5, fontweight="bold") + 0.05
    rounded(ax, 0.5 - w / 2, y - 0.022, w, 0.044, QUERY_FILL, "none", lw=0, r=0.01)
    ax.text(0.5, y, label, ha="center", va="center", fontsize=6.5, fontweight="bold",
            color=TEXT, transform=ax.transAxes)

    # key
    ax.text(0.0, y - 0.07, "① ②  levels climbed up from the query (shaded rows)\n"
            "✓  linked term is named in \u201cTongue nodules\u201d\n"
            "The climb stops at the first level with a match; grey terms are not reached.",
            ha="left", va="top", fontsize=5.8, color=MUTED, transform=ax.transAxes,
            linespacing=1.5)


# ------------------------------ panel C --------------------------------------
def coverage(path):
    d = pd.read_csv(path)
    direct = set(d.loc[d.Link_Type == "direct", "HPO_IRI"])
    kept = set(d.loc[(d.Link_Type == "propagated") & (d.Review_Verdict == "ok"), "HPO_IRI"])
    return len(direct), len(kept - direct)


def draw_coverage(fig, axes, counts):
    """One stacked bar per ontology, each on its own x-axis (CL counts are far smaller)."""
    for ax, name in zip(axes, ("Uberon", "Cell Ontology")):
        direct, added = counts[name]
        total = direct + added
        ax.barh([0], [direct], height=0.7, color=DIRECT, edgecolor="white", linewidth=1)
        ax.barh([0], [added], left=[direct], height=0.7, color=PROPAGATED, edgecolor="white",
                linewidth=1)
        ax.text(direct / 2, 0, f"{direct:,}", ha="center", va="center", fontsize=6.5,
                color=TEXT, fontweight="bold")
        ax.text(direct + added / 2, 0, f"+{added:,}", ha="center", va="center", fontsize=6.5,
                color=TEXT, fontweight="bold")
        ax.text(total * 1.02, 0, f"{total:,}", ha="left", va="center", fontsize=6.5, color=TEXT)
        ax.set_xlim(0, total * 1.2)
        ax.set_ylim(-0.5, 0.5)
        ax.set_yticks([0], [name])
        ax.tick_params(axis="y", length=0, labelsize=7, colors=TEXT)
        ax.tick_params(axis="x", labelsize=6, colors=MUTED, length=2)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(LINE)
        ax.xaxis.set_major_formatter(lambda v, _: f"{int(v):,}")
        ax.locator_params(axis="x", nbins=4)


# -------------------------------- main ---------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--uberon", default=DEFAULT_UBERON,
                    help="reviewed HPO-Uberon table (path or URL; default: published repo)")
    ap.add_argument("--cl", default=DEFAULT_CL,
                    help="reviewed HPO-CL table (path or URL; default: published repo)")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output path without extension")
    args = ap.parse_args()
    counts = {"Uberon": coverage(args.uberon), "Cell Ontology": coverage(args.cl)}

    fig = plt.figure(figsize=(7.1, 5.4))
    fig.canvas.draw()   # a renderer is needed to measure text in panel A
    draw_direct(fig.add_axes([0.02, 0.37, 0.45, 0.61]))
    draw_propagation(fig.add_axes([0.52, 0.02, 0.47, 0.96]))

    ax_c = fig.add_axes([0.02, 0.02, 0.45, 0.30])
    ax_c.axis("off")
    heading(ax_c, "C", "HPO terms linked")
    ax_c.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=DIRECT),
                         plt.Rectangle((0, 0), 1, 1, color=PROPAGATED)],
                labels=["direct links (A)", "added by propagation (B), kept after review"],
                loc="upper left", bbox_to_anchor=(0.0, 0.86), ncol=2, frameon=False,
                fontsize=6.3, handlelength=1.1, columnspacing=1.2, borderaxespad=0)
    bars = [fig.add_axes([0.13, 0.155, 0.31, 0.05]), fig.add_axes([0.13, 0.055, 0.31, 0.05])]
    draw_coverage(fig, bars, counts)

    for ext in ("pdf", "svg", "png"):
        fig.savefig(f"{args.out}.{ext}", dpi=300 if ext == "png" else None)
    print("written:", ", ".join(f"{args.out}.{e}" for e in ("pdf", "svg", "png")))
    print("panel C:", {k: f"{d:,} direct + {a:,} propagated = {d + a:,}" for k, (d, a) in counts.items()})


if __name__ == "__main__":
    main()

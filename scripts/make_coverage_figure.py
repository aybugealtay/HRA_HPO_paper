"""
Coverage figure: share of HPO terms with an Uberon or CL link, per top-level
HPO category (the children of Phenotypic abnormality, HP:0000118).

    A  Uberon links, direct and propagated
    B  CL links, direct and propagated

A term counts as "direct" if it has at least one direct link, otherwise as
"propagated". Obsolete HPO terms are excluded.

Usage:
    cd scripts
    python make_coverage_figure.py                       # downloads inputs
    python make_coverage_figure.py --hpo hp.json --uberon-sssom ... --cl-sssom ...

Writes figures/coverage_figure.{pdf,svg,png} and data/coverage_by_category.tsv.
"""
import argparse
import json
import urllib.request
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HPO_URL = ("https://github.com/obophenotype/human-phenotype-ontology/releases/"
           "download/v2026-09-01/hp.json")
SSSOM = ("https://raw.githubusercontent.com/P2GX/hpo-uberon-cl-mappings/main/"
         "data/outputs/sssom/")
ROOT_TERM = "HP:0000118"  # Phenotypic abnormality

# style: same as the method figure
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
DIRECT, PROPAGATED = "#6aa89a", "#e39a62"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7,
                     "svg.fonttype": "none", "pdf.fonttype": 42})


def load_json(src):
    if Path(src).exists():
        return json.loads(Path(src).read_text())
    with urllib.request.urlopen(src) as r:
        return json.load(r)


def curie(iri):
    return iri.rsplit("/", 1)[-1].replace("_", ":", 1)


def hpo_hierarchy(src):
    g = load_json(src)["graphs"][0]
    nodes = {curie(n["id"]): n for n in g["nodes"]
             if n.get("type") == "CLASS" and "/HP_" in n["id"]}
    live = {k for k, n in nodes.items() if not n.get("meta", {}).get("deprecated")}
    labels = {k: n.get("lbl", k) for k, n in nodes.items()}
    children = defaultdict(set)
    for e in g["edges"]:
        if e["pred"] == "is_a" and "/HP_" in e["sub"] and "/HP_" in e["obj"]:
            children[curie(e["obj"])].add(curie(e["sub"]))
    return live, labels, children


def descendants(term, children):
    seen, stack = {term}, [term]
    while stack:
        for c in children[stack.pop()]:
            if c not in seen:
                seen.add(c)
                stack.append(c)
    return seen


def link_type(src):
    df = pd.read_csv(src, sep="\t", comment="#", dtype=str)
    return df.groupby("subject_id").mapping_justification.agg(
        lambda s: "direct" if "semapv:UnspecifiedMatching" in set(s) else "propagated")


def coverage(live, labels, children, links):
    rows = []
    for cat in sorted(children[ROOT_TERM] & live):
        terms = descendants(cat, children) & live
        row = {"category_id": cat, "category": labels[cat], "hpo_terms": len(terms)}
        for name, per in links.items():
            sub = per[per.index.isin(terms)]
            row[f"{name}_direct"] = int((sub == "direct").sum())
            row[f"{name}_propagated"] = int((sub == "propagated").sum())
            row[f"{name}_pct"] = 100 * len(sub) / len(terms)
        rows.append(row)
    return pd.DataFrame(rows).sort_values("uberon_pct", ascending=False)


def short(label):
    for p in ("Abnormality of the ", "Abnormality of "):
        if label.startswith(p):
            label = label[len(p):]
            return label[0].upper() + label[1:]
    return label


def panel(ax, df, name, xmax, letter, title):
    y = range(len(df))[::-1]
    d = 100 * df[f"{name}_direct"] / df.hpo_terms
    p = 100 * df[f"{name}_propagated"] / df.hpo_terms
    kw = dict(height=0.72, edgecolor="white", linewidth=0.6)
    ax.barh(list(y), d, color=DIRECT, label="direct", **kw)
    ax.barh(list(y), p, left=d, color=PROPAGATED, label="propagated (kept after review)", **kw)
    for yi, tot in zip(y, d + p):
        ax.text(tot + xmax * 0.012, yi, f"{tot:.0f}%" if tot >= 1 or tot == 0 else "<1%",
                va="center", ha="left", fontsize=6, color=TEXT)
    ax.set_xlim(0, xmax)
    ax.set_ylim(-0.6, len(df) - 0.4)
    ax.set_xlabel(f"HPO terms with a {title} link (%)", color=MUTED)
    ax.xaxis.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#999999")
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", colors=MUTED, length=2)
    ax.text(-0.02, 1.0, letter, transform=ax.transAxes, fontsize=11,
            fontweight="bold", ha="right", va="bottom")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hpo", default=HPO_URL, help="hp.json (path or URL)")
    ap.add_argument("--uberon-sssom", default=SSSOM + "hp-uberon.sssom.tsv")
    ap.add_argument("--cl-sssom", default=SSSOM + "hp-cl.sssom.tsv")
    ap.add_argument("--out", default=str(ROOT / "figures" / "coverage_figure"))
    a = ap.parse_args()

    live, labels, children = hpo_hierarchy(a.hpo)
    links = {"uberon": link_type(a.uberon_sssom), "cl": link_type(a.cl_sssom)}
    df = coverage(live, labels, children, links)

    (ROOT / "data").mkdir(exist_ok=True)
    df.round(1).to_csv(ROOT / "data" / "coverage_by_category.tsv", sep="\t", index=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.1, 4.3), sharey=True,
                                   gridspec_kw=dict(width_ratios=[1.35, 1], wspace=0.12))
    panel(ax1, df, "uberon", 100, "A", "Uberon")
    panel(ax2, df, "cl", 40, "B", "CL")
    ax1.set_yticks(range(len(df))[::-1])
    ax1.set_yticklabels([f"{short(c)}  ({n:,})" for c, n in zip(df.category, df.hpo_terms)],
                        color=TEXT)
    h, l = ax1.get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, frameon=False, fontsize=6.5,
               bbox_to_anchor=(0.6, 1.0), handlelength=1, handleheight=1)
    fig.subplots_adjust(left=0.3, right=0.98, top=0.93, bottom=0.1)

    out = Path(a.out)
    out.parent.mkdir(exist_ok=True)
    for ext in ("pdf", "svg"):
        fig.savefig(out.with_suffix(f".{ext}"))
    fig.savefig(out.with_suffix(".png"), dpi=300)
    print("written:", out.with_suffix(".pdf"), "(+ .svg, .png)")
    print(df[["category", "hpo_terms", "uberon_pct", "cl_pct"]].round(1).to_string(index=False))


if __name__ == "__main__":
    main()

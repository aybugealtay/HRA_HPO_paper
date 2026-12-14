"""
Figure: the HRA-HPO knowledge graph, shown with one example per node type.

Left: HPO phenotypes (the ontology). Right: the Human Reference Atlas (HRA):
anatomical structures (Uberon), cell types (CL), biomarkers, 2D FTU
illustrations and 3D reference organs. Between them: the SSSOM mappings of
this work. Bottom left, dashed: HPO's disease and gene annotations, which are
not part of the HRA-HPO KG, with a possible link from an annotated gene to an
HRA biomarker.

The example is one real chain, checked against these releases:
  HPO 2026-09-01: HP:0006274 Reduced pancreatic beta cells is_a
      HP:0006476 Abnormality of the pancreatic islet cells
  SSSOM (this work): HP:0006274 -> CL:0000169 (characteristic of, direct)
                     HP:0006476 -> UBERON:0000006 (part of, direct)
  HPO annotations: phenotype.hpoa  ORPHA:99885 has HP:0006274; shown as
                   MONDO:0100164 permanent neonatal diabetes mellitus, an exact
                   match of Orphanet:99885 in mondo.sssom.tsv
                   genes_to_phenotype.txt  INS (NCBIGene:3630) - HP:0006274
  HRA ASCT+B pancreas v1.4: Beta cell CL:0000169 located in UBERON:0000006,
      characterizing marker HGNC:6081 (Insulin, gene)
  HRA 2D FTU pancreas-islets-langerhans; 3D reference organ pancreas

Usage:
    cd scripts
    python make_kg_figure.py              # figures/kg_figure.{pdf,svg,png}
    python make_kg_figure.py --abstract   # figures/kg_figure_abstract.*: node types only
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE.parent / "figures" / "kg_figure"

# colours: same family as the other figures
TEXT, MUTED, FAINT = "#191919", "#666666", "#9c9c9c"
HPO, HPO_FILL = "#5a5482", "#f3f1f8"
HRA_FILL = "#eef3f0"
UBERON, CL = "#3a6ea5", "#b5517f"
BIOMARKER, IMAGE = "#7a6a2a", "#4d4d4d"
ANNOT = "#7a7a7a"
MAPPING = "#6aa89a"            # direct links, as in Figure 1
plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none", "pdf.fonttype": 42})

NODE_W, NODE_H = 17.5, 10.0


def region(ax, x, y, w, h, title, fill=None, dashed=False, color=TEXT, subtitle=None, bottom=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.6",
                                fc=fill or "none", ec=FAINT if dashed else "none",
                                ls=(0, (4, 3)) if dashed else "-", lw=0.9, zorder=0))
    ty = y + 5.2 if bottom else y + h - 1.6
    ax.text(x + 1.4, ty, title, ha="left", va="top", fontsize=8.2, fontweight="bold", color=color)
    if subtitle:
        ax.text(x + 1.4, ty - 2.8, subtitle, ha="left", va="top", fontsize=6.3,
                color=MUTED, style="italic")


def node(ax, x, y, kind, name, ident, color, w=NODE_W, h=NODE_H, grey=False):
    """A node: coloured type label, name, identifier. (x, y) = lower left."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.0",
                                fc="white", ec=color, lw=0.9,
                                ls=(0, (3, 2)) if grey else "-", zorder=2))
    ax.text(x + 1.0, y + h - 1.1, kind.upper(), ha="left", va="top", fontsize=5.4,
            color=color, fontweight="bold", zorder=3)
    ax.text(x + 1.0, y + h / 2 - 0.4, name, ha="left", va="center", fontsize=6.9,
            color=MUTED if grey else TEXT, fontweight="bold", zorder=3, linespacing=1.1)
    ax.text(x + 1.0, y + 1.0, ident, ha="left", va="bottom", fontsize=5.6,
            color=MUTED, zorder=3)
    return dict(x=x, y=y, w=w, h=h)


def side(n, where):
    x, y, w, h = n["x"], n["y"], n["w"], n["h"]
    return {"l": (x, y + h / 2), "r": (x + w, y + h / 2),
            "t": (x + w / 2, y + h), "b": (x + w / 2, y)}[where]


def edge(ax, a, b, label=None, color=TEXT, lw=0.9, dashed=False, lpos=0.5,
         loff=(0, 1.0), lcolor=None, style="-|>", fs=5.8, italic=False, rad=0.0, along=False):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=7, color=color,
                                 lw=lw, ls=(0, (4, 3)) if dashed else "-",
                                 shrinkA=1, shrinkB=1.5, zorder=1,
                                 connectionstyle=f"arc3,rad={rad}"))
    if label:
        mx = a[0] + (b[0] - a[0]) * lpos + loff[0]
        my = a[1] + (b[1] - a[1]) * lpos + loff[1]
        if along:  # written along the arrow, just above it
            import math
            (x0, y0), (x1, y1) = ax.transData.transform([a, b])
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            if ang > 90 or ang < -90:
                ang += 180
            ax.annotate(label, (mx, my), xytext=(0, 5), textcoords="offset points",
                        ha="center", va="bottom", fontsize=fs, rotation=ang,
                        rotation_mode="anchor", color=lcolor or color, zorder=4,
                        bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))
            return
        ax.text(mx, my, label, ha="center", va="center", fontsize=fs,
                color=lcolor or color, style="italic" if italic else "normal",
                zorder=4, bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))


def build(out):
    fig, ax = plt.subplots(figsize=(7.1, 4.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(-7, 64)
    ax.axis("off")

    # regions
    region(ax, 1, 29, 34, 34, "Human Phenotype Ontology", HPO_FILL, color=HPO)
    region(ax, 1, 1, 34, 26, "HPO annotations", dashed=True, color=ANNOT,
           subtitle="not part of the HRA–HPO KG", bottom=True)
    region(ax, 53, 1, 46, 62, "Human Reference Atlas", HRA_FILL, color=TEXT)

    # HPO
    p1 = node(ax, 4, 47, "Phenotype", "Abnormality of the\npancreatic islet cells", "HP:0006476", HPO, w=28, h=10)
    p2 = node(ax, 4, 32, "Phenotype", "Reduced pancreatic\nbeta cells", "HP:0006274", HPO, w=28, h=10)
    edge(ax, side(p2, "t"), side(p1, "b"), "is a", color=HPO, loff=(3.2, 0))

    # HPO annotations
    dis = node(ax, 2.6, 9, "Disease", "permanent neonatal\ndiabetes mellitus", "MONDO:0100164",
               ANNOT, w=19.4, h=12, grey=True)
    gene = node(ax, 23.4, 9, "Gene", "INS", "NCBIGene:3630", ANNOT, w=10.2, h=10, grey=True)
    edge(ax, side(dis, "t"), (side(dis, "t")[0], p2["y"]), "has phenotype", color=ANNOT, dashed=True,
         lpos=0.27, loff=(-5.0, 0))
    edge(ax, side(gene, "t"), (side(gene, "t")[0], p2["y"]), "associated with", color=ANNOT, dashed=True,
         lpos=0.385, loff=(-5.6, 0))

    # HRA
    c1x, c2x = 55.5, 79.5
    organ = node(ax, c2x, 47, "3D reference organ", "pancreas", "UBERON:0001264", IMAGE)
    islet = node(ax, c1x, 47, "Anatomical structure", "islet of Langerhans", "UBERON:0000006", UBERON)
    beta = node(ax, c1x, 32, "Cell type", "type B pancreatic\ncell", "CL:0000169", CL)
    ftu = node(ax, c2x, 32, "2D FTU illustration", "pancreatic islet", "pancreas-islets-langerhans", IMAGE)
    marker = node(ax, c1x, 9, "Biomarker", "Insulin (INS)", "HGNC:6081 · gene", BIOMARKER)
    sample = node(ax, c2x, 9, "Tissue block · dataset", "experimental data", "registered in a 3D organ", IMAGE)
    edge(ax, side(islet, "r"), side(organ, "l"), "part of", loff=(0, 1.6))
    edge(ax, side(beta, "t"), side(islet, "b"), "located in", loff=(4.6, 0))
    edge(ax, side(beta, "b"), side(marker, "t"), "has marker", loff=(4.6, 0))
    edge(ax, side(ftu, "l"), side(beta, "r"), "depicts", loff=(0, 1.6))
    edge(ax, (ftu["x"], ftu["y"] + ftu["h"]), (islet["x"] + islet["w"], islet["y"]),   # corner to corner
         "depicts", lpos=0.5, loff=(0, 0), along=True)
    edge(ax, (sample["x"], sample["y"] + sample["h"]), (beta["x"] + beta["w"], beta["y"]),
         "cell types", lpos=0.5, loff=(0, 0), along=True)


    # this work: the mappings
    edge(ax, side(p1, "r"), side(islet, "l"), "part of", color=MAPPING, lw=2.0, loff=(0, 1.5),
         lcolor=TEXT)
    edge(ax, side(p2, "r"), side(beta, "l"), "characteristic of", color=MAPPING, lw=2.0,
         loff=(0, 1.5), lcolor=TEXT)
    ax.text(44, 61.5, "this work", ha="center", va="top", fontsize=7, color=TEXT, fontweight="bold")
    ax.text(44, 58.6, "SSSOM mappings", ha="center", va="top", fontsize=6.3, color=MUTED)

    # potential link: annotated gene = HRA biomarker
    edge(ax, side(gene, "r"), side(marker, "l"), "same gene: possible link", color=ANNOT,
         dashed=True, style="<|-|>", lpos=0.5, loff=(0, 1.5), italic=True)

    # legend
    ly = -3.2
    items = [(2, "-", MAPPING, 2.0, "mapping, this work"),
             (30, "-", TEXT, 0.9, "relation within HPO or HRA"),
             (63, "--", ANNOT, 0.9, "not in the KG: annotation, possible link")]
    for x, ls, col, lw, text in items:
        ax.plot([x, x + 4.5], [ly, ly], ls=ls, color=col, lw=lw)
        ax.text(x + 5.6, ly, text, va="center", fontsize=6.2, color=TEXT)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    out.parent.mkdir(exist_ok=True)
    for ext in ("pdf", "svg"):
        fig.savefig(out.with_suffix(f".{ext}"))
    fig.savefig(out.with_suffix(".png"), dpi=300)
    print("written:", out.with_suffix(".pdf"), "(+ .svg, .png)")


def build_abstract(out):
    """The same graph with node types only, no example."""
    fig, ax = plt.subplots(figsize=(7.1, 4.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(-7, 64)
    ax.axis("off")

    region(ax, 1, 29, 34, 34, "Human Phenotype Ontology", HPO_FILL, color=HPO)
    region(ax, 1, 1, 34, 26, "HPO annotations", dashed=True, color=ANNOT,
           subtitle="not part of the HRA–HPO KG", bottom=True)
    region(ax, 53, 1, 46, 62, "Human Reference Atlas", HRA_FILL, color=TEXT)

    # one phenotype node spanning both mapping rows, with its is-a hierarchy as a loop
    pheno = node(ax, 8, 32, "HPO term", "Phenotype", "", HPO, w=24, h=25)
    ax.add_patch(FancyArrowPatch((8, 50), (8, 39), arrowstyle="-|>", mutation_scale=7, color=HPO,
                                 lw=0.9, connectionstyle="arc3,rad=0.9", shrinkA=0, shrinkB=0, zorder=1))
    ax.text(3.0, 44.5, "is a", ha="center", va="center", fontsize=5.8, color=HPO,
            bbox=dict(fc=HPO_FILL, ec="none", pad=0.6))

    dis = node(ax, 2.6, 9, "MONDO · OMIM · Orphanet", "Disease", "", ANNOT, w=19.4, h=10, grey=True)
    gene = node(ax, 23.4, 9, "NCBI Gene", "Gene", "", ANNOT, w=10.2, h=10, grey=True)
    edge(ax, side(dis, "t"), (side(dis, "t")[0], pheno["y"]), "has phenotype", color=ANNOT,
         dashed=True, lpos=0.385, loff=(-5.0, 0))
    edge(ax, side(gene, "t"), (side(gene, "t")[0], pheno["y"]), "associated with", color=ANNOT,
         dashed=True, lpos=0.385, loff=(-5.6, 0))

    c1x, c2x = 55.5, 79.5
    islet = node(ax, c1x, 47, "Uberon", "Anatomical\nstructure", "", UBERON)
    organ = node(ax, c2x, 47, "HRA", "3D reference\norgan", "", IMAGE)
    beta = node(ax, c1x, 32, "CL", "Cell type", "", CL)
    ftu = node(ax, c2x, 32, "HRA", "2D FTU\nillustration", "", IMAGE)
    marker = node(ax, c1x, 9, "HGNC", "Biomarker", "", BIOMARKER)
    sample = node(ax, c2x, 9, "HRA", "Tissue block ·\ndataset", "", IMAGE)
    edge(ax, side(islet, "r"), side(organ, "l"), "part of", loff=(0, 1.6))
    edge(ax, side(beta, "t"), side(islet, "b"), "located in", loff=(4.6, 0))
    edge(ax, side(beta, "b"), side(marker, "t"), "has marker", loff=(4.6, 0))
    edge(ax, side(ftu, "l"), side(beta, "r"), "depicts", loff=(0, 1.6))
    edge(ax, (ftu["x"], ftu["y"] + ftu["h"]), (islet["x"] + islet["w"], islet["y"]), "depicts",
         loff=(0, 0), along=True)
    edge(ax, (sample["x"], sample["y"] + sample["h"]), (beta["x"] + beta["w"], beta["y"]),
         "cell types", loff=(0, 0), along=True)

    y1, y2 = islet["y"] + islet["h"] / 2, beta["y"] + beta["h"] / 2
    edge(ax, (pheno["x"] + pheno["w"], y1), side(islet, "l"), "Uberon mapping", color=MAPPING,
         lw=2.0, loff=(0, 1.5), lcolor=TEXT)
    edge(ax, (pheno["x"] + pheno["w"], y2), side(beta, "l"), "CL mapping", color=MAPPING,
         lw=2.0, loff=(0, 1.5), lcolor=TEXT)
    ax.text(44, 61.5, "this work", ha="center", va="top", fontsize=7, color=TEXT, fontweight="bold")
    ax.text(44, 58.6, "SSSOM mappings", ha="center", va="top", fontsize=6.3, color=MUTED)
    edge(ax, side(gene, "r"), side(marker, "l"), "same gene: possible link", color=ANNOT,
         dashed=True, style="<|-|>", loff=(0, 1.5), italic=True)

    ly = -3.2
    for x, ls, col, lw, text in [(2, "-", MAPPING, 2.0, "mapping, this work"),
                                 (30, "-", TEXT, 0.9, "relation within HPO or HRA"),
                                 (63, "--", ANNOT, 0.9, "not in the KG: annotation, possible link")]:
        ax.plot([x, x + 4.5], [ly, ly], ls=ls, color=col, lw=lw)
        ax.text(x + 5.6, ly, text, va="center", fontsize=6.2, color=TEXT)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    out.parent.mkdir(exist_ok=True)
    for ext in ("pdf", "svg"):
        fig.savefig(out.with_suffix(f".{ext}"))
    fig.savefig(out.with_suffix(".png"), dpi=300)
    print("written:", out.with_suffix(".pdf"), "(+ .svg, .png)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="output path without extension (default: figures/kg_figure[_abstract])")
    ap.add_argument("--abstract", action="store_true", help="node types only, without the example")
    a = ap.parse_args()
    if a.abstract:
        build_abstract(Path(a.out) if a.out else DEFAULT_OUT.with_name("kg_figure_abstract"))
    else:
        build(Path(a.out) if a.out else DEFAULT_OUT)

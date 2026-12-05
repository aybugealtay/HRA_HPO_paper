"""
Figure: HPO phenotypes on a Human Reference Atlas 2D FTU illustration.

The pancreatic islet FTU (HRA) is shown in grey. Two structures with HPO links
are highlighted, as in the FTU Explorer's hover view:
  - the islet of Langerhans (Uberon), traced in blue
  - the pancreatic beta cells (CL), filled in magenta
Each has a box listing the HPO terms linked to it in the SSSOM mapping sets.

Usage:
    python make_ftu_figure.py                # downloads inputs
    python make_ftu_figure.py --ftu-svg ../data/2d-ftu-pancreas-islets-langerhans.svg \
        --uberon-sssom hp-uberon.sssom.tsv --cl-sssom hp-cl.sssom.tsv

    python make_ftu_figure.py --style original   # original colours

Writes figures/ftu_figure.svg, and .png/.pdf when Playwright is installed
(pip install playwright && playwright install chromium).
"""
import argparse
import re
import urllib.request
from html import escape
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
FIGURES = HERE.parent / "figures"
SSSOM_BASE = ("https://raw.githubusercontent.com/P2GX/hpo-uberon-cl-mappings/"
              "main/data/outputs/sssom/")
FTU_URL = ("https://cdn.humanatlas.io/digital-objects/2d-ftu/"
           "pancreas-islets-langerhans/v1.4/assets/2d-ftu-pancreas-islets-langerhans.svg")

# ---- the two highlighted structures ----------------------------------------
UBERON_ID, UBERON_LABEL = "UBERON:0000006", "islet of Langerhans"
CL_ID, CL_LABEL = "CL:0000169", "type B pancreatic cell"
CL_SVG_GROUP = "Pancreatic_B_Cell"   # Crosswalk group in the FTU SVG
OUTLINE_ID = "path302"               # islet border in the FTU SVG
CL_ANCHOR = "Pancreatic_B_Cell_56"   # cell the CL leader line points to

# ---- colours (same family as the method figure) -----------------------------
TEXT, MUTED = "#191919", "#666666"
UBERON, UBERON_FILL = "#3a6ea5", "#e4ecf5"
CL, CL_FILL = "#b5517f", "#f5e4ec"
DIRECT, PROPAGATED = "#6aa89a", "#e39a62"
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"

# ---- styles ------------------------------------------------------------------
# grey:     FTU in grey, beta cells filled magenta, no labels
# original: FTU in its own colours, beta cells darkened as in the FTU Explorer
#           hover view, scale bar and HRA logo kept
SCALE_BAR = ("text4994", "line4996", "line5122", "line5124")
STYLES = {
    "grey": dict(crop=(128, 52, 410, 390), cl=CL, cl_fill=CL_FILL,
                 css="#Labels{display:none}#Art{filter:url(#grey);opacity:.5}",
                 cell=f'fill="{CL}" fill-opacity=".8" stroke="#fff" stroke-width=".6"',
                 suffix=""),
    "original": dict(crop=(128, 52, 482, 452), cl="#4f6b4c", cl_fill="#e6eee3",
                     css="#Labels>*{display:none}"
                         + ",".join(f"#Labels>#{i}" for i in SCALE_BAR) + "{display:inline}",
                     cell='fill="#a9a9a9" style="mix-blend-mode:multiply"',
                     suffix="_original"),
}

# ---- layout (px) ------------------------------------------------------------
FTU_X, FTU_Y, FTU_SCALE = 330, 18, 1.0
BOX_W = 280


def configure(style):
    global STYLE, CROP, W, H, LEFT_BOX_X, RIGHT_BOX_X, CL, CL_FILL
    STYLE = STYLES[style]
    CROP = STYLE["crop"]
    CL, CL_FILL = STYLE["cl"], STYLE["cl_fill"]
    W = int(FTU_X + CROP[2] * FTU_SCALE + 30 + BOX_W + 20)
    H = int(FTU_Y + CROP[3] * FTU_SCALE + (32 if style == "grey" else 8))
    LEFT_BOX_X, RIGHT_BOX_X = 20, W - 20 - BOX_W


def fetch(src, cache):
    if src and Path(src).exists():
        return Path(src).read_text(encoding="utf-8")
    url = src or cache
    with urllib.request.urlopen(url) as r:
        return r.read().decode("utf-8")


def read_sssom(text):
    from io import StringIO
    body = "\n".join(l for l in text.splitlines() if not l.startswith("#"))
    return pd.read_csv(StringIO(body), sep="\t", dtype=str)


def hpo_terms(df, obj_id):
    rows = df[df.object_id == obj_id].drop_duplicates("subject_id")
    rows = rows.assign(propagated=rows.mapping_justification.str.contains("Composite"))
    return rows.sort_values(["propagated", "subject_label"])[
        ["subject_id", "subject_label", "propagated"]].values.tolist()


def ftu_layer(svg):
    """Inner content of the FTU SVG, greyed, with the two structures on top."""
    inner = svg[svg.index(">", svg.index("<svg")) + 1: svg.rindex("</svg>")]
    inner = re.sub(r"<\?xml[^>]*\?>|<!--.*?-->", "", inner, flags=re.S)
    inner = re.sub(r'\s(?:sodipodi|inkscape):[\w-]+="[^"]*"', "", inner)
    inner = re.sub(r"<(sodipodi|inkscape):[^>]*/>", "", inner)

    grp = re.search(rf'<g id="{CL_SVG_GROUP}">(.*?)</g>', svg, re.S).group(1)
    cells = re.findall(r'<polygon id="([^"]+)"[^>]*points="([^"]+)"', grp)
    paths = re.findall(r'<path id="[^"]+"[^>]*\sd="([^"]+)"', grp)
    outline = re.search(rf'<path id="{OUTLINE_ID}"[^>]*\sd="([^"]+)"', svg).group(1)

    css = STYLE["css"] + "#Crosswalk{display:none}"
    hl = [f'<g id="hl-cl" {STYLE["cell"]}>']
    hl += [f'<polygon points="{p}"/>' for _, p in cells]
    hl += [f'<path d="{d}"/>' for d in paths]
    hl += ["</g>",
           f'<path d="{outline}" fill="none" stroke="{UBERON}" stroke-width="3.2"/>']
    return inner, css, "\n".join(hl), cells


def centroid(points):
    v = [float(x) for x in points.replace(",", " ").split()]
    xs, ys = v[0::2], v[1::2]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def to_fig(x, y):
    return FTU_X + (x - CROP[0]) * FTU_SCALE, FTU_Y + (y - CROP[1]) * FTU_SCALE


def wrap(text, n):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]


def box(x, y, label, curie, color, fill, terms):
    """Callout box; returns (svg, height)."""
    pad, lh = 14, 17
    out, cy = [], y + pad + 13
    out.append(f'<text x="{x+pad}" y="{cy}" font-weight="bold" font-size="15" '
               f'fill="{color}">{escape(label)}</text>')
    cy += 17
    out.append(f'<text x="{x+pad}" y="{cy}" font-size="11.5" fill="{MUTED}">'
               f'{curie}</text>')
    cy += 12
    for hid, hlab, prop in terms:
        cy += 10
        lines = wrap(hlab, 31)
        out.append(f'<rect x="{x+pad}" y="{cy+lh-15}" width="8" height="8" rx="1.5" '
                   f'fill="{PROPAGATED if prop else DIRECT}"/>')
        for i, ln in enumerate(lines):
            cy += lh
            out.append(f'<text x="{x+pad+15}" y="{cy}" font-size="13" fill="{TEXT}">'
                       f'{escape(ln)}</text>')
        cy += 14
        out.append(f'<text x="{x+pad+15}" y="{cy}" font-size="11" fill="{MUTED}">'
                   f'{hid}</text>')
    h = cy - y + pad
    rect = (f'<rect x="{x}" y="{y}" width="{BOX_W}" height="{h}" rx="6" '
            f'fill="{fill}"/>')
    return rect + "\n" + "\n".join(out), h


def build(ftu_svg, uberon_df, cl_df):
    inner, css, hl, cells = ftu_layer(ftu_svg)
    u_terms, c_terms = hpo_terms(uberon_df, UBERON_ID), hpo_terms(cl_df, CL_ID)

    u_box, u_h = box(LEFT_BOX_X, 0, UBERON_LABEL, UBERON_ID, UBERON, UBERON_FILL, u_terms)
    c_box, c_h = box(RIGHT_BOX_X, 0, CL_LABEL, CL_ID, CL, CL_FILL, c_terms)
    u_y, c_y = 40, 95
    u_box = f'<g transform="translate(0,{u_y})">{u_box}</g>'
    c_box = f'<g transform="translate(0,{c_y})">{c_box}</g>'

    # leader lines: box edge -> structure
    ox, oy = to_fig(144.5, 262)                       # left edge of islet border
    bx, by = to_fig(*centroid(dict(cells)[CL_ANCHOR]))
    lines = [
        f'<line x1="{LEFT_BOX_X+BOX_W}" y1="{oy}" x2="{ox-2}" y2="{oy}" '
        f'stroke="{UBERON}" stroke-width="1.4"/>',
        f'<line x1="{RIGHT_BOX_X}" y1="{by}" x2="{bx}" y2="{by}" '
        f'stroke="{CL}" stroke-width="1.4"/>',
        f'<circle cx="{bx}" cy="{by}" r="3.2" fill="{CL}" stroke="#fff" stroke-width="1"/>',
    ]

    key_y = H - 16
    kx = FTU_X + 40 if STYLE["suffix"] == "" else LEFT_BOX_X
    key = (f'<g font-size="11.5" fill="{MUTED}">'
           f'<rect x="{kx}" y="{key_y-8}" width="8" height="8" rx="1.5" fill="{DIRECT}"/>'
           f'<text x="{kx+14}" y="{key_y}">direct link</text>'
           f'<rect x="{kx+110}" y="{key_y-8}" width="8" height="8" rx="1.5" fill="{PROPAGATED}"/>'
           f'<text x="{kx+124}" y="{key_y}">propagated link</text></g>')

    cw, ch = CROP[2] * FTU_SCALE, CROP[3] * FTU_SCALE
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
     width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">
<defs>
  <filter id="grey"><feColorMatrix type="saturate" values="0"/></filter>
  <style>{css}</style>
</defs>
<rect width="{W}" height="{H}" fill="#fff"/>
<svg x="{FTU_X}" y="{FTU_Y}" width="{cw}" height="{ch}" viewBox="{' '.join(map(str, CROP))}">
{inner}
{hl}
</svg>
{chr(10).join(lines)}
{u_box}
{c_box}
{key}
</svg>'''


def render(svg_path, out_base):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright not installed; wrote SVG only.")
        return
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=3)
        pg.goto(svg_path.resolve().as_uri())
        pg.screenshot(path=str(out_base.with_suffix(".png")))
        pg.pdf(path=str(out_base.with_suffix(".pdf")), width=f"{W}px",
               height=f"{H}px", print_background=True, page_ranges="1")
        b.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ftu-svg", help="HRA FTU SVG (path or URL)")
    ap.add_argument("--uberon-sssom", help="hp-uberon.sssom.tsv (path or URL)")
    ap.add_argument("--cl-sssom", help="hp-cl.sssom.tsv (path or URL)")
    ap.add_argument("--style", choices=list(STYLES), default="grey")
    ap.add_argument("--out", help="output path without extension "
                    "(default: figures/ftu_figure[_original])")
    a = ap.parse_args()
    configure(a.style)

    ftu = fetch(a.ftu_svg, FTU_URL)
    u = read_sssom(fetch(a.uberon_sssom, SSSOM_BASE + "hp-uberon.sssom.tsv"))
    c = read_sssom(fetch(a.cl_sssom, SSSOM_BASE + "hp-cl.sssom.tsv"))

    FIGURES.mkdir(exist_ok=True)
    out = Path(a.out) if a.out else FIGURES / f"ftu_figure{STYLE['suffix']}"
    svg_path = out.with_suffix(".svg")
    svg_path.write_text(build(ftu, u, c), encoding="utf-8")
    print("wrote", svg_path)
    render(svg_path, out)


if __name__ == "__main__":
    main()

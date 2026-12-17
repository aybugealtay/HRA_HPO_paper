"""
Figure: HPO phenotypes on the two kinds of HRA illustration, a 3D reference
organ and a 2D FTU, for the small intestine.

  left    3D reference organ: small intestine (Uberon), with its HPO terms
  right   2D FTU: small intestine villus, with
            - the intestinal villus (Uberon), outlined in blue
            - the mast cells (CL), darkened (style "original") or filled (style "grey")
          each with a box listing its HPO terms
  between dashed lines from the jejunum to the villus, the zoom from organ to FTU

HPO terms come from the SSSOM mapping sets; squares mark direct and propagated
links. Long lists are shortened to MAX_TERMS per box.

Until HRA release 2026-12-15 this figure used the pancreatic islet FTU; that
illustration is now "endocrine pancreas" and no longer annotated with the
islet of Langerhans, so the example moved to the small intestine.

Usage:
    cd scripts
    python make_ftu_figure.py                     # grey version
    python make_ftu_figure.py --style original    # HRA colours
    python make_ftu_figure.py --ftu-svg ../data/2d-ftu-small-intestine-villus.svg \\
        --organ-glb 3d-vh-f-small-intestine.glb \\
        --uberon-sssom hp-uberon.sssom.tsv --cl-sssom hp-cl.sssom.tsv

Needs Playwright with Chromium (pip install playwright && playwright install
chromium): it renders the 3D organ with three.js (loaded from jsDelivr) and
exports the figure to PNG and PDF. Writes figures/ftu_figure[_original].*.
"""
import argparse
import base64
import re
import urllib.request
from html import escape
from io import StringIO
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
FIGURES = HERE.parent / "figures"
SSSOM_BASE = ("https://raw.githubusercontent.com/P2GX/hpo-uberon-cl-mappings/"
              "main/data/outputs/sssom/")
FTU_URL = ("https://cdn.humanatlas.io/digital-objects/2d-ftu/"
           "small-intestine-villus/v1.2/assets/2d-ftu-small-intestine-villus.svg")
ORGAN_URL = ("https://cdn.humanatlas.io/digital-objects/ref-organ/"
             "small-intestine-female/v1.2/assets/3d-vh-f-small-intestine.glb")
THREE = "https://cdn.jsdelivr.net/npm/three@0.160.0/"

# ---- what is highlighted --------------------------------------------------------
ORGAN_ID, ORGAN_LABEL = "UBERON:0002108", "small intestine"
ORGAN_ZOOM_MESH = "VH_F_jejenum"          # part of the 3D model the zoom starts from
ORGAN_VIEW = dict(az=0, el=0)             # camera angle (degrees)
UBERON_ID, UBERON_LABEL = "UBERON:0001213", "intestinal villus"
CL_ID, CL_LABEL = "CL:0000097", "mast cell"
CL_SVG_GROUP = "Mast_x5F_Cell"            # Crosswalk group in the FTU SVG
CL_ANCHOR = "Mast_x5F_Cell_x5F_1"         # cell the CL leader line points to
OUTLINE_BOX = (198, 39, 247, 1464)        # the villus drawing; no outline path in the SVG
ART = "#Layer_11>g:not(#Crosswalk):not(#labels)"   # the drawn cells
SCALE_BAR = (262.5, 1528, 127, "100 µm")  # x, y, length of 100 µm (from the SVG), label
LOGO_SHIFT = (34, 16)                     # move the HRA logo off the villus outline
CROP = (160, 30, 340, 1550)               # x, y, w, h of the FTU shown
MAX_TERMS = 4                             # per box; the rest is counted

# ---- colours (same family as the other figures) -----------------------------------
TEXT, MUTED, FAINT = "#191919", "#666666", "#9c9c9c"
UBERON, UBERON_FILL = "#3a6ea5", "#e4ecf5"
CL, CL_FILL = "#b5517f", "#f5e4ec"
DIRECT, PROPAGATED = "#6aa89a", "#e39a62"
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"

STYLES = {
    "grey": dict(cl=CL, cl_fill=CL_FILL, organ="#c9c9c9",
                 css=f"#labels{{display:none}}{ART}{{filter:url(#grey);opacity:.45}}",
                 cell=f'fill="{CL}" fill-opacity=".9" stroke="#fff" stroke-width=".6"',
                 suffix=""),
    "original": dict(cl="#6b4a2f", cl_fill="#f1e8df", organ="#d98a7a",
                     css="#labels{display:none}",
                     cell='fill="#6f6f6f" style="mix-blend-mode:multiply"',
                     suffix="_original"),
}

# ---- layout (px) ------------------------------------------------------------------
TEXT_SCALE = 1.5          # text size in the boxes and key
BOX_W = 330               # box width; term names wrap to fit it
HEAD = 44                 # room for the panel headings
FTU_SCALE = 0.42
ORG = 340                 # size of the 3D organ image
LBOX_X = 20
ORG_X = LBOX_X + BOX_W + 30
FTU_X = ORG_X + ORG + 60
FTU_Y = HEAD
RBOX_X = FTU_X + CROP[2] * FTU_SCALE + 40
W = int(RBOX_X + BOX_W + 20)
H = int(FTU_Y + CROP[3] * FTU_SCALE + 12)
ORG_Y = FTU_Y + (H - FTU_Y - ORG) / 2 - 20


def configure(style):
    global STYLE, CL, CL_FILL
    STYLE = STYLES[style]
    CL, CL_FILL = STYLE["cl"], STYLE["cl_fill"]


def fetch_bytes(src, default):
    if src and Path(src).exists():
        return Path(src).read_bytes()
    with urllib.request.urlopen(src or default) as r:
        return r.read()


def read_sssom(data):
    body = "\n".join(l for l in data.decode("utf-8").splitlines() if not l.startswith("#"))
    return pd.read_csv(StringIO(body), sep="\t", dtype=str)


def hpo_terms(df, obj_id):
    rows = df[df.object_id == obj_id].drop_duplicates("subject_id")
    rows = rows.assign(propagated=rows.mapping_justification.str.contains("Composite"))
    return rows.sort_values(["propagated", "subject_label"])[
        ["subject_id", "subject_label", "propagated"]].values.tolist()


def shorten(terms, n=MAX_TERMS):
    """At most n terms, direct and propagated shared as evenly as possible."""
    d = [t for t in terms if not t[2]]
    p = [t for t in terms if t[2]]
    if len(terms) <= n:
        return terms, 0
    kp = min(len(p), n // 2)
    kd = min(len(d), n - kp)
    kp = min(len(p), n - kd)
    return d[:kd] + p[:kp], len(terms) - kd - kp


# ---- the 3D organ -------------------------------------------------------------------
ORGAN_PAGE = """<!doctype html><html><body style="margin:0;background:transparent">
<script type="importmap">{"imports":{"three":"%(three)sbuild/three.module.js",
 "three/addons/":"%(three)sexamples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
window.draw = async (b64, size, color, az, el, zoomMesh) => {
  const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer;
  const r = new THREE.WebGLRenderer({antialias: true, alpha: true, preserveDrawingBuffer: true});
  r.setSize(size, size); document.body.appendChild(r.domElement);
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8a8a, 1.6));
  const light = new THREE.DirectionalLight(0xffffff, 1.6); light.position.set(1, 1.5, 2); scene.add(light);
  const g = await new GLTFLoader().parseAsync(bytes, '');
  const root = g.scene;
  root.traverse(o => { if (o.isMesh) o.material = new THREE.MeshStandardMaterial({color, roughness: .75}); });
  scene.add(root);
  const box = new THREE.Box3().setFromObject(root);
  root.position.sub(box.getCenter(new THREE.Vector3()));
  const s = box.getSize(new THREE.Vector3()), m = Math.max(s.x, s.y, s.z) * 0.55;
  const cam = new THREE.OrthographicCamera(-m, m, m, -m, -100, 100);
  const a = az * Math.PI / 180, e = el * Math.PI / 180;
  cam.position.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
  cam.lookAt(0, 0, 0); cam.updateMatrixWorld();
  r.render(scene, cam);
  let zoom = null;
  root.updateMatrixWorld(true);
  root.traverse(o => { if (o.isMesh && o.name === zoomMesh) {
    const c = new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3()).project(cam);
    zoom = [(c.x + 1) / 2, (1 - c.y) / 2]; } });
  return {png: r.domElement.toDataURL('image/png'), zoom};
};
window.ready = true;
</script></body></html>"""


def render_organ(glb, color):
    """PNG (data URL) of the organ, and where the zoom mesh lies (0-1 coordinates)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader",
                                    "--enable-unsafe-swiftshader"])
        pg = b.new_page()
        pg.set_content(ORGAN_PAGE % {"three": THREE})
        pg.wait_for_function("window.ready === true", timeout=60000)
        res = pg.evaluate("([b, s, c, az, el, z]) => window.draw(b, s, c, az, el, z)",
                          [base64.b64encode(glb).decode(), ORG * 3, STYLE["organ"],
                           ORGAN_VIEW["az"], ORGAN_VIEW["el"], ORGAN_ZOOM_MESH])
        b.close()
    return res["png"], res["zoom"]


# ---- the 2D FTU ---------------------------------------------------------------------
def centroid(points):
    v = [float(x) for x in points.replace(",", " ").split()]
    return sum(v[0::2]) / (len(v) / 2), sum(v[1::2]) / (len(v) / 2)


def to_fig(x, y):
    return FTU_X + (x - CROP[0]) * FTU_SCALE, FTU_Y + (y - CROP[1]) * FTU_SCALE


def ftu_layer(svg):
    """Inner content of the FTU SVG with the two structures marked on top."""
    inner = svg[svg.index(">", svg.index("<svg")) + 1: svg.rindex("</svg>")]
    inner = re.sub(r"<\?xml[^>]*\?>|<!--.*?-->", "", inner, flags=re.S)
    inner = re.sub(r'\s(?:sodipodi|inkscape):[\w-]+="[^"]*"', "", inner)
    inner = re.sub(r"<(sodipodi|inkscape):[^>]*/>", "", inner)

    grp = re.search(rf'<g id="{CL_SVG_GROUP}">(.*?)</g>', svg, re.S).group(1)
    cells = re.findall(r'<polygon id="([^"]+)"[^>]*points="([^"]+)"', grp)
    paths = re.findall(r'<path id="[^"]+"[^>]*\sd="([^"]+)"', grp)
    css = (STYLE["css"] + "#Crosswalk{display:none}"
           f"#Layer_11>g:last-child{{transform:translate({LOGO_SHIFT[0]}px,{LOGO_SHIFT[1]}px)}}")
    ns = 'vector-effect="non-scaling-stroke"'
    hl = [f'<g {STYLE["cell"]}>']
    hl += [f'<polygon points="{p}"/>' for _, p in cells]
    hl += [f'<path d="{d}"/>' for d in paths]
    # small cells: a ring around each, so they can be found at print size
    hl += ["</g>"] + [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="20" fill="none" stroke="{CL}" '
                      f'stroke-width="2.2" {ns}/>' for cx, cy in (centroid(p) for _, p in cells)]
    x, y, w, h = OUTLINE_BOX
    hl.append(f'<rect x="{x-6}" y="{y-6}" width="{w+12}" height="{h+12}" rx="30" fill="none" '
              f'stroke="{UBERON}" stroke-width="2.6" {ns}/>')
    # scale bar, redrawn because the SVG's own sits among the hidden labels
    sx, sy, sl, st = SCALE_BAR
    hl.append(f'<g stroke="{TEXT}" stroke-width="1.2">'
              f'<line x1="{sx}" y1="{sy}" x2="{sx+sl}" y2="{sy}" {ns}/>'
              f'<line x1="{sx}" y1="{sy-10}" x2="{sx}" y2="{sy+10}" {ns}/>'
              f'<line x1="{sx+sl}" y1="{sy-10}" x2="{sx+sl}" y2="{sy+10}" {ns}/></g>'
              f'<text x="{sx+sl/2}" y="{sy+32}" text-anchor="middle" font-size="26" '
              f'fill="{TEXT}">{st}</text>')
    return inner, css, "\n".join(hl), cells


# ---- boxes --------------------------------------------------------------------------
def wrap(text, n):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]


def box(x, y, label, curie, color, fill, terms, more=0):
    """Callout box; returns (svg, height)."""
    S = TEXT_SCALE
    f_title, f_id, f_term, f_hid = 15 * S, 11.5 * S, 13 * S, 11 * S
    pad, lh, sq = 14 * S ** 0.5, 1.25 * f_term, 8 * S
    indent = sq + 7 * S
    chars = int((BOX_W - 2 * pad - indent) / (0.58 * f_term))
    out, cy = [], y + pad + f_title
    out.append(f'<text x="{x+pad}" y="{cy}" font-weight="bold" font-size="{f_title:.1f}" '
               f'fill="{color}">{escape(label)}</text>')
    cy += 1.15 * f_id
    out.append(f'<text x="{x+pad}" y="{cy}" font-size="{f_id:.1f}" fill="{MUTED}">{curie}</text>')
    cy += 0.8 * f_id
    for hid, hlab, prop in terms:
        cy += 0.75 * f_term
        out.append(f'<rect x="{x+pad}" y="{cy+lh-0.95*f_term:.1f}" width="{sq:.1f}" '
                   f'height="{sq:.1f}" rx="{1.5*S:.1f}" fill="{PROPAGATED if prop else DIRECT}"/>')
        for ln in wrap(hlab, chars):
            cy += lh
            out.append(f'<text x="{x+pad+indent}" y="{cy:.1f}" font-size="{f_term:.1f}" '
                       f'fill="{TEXT}">{escape(ln)}</text>')
        cy += 1.2 * f_hid
        out.append(f'<text x="{x+pad+indent}" y="{cy:.1f}" font-size="{f_hid:.1f}" '
                   f'fill="{MUTED}">{hid}</text>')
    if more:
        cy += 1.9 * f_hid
        out.append(f'<text x="{x+pad+indent}" y="{cy:.1f}" font-size="{f_hid:.1f}" '
                   f'font-style="italic" fill="{MUTED}">+ {more} more HPO terms</text>')
    h = cy - y + pad
    rect = f'<rect x="{x}" y="{y}" width="{BOX_W}" height="{h}" rx="6" fill="{fill}"/>'
    return rect + "\n" + "\n".join(out), h


def placed(svg, x0, y0):
    return f'<g transform="translate({x0},{y0})">{svg}</g>'


# ---- the figure ---------------------------------------------------------------------
def build(ftu_svg, organ_png, zoom, uberon_df, cl_df):
    inner, css, hl, cells = ftu_layer(ftu_svg)
    S = TEXT_SCALE
    key_h = 30 * S
    fit = lambda h, yc: max(FTU_Y, min(yc - h / 2, H - key_h - h))

    # left: the organ box, centred on the organ
    o_terms, o_more = shorten(hpo_terms(uberon_df, ORGAN_ID))
    o_box, o_h = box(0, 0, ORGAN_LABEL, ORGAN_ID, UBERON, UBERON_FILL, o_terms, o_more)
    oy = ORG_Y + ORG / 2
    o_y = fit(o_h, oy)

    # right: mast cell box at its cell, villus box below it
    c_terms, c_more = shorten(hpo_terms(cl_df, CL_ID))
    c_box, c_h = box(0, 0, CL_LABEL, CL_ID, CL, CL_FILL, c_terms, c_more)
    u_terms, u_more = shorten(hpo_terms(uberon_df, UBERON_ID))
    u_box, u_h = box(0, 0, UBERON_LABEL, UBERON_ID, UBERON, UBERON_FILL, u_terms, u_more)
    bx, by = to_fig(*centroid(dict(cells)[CL_ANCHOR]))
    c_y = fit(c_h, by)
    u_y = max(c_y + c_h + 24, fit(u_h, H * 0.62))
    uy = u_y + u_h / 2
    vx = FTU_X + (OUTLINE_BOX[0] + OUTLINE_BOX[2] + 6 - CROP[0]) * FTU_SCALE   # right edge of villus outline

    # zoom from the organ (jejunum) to the villus
    zx, zy = ORG_X + zoom[0] * ORG, ORG_Y + zoom[1] * ORG
    fx0 = FTU_X + (OUTLINE_BOX[0] - 6 - CROP[0]) * FTU_SCALE
    fy0, fy1 = to_fig(0, OUTLINE_BOX[1] - 6)[1], to_fig(0, OUTLINE_BOX[1] + OUTLINE_BOX[3] + 6)[1]
    zoom_svg = (f'<g stroke="{FAINT}" stroke-width="1" stroke-dasharray="4 3" fill="none">'
                f'<line x1="{zx}" y1="{zy-7}" x2="{fx0}" y2="{fy0+14}"/>'
                f'<line x1="{zx}" y1="{zy+7}" x2="{fx0}" y2="{fy1-14}"/></g>'
                f'<circle cx="{zx}" cy="{zy}" r="7" fill="none" stroke="{UBERON}" stroke-width="1.6"/>')

    lines = [
        f'<line x1="{LBOX_X+BOX_W}" y1="{oy}" x2="{ORG_X+ORG*0.12}" y2="{oy}" stroke="{UBERON}" stroke-width="1.4"/>',
        f'<line x1="{RBOX_X}" y1="{by}" x2="{bx}" y2="{by}" stroke="{CL}" stroke-width="1.4"/>',
        f'<circle cx="{bx}" cy="{by}" r="3.2" fill="{CL}" stroke="#fff" stroke-width="1"/>',
        f'<line x1="{RBOX_X}" y1="{uy}" x2="{vx+2}" y2="{uy}" stroke="{UBERON}" stroke-width="1.4"/>',
    ]

    heads = (f'<g font-size="{11.5*S:.1f}" fill="{MUTED}" text-anchor="middle">'
             f'<text x="{ORG_X+ORG/2}" y="{HEAD-14}">3D reference organ</text>'
             f'<text x="{FTU_X+CROP[2]*FTU_SCALE/2}" y="{HEAD-14}">2D FTU illustration</text></g>')

    key_y = H - 12 * S
    sq, k2 = 8 * S, LBOX_X + 95 * S
    key = (f'<g font-size="{11.5*S:.1f}" fill="{MUTED}">'
           f'<rect x="{LBOX_X}" y="{key_y-sq}" width="{sq}" height="{sq}" rx="1.5" fill="{DIRECT}"/>'
           f'<text x="{LBOX_X+sq+6}" y="{key_y}">direct link</text>'
           f'<rect x="{k2}" y="{key_y-sq}" width="{sq}" height="{sq}" rx="1.5" fill="{PROPAGATED}"/>'
           f'<text x="{k2+sq+6}" y="{key_y}">propagated link</text></g>')

    cw, ch = CROP[2] * FTU_SCALE, CROP[3] * FTU_SCALE
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
     width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">
<defs>
  <filter id="grey"><feColorMatrix type="saturate" values="0"/></filter>
  <style>{css}</style>
</defs>
<rect width="{W}" height="{H}" fill="#fff"/>
{heads}
<image x="{ORG_X}" y="{ORG_Y}" width="{ORG}" height="{ORG}" href="{organ_png}"/>
<svg x="{FTU_X}" y="{FTU_Y}" width="{cw}" height="{ch}" viewBox="{' '.join(map(str, CROP))}">
{inner}
{hl}
</svg>
{zoom_svg}
{chr(10).join(lines)}
{placed(o_box, LBOX_X, o_y)}
{placed(c_box, RBOX_X, c_y)}
{placed(u_box, RBOX_X, u_y)}
{key}
</svg>'''


def export(svg_path, out_base):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=3)
        pg.goto(svg_path.resolve().as_uri())
        pg.screenshot(path=str(out_base.with_suffix(".png")))
        pg.pdf(path=str(out_base.with_suffix(".pdf")), width=f"{W}px", height=f"{H}px",
               print_background=True, page_ranges="1")
        b.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ftu-svg", help="HRA 2D FTU SVG (path or URL)")
    ap.add_argument("--organ-glb", help="HRA 3D reference organ GLB (path or URL)")
    ap.add_argument("--uberon-sssom", help="hp-uberon.sssom.tsv (path or URL)")
    ap.add_argument("--cl-sssom", help="hp-cl.sssom.tsv (path or URL)")
    ap.add_argument("--style", choices=list(STYLES), default="grey")
    ap.add_argument("--out", help="output path without extension "
                    "(default: figures/ftu_figure[_original])")
    a = ap.parse_args()
    configure(a.style)

    ftu = fetch_bytes(a.ftu_svg, FTU_URL).decode("utf-8")
    glb = fetch_bytes(a.organ_glb, ORGAN_URL)
    u = read_sssom(fetch_bytes(a.uberon_sssom, SSSOM_BASE + "hp-uberon.sssom.tsv"))
    c = read_sssom(fetch_bytes(a.cl_sssom, SSSOM_BASE + "hp-cl.sssom.tsv"))
    organ_png, zoom = render_organ(glb, STYLE["organ"])

    FIGURES.mkdir(exist_ok=True)
    out = Path(a.out) if a.out else FIGURES / f"ftu_figure{STYLE['suffix']}"
    svg_path = out.with_suffix(".svg")
    svg_path.write_text(build(ftu, organ_png, zoom, u, c), encoding="utf-8")
    export(svg_path, out)
    print("wrote", svg_path, "(+ .png, .pdf)")


if __name__ == "__main__":
    main()

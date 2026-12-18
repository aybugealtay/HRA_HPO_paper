"""Build the files for the HPO website (HRA 2D FTU and 3D organ illustrations).

Inputs (made by notebooks/paper_numbers.ipynb and notebooks/hpo_organ_branches.ipynb):
  data/hpo_to_ftu.tsv                 HPO term -> 2D FTU
  data/hpo_to_3d-organ_branches.csv   HPO term -> 3D reference organ
  HRA 2D FTU graph.json files (crosswalk of SVG element groups to Uberon/CL terms),
  downloaded from cdn.humanatlas.io for the FTU versions named in hpo_to_ftu.tsv

Outputs (data/website/):
  hpo_hra_illustrations.json   everything the website needs, per HPO term
  ftu_svg_groups.tsv           SVG group id per Uberon/CL term, per FTU (for highlighting)

Run from the repository root:  python scripts/make_website_files.py
"""
import collections, json, re, urllib.request
from pathlib import Path
import pandas as pd

DATA = Path("data"); OUT = DATA / "website"; OUT.mkdir(exist_ok=True)
HRA_RELEASE, HPO_RELEASE = "2026-12-15", "2026-09-01"

ftu_links = pd.read_csv(DATA / "hpo_to_ftu.tsv", sep="\t", dtype=str)
organ_links = pd.read_csv(DATA / "hpo_to_3d-organ_branches.csv", dtype=str)

# --- 2D FTUs: metadata and SVG crosswalk from each FTU's graph.json --------------------------
ftus, groups = {}, []
for ftu, svg in ftu_links[["ftu", "file_url"]].drop_duplicates().itertuples(index=False):
    version = svg.split("/")[-3]
    url = f"https://cdn.humanatlas.io/digital-objects/2d-ftu/{ftu}/{version}/graph.json"
    with urllib.request.urlopen(url) as f:
        d = json.load(f)["data"][0]
    ftus[ftu] = dict(
        label=d["label"].removeprefix("An illustration of "),
        version=version,
        hra_id=f"https://purl.humanatlas.io/2d-ftu/{ftu}",
        svg=svg,
        png=next((x["file_url"] for x in d["image_file"] if x["file_url"].endswith(".png")), None),
        depicts=d.get("representation_of"),       # the structure the whole FTU shows
        organ=d.get("located_in"),
    )
    # SVG element ids can differ from the crosswalk names in case or in Illustrator's _x5F_ for "_"
    with urllib.request.urlopen(svg) as f:
        svg_ids = re.findall(r'\bid="([^"]+)"', f.read().decode("utf-8", "replace"))
    norm = lambda s: s.replace("_x5F_", "_").lower()
    by_norm = {}
    for i in svg_ids:
        by_norm.setdefault(norm(i), i)
    elems = collections.defaultdict(set)
    for n in d["illustration_node"]:
        elems[(n["representation_of"], n["node_group"])].add(n["node_name"])
    for (term, group), names in sorted(elems.items()):
        groups.append(dict(ftu=ftu, version=version, term_id=term, crosswalk_group=group,
                           svg_group=by_norm.get(norm(group)), n_elements=len(names)))
groups = pd.DataFrame(groups)
groups.to_csv(OUT / "ftu_svg_groups.tsv", sep="\t", index=False)
print("crosswalk groups found in the SVG:", int(groups.svg_group.notna().sum()), "of", len(groups))
svg_groups = groups.dropna(subset=["svg_group"]).groupby(["ftu", "term_id"]).svg_group.agg(sorted).to_dict()

def highlight(r):
    """What to highlight in the FTU for this link."""
    if r.level == "organ":
        return "none"                     # the phenotype concerns the organ that contains the FTU
    if r.object_id == ftus[r.ftu]["depicts"]:
        return "whole"                    # the phenotype concerns the structure the FTU shows
    return svg_groups.get((r.ftu, r.object_id), "whole")

ftu_links["highlight"] = ftu_links.apply(highlight, axis=1)

# --- 3D organs: models per organ --------------------------------------------------------------
models = (organ_links[["organ", "model", "sex", "side", "digital_object", "file_url"]]
          .drop_duplicates().sort_values(["organ", "sex", "side"]))
organs = {o: [dict(model=m.model, sex=m.sex, side=m.side if m.side not in ("", "nan") else None,
                   hra_id=m.digital_object, glb=m.file_url) for m in g.itertuples()]
          for o, g in models.groupby("organ")}

# --- per HPO term ------------------------------------------------------------------------------
hpo = {}
labels = dict(zip(ftu_links.subject_id, ftu_links.subject_label)) | dict(zip(organ_links.hpo_id, organ_links.hpo_label))
for t, lab in sorted(labels.items()):
    hpo[t] = dict(label=lab, ftus=[], organs=[])
for (t, ftu), g in ftu_links.groupby(["subject_id", "ftu"]):
    hpo[t]["ftus"].append(dict(ftu=ftu, via=[
        dict(term=r.object_id, label=r.object_label, ontology=r.ontology, link=r.link,
             level=r.level, highlight=r.highlight) for r in g.itertuples()]))
for (t, organ), g in organ_links.drop_duplicates(["hpo_id", "organ", "branch_root"]).groupby(["hpo_id", "organ"]):
    hpo[t]["organs"].append(dict(organ=organ, branch_roots=[
        dict(id=r.branch_root, label=r.branch_root_label) for r in g.itertuples()]))

out = dict(
    about=dict(hpo_release=HPO_RELEASE, hra_release=HRA_RELEASE,
               source="https://github.com/aybugealtay/HRA_HPO_paper", made_by="scripts/make_website_files.py"),
    ftus=ftus, organs=organs, hpo=hpo)
with open(OUT / "hpo_hra_illustrations.json", "w") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)

n_f = sum(bool(v["ftus"]) for v in hpo.values()); n_o = sum(bool(v["organs"]) for v in hpo.values())
print(f"{len(hpo):,} HPO terms: {n_f:,} with a 2D FTU, {n_o:,} with a 3D organ; "
      f"{len(ftus)} FTUs, {len(organs)} organs, {sum(map(len, organs.values()))} models")
print("highlight in FTUs:", ftu_links.highlight.map(lambda h: h if isinstance(h, str) else "svg groups").value_counts().to_dict())

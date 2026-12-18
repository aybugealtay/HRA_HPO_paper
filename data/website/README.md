# HRA illustrations for the HPO website

These files let the HPO website show, for an HPO term, the Human Reference Atlas (HRA) illustrations it relates to: **2D functional tissue unit (FTU) illustrations** (SVG) and **3D reference organs** (GLB).

Releases: HPO 2026-09-01, HRA 2026-12-15. All files are made by `scripts/make_website_files.py`.

## Files

| File | Use |
|---|---|
| `hpo_hra_illustrations.json` | **Main file.** Everything the website needs, per HPO term. |
| `ftu_svg_groups.tsv` | For each FTU, which SVG group shows which Uberon/CL term. Already used in the JSON; useful for checking. |
| `../hpo_to_ftu.tsv`, `../hpo_to_3d-organ_branches.csv` | The same links as flat tables, if a table is easier than JSON. |

## `hpo_hra_illustrations.json`

```json
{
  "about":  { "hpo_release": "2026-09-01", "hra_release": "2026-12-15", ... },
  "ftus":   { "<ftu>":   { "label", "version", "hra_id", "svg", "png", "depicts", "organ" } },
  "organs": { "<organ>": [ { "model", "sex", "side", "hra_id", "glb" } ] },
  "hpo":    { "HP:...":  { "label", "ftus": [ ... ], "organs": [ ... ] } }
}
```

6,055 HPO terms: 632 have at least one 2D FTU, 5,876 at least one 3D organ (453 both).
27 FTUs, 35 organs, 78 3D models. A term can have several FTUs and several organs.

### 2D FTUs: `hpo[term].ftus`

```json
{ "ftu": "small-intestine-villus",
  "via": [ { "term": "CL:0000097", "label": "mast cell", "ontology": "CL",
             "link": "direct", "level": "inside FTU", "highlight": ["Mast_x5F_Cell"] } ] }
```

- Get the image from `ftus[ftu].svg` (or `.png`).
- `via` says why the term is linked: the Uberon or CL term that is shown in the FTU. There can be more than one.
- `highlight` says what to highlight:
  - **list of ids**: highlight the SVG `<g>` elements with these ids. They are the ids exactly as they appear in the SVG (see "Highlighting" below).
  - **`"whole"`**: the phenotype concerns the structure the whole illustration shows (e.g. *intestinal villus*). Show it without highlighting.
  - **`"none"`**: the phenotype concerns the organ that contains the FTU (e.g. *kidney* for the nephron FTU). Show it without highlighting; it is a weaker link.
- `level`: `inside FTU` or `organ` (same meaning as above). Suggested order: show `inside FTU` links first.
- `link`: `direct` (from HPO's logical definition) or `propagated` (inherited through the HPO hierarchy). Can be shown as a small label.

### 3D organs: `hpo[term].organs`

```json
{ "organ": "kidney", "branch_roots": [ { "id": "HP:0000077", "label": "Abnormality of the kidney" } ] }
```

- The models are in `organs[organ]`: one per sex and side (e.g. kidney: female/male × left/right). Show all, or let the user choose. `side` is `null` for organs without sides.
- `branch_roots`: the term is linked to the organ because it lies under this HPO term. Can be shown as "linked via *Abnormality of the kidney*".
- Each model has `glb` (the 3D file) and `hra_id` (opens the model in the HRA).

## Notes

- All SVG, PNG and GLB files are on `cdn.humanatlas.io` and were checked to download. `hra_id` links resolve in a browser.
- **Highlighting.** Each FTU SVG has a `<g id="Crosswalk">` layer with one group per cell type or structure (e.g. `<g id="Mast_x5F_Cell">`). Its shapes are outlines with no fill and sit *behind* the drawing, so they are invisible. To highlight a group, move it to the front and give its shapes a fill. Move only the listed groups: other Crosswalk shapes have a default black fill and would show up. Tested on the small intestine villus FTU (`highlight_example.png`):

  ```js
  // svg: the inline <svg> element; ids: the "highlight" list
  const top = svg.getElementById("Crosswalk").parentNode;
  for (const id of ids) top.appendChild(svg.getElementById(id));   // bring to front
  ```
  ```css
  #Mast_x5F_Cell > * { fill: rgba(220, 0, 0, 0.45); stroke: #c00; stroke-width: 3; }
  ```
  The SVG has to be inline (fetched and inserted into the page), not in an `<img>` tag, so that it can be styled. Ids can contain `_x5F_` (how Illustrator writes `_`); use them exactly as given.
- When the HRA or HPO has a new release, rerun the notebooks and `scripts/make_website_files.py`; the JSON keeps the same structure.

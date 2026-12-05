# HRA_HPO_paper

Figures and numbers for the paper linking HPO phenotypes to Uberon / Cell Ontology terms and to Human Reference Atlas (HRA) 2D FTU illustrations.

The mappings come from [P2GX/hpo-uberon-cl-mappings](https://github.com/P2GX/hpo-uberon-cl-mappings) (SSSOM files) and are downloaded when the scripts run.

## Layout

```
scripts/     figure scripts
figures/     figure outputs (pdf, svg, png)
notebooks/   paper_numbers.ipynb: every count in Methods and Results
data/        HRA inputs (term-image-hra-links.csv, FTU SVG) and hpo_to_ftu.tsv
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium     # PNG/PDF export of the FTU figure
```

## Run

```bash
cd scripts
python make_method_figure.py                 # figures/method_figure.*   (Figure 1)
python make_coverage_figure.py               # figures/coverage_figure.* (Figure 2) + data/coverage_by_category.tsv
python make_ftu_figure.py                    # figures/ftu_figure.*          (Figure 3, grey)
python make_ftu_figure.py --style original   # figures/ftu_figure_original.* (HRA colours)
```

Numbers: open `notebooks/paper_numbers.ipynb` and run all cells.

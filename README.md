# Microplastics in Water: Structured Literature Dataset

Public data release from the UAMS microplastics literature-review project. Site: served from `docs/` via GitHub Pages.

- `data/` — CSV/XLSX dataset and data dictionary (generated)
- `docs/` — the website (plain HTML/JS, no build step)
- `build_dataset.py` — regenerates `data/` and `docs/` downloads from the pipeline's extraction results

Rebuild: `python build_dataset.py --model <final-model> --ctsp2 ../CTSP2`

This repo intentionally contains no PDFs, converted full text, or API keys.
## Licenses
- **Data** (`data/`, downloads on the site): [CC BY 4.0](LICENSE-DATA.txt), copyright UAMS Microplastics Project.
- **Code** (`build_dataset.py`, `docs/*.js|html`): [MIT](LICENSE).

The original papers remain the property of their publishers; this repo contains only extracted data points and bibliographic metadata.

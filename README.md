# Microplastics in Water: Structured Literature Dataset

Public data release from the UAMS microplastics literature-review project. Site: served from `docs/` via GitHub Pages.

- `data/` — CSV/XLSX dataset and data dictionary (generated)
- `docs/` — the website (plain HTML/JS, no build step)
- `build_dataset.py` — regenerates `data/` and `docs/` downloads from the pipeline's extraction results

Rebuild: `python build_dataset.py --model <final-model> --ctsp2 ../CTSP2`

This repo intentionally contains no PDFs, converted full text, or API keys.
Data: CC BY 4.0.

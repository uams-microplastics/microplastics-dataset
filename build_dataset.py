"""Build the public dataset from the pipeline's extraction results.

Usage (single combined run file, the normal case):
  python build_dataset.py --input ../CTSP2/extraction_run_results/full_run_gemini-3.1-pro.xlsx \
      --model "Gemini 3.1 Pro (PDF page images, via OpenRouter)" --ctsp2 ../CTSP2

Usage (legacy: one {paper}_{model}.xlsx per paper, sample data):
  python build_dataset.py --per-paper-model claude-sonnet-5 --ctsp2 ../CTSP2

Writes data/ (CSV, XLSX, data dictionary), docs/data.json and docs/ download copies.
Internal columns (cost, raw evidence quotes, file names) are dropped. DOIs are
reconciled against the OpenAlex metadata keyed by PDF file name (the file name is
the DOI), because the model sometimes returned a blank, truncated or preprint DOI.
A private corrections report is written to build_report.txt (git-ignored).
"""
import argparse, glob, json, re, sys
from pathlib import Path
import pandas as pd
import cleanup

ROOT = Path(__file__).parent
INTERNAL_COLS = ["file_name", "extraction_cost", "field_evidence"]
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")


def safe(doi):  # mirrors how PDFs are named: '/' etc. replaced with '_'
    return re.sub(r'[/<>:"\\|?*]', "_", doi.lower())


def metadata_doi_map(ctsp2: Path):
    m = {}
    paths = glob.glob(str(ctsp2 / "Metadata" / "*.json")) + glob.glob(str(ctsp2 / "mp_articles_incremental_*" / "*.json"))
    for f in paths:
        try:
            data = json.load(open(f))
        except Exception:
            continue
        for it in (data if isinstance(data, list) else data.get("results", [])):
            if isinstance(it, dict) and it.get("doi"):
                doi = re.sub(r"^https?://doi.org/", "", it["doi"]).lower()
                m[safe(doi)] = doi
    return m


def fix_dois(df, ctsp2, report):
    meta = metadata_doi_map(ctsp2)
    stems = df["file_name"].str.replace(r"\.pdf$", "", regex=True).str.lower()
    # a trailing "_pdf" copy of another file is a duplicate download
    dup = stems.str.endswith("_pdf") & stems.str.replace(r"_pdf$", "", regex=True).isin(stems)
    for fn in df.loc[dup, "file_name"]:
        report.append(f"DROPPED duplicate file: {fn}")
    df, stems = df[~dup].copy(), stems[~dup]
    for i in df.index:
        cur, md = df.at[i, "study_id"], meta.get(stems[i])
        cur_s = str(cur).strip().lower() if pd.notna(cur) else None
        if md and cur_s != md:
            report.append(f"DOI set from metadata: {df.at[i,'file_name']}: {cur!r} -> {md!r}")
            df.at[i, "study_id"] = md
        elif not md and (cur_s is None or not DOI_RE.match(cur_s)):
            report.append(f"UNRESOLVED DOI (no metadata, bad/blank study_id): {df.at[i,'file_name']}: {cur!r}")
    return df


def write_dictionary(ctsp2: Path, out: Path):
    sys.path.insert(0, str(ctsp2)); sys.path.insert(0, str(ctsp2 / "CreateStructuredData"))
    from evaluate_extraction import _data_dictionary_rows  # reads the pydantic schema
    from export_viz_data import _CATEGORY_GROUPS            # the five field groups used in the paper/evaluation
    group = {f: ("Microplastic characterization" if g == "MP characterization" else g) for g, fs in _CATEGORY_GROUPS for f in fs}
    added = {
        "extraction_model": "Model and method used to extract this row.",
        "prompt_version": "Version of the extraction prompt (frozen at 1.3 for the whole run).",
        "source_water_group": "Broad water-source category derived from source_water by keyword rules (a study can fall in several).",
    }
    choices = {"source_water_group": "Multi-select: Surface water, River / stream, Lake / reservoir, Groundwater, Tap / drinking water, Bottled water, Wastewater, Marine / coastal, Precipitation, Other"}
    rows = []
    for field, desc, opts in _data_dictionary_rows():
        if field in group:
            kind = "Extracted (free-text 'other' companion)" if field.endswith("_other") else "Extracted"
            rows.append((field, group[field], kind, desc, opts))
        else:
            rows.append((field, "Derived quality", "Derived (rule-based, not model output)", desc, opts))
    for field, desc in added.items():
        rows.append((field, "Added", "Added for provenance or search", desc, choices.get(field, "")))
    pd.DataFrame(rows, columns=["field", "group", "kind", "description", "allowed_values"]).to_csv(out, index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input"); ap.add_argument("--model", default="")
    ap.add_argument("--per-paper-model")
    ap.add_argument("--ctsp2", default=str(ROOT.parent / "CTSP2"))
    a = ap.parse_args(); ctsp2 = Path(a.ctsp2); report = []
    if a.input:
        df = pd.read_excel(a.input)
        df = fix_dois(df, ctsp2, report)
        df["extraction_model"] = a.model
    elif a.per_paper_model:
        files = sorted((ctsp2 / "extraction_run_results").glob(f"M-*_{a.per_paper_model}.xlsx"))
        df = pd.concat([pd.read_excel(f) for f in files if re.match(rf"^M-\d+_{re.escape(a.per_paper_model)}\.xlsx$", f.name)], ignore_index=True)
        df["extraction_model"] = a.per_paper_model
    else:
        sys.exit("give --input or --per-paper-model")
    df = df.drop(columns=[c for c in INTERNAL_COLS if c in df.columns])
    df, clean_report = cleanup.clean(df)  # raw model output is untouched in the pipeline repo
    report += ["", "CLEANUP"] + clean_report
    (ROOT / "data").mkdir(exist_ok=True); (ROOT / "docs").mkdir(exist_ok=True)
    df.to_csv(ROOT / "data/microplastics_dataset.csv", index=False)
    df.to_excel(ROOT / "data/microplastics_dataset.xlsx", index=False)
    (ROOT / "docs/data.json").write_text(json.dumps(json.loads(df.to_json(orient="records")), indent=1))
    write_dictionary(ctsp2, ROOT / "data/data_dictionary.csv")
    for n in ["microplastics_dataset.csv", "microplastics_dataset.xlsx", "data_dictionary.csv"]:
        (ROOT / "docs" / n).write_bytes((ROOT / "data" / n).read_bytes())
    (ROOT / "build_report.txt").write_text("\n".join(report) + "\n")
    print(f"Wrote {len(df)} papers x {len(df.columns)} columns; {len(report)} DOI corrections/flags (see build_report.txt)")


if __name__ == "__main__":
    main()

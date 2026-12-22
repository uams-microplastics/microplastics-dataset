"""Build the public dataset from pipeline extraction results.

Usage:
  python build_dataset.py --model claude-sonnet-5 [--ctsp2 ../CTSP2] [--papers M-1 M-2 ...]

Reads  <ctsp2>/extraction_run_results/{paper}_{model}.xlsx  (one row per paper)
Writes data/microplastics_dataset.{csv,xlsx}, data/data_dictionary.csv, docs/data.json
Internal columns (cost, raw evidence quotes, file names) are dropped.
"""
import argparse, json, re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
INTERNAL_COLS = ["file_name", "extraction_cost", "field_evidence"]


def find_result_files(results_dir: Path, model: str, papers):
    pat = re.compile(rf"^(M-\d+)_{re.escape(model)}\.xlsx$")
    files = {}
    for f in sorted(results_dir.glob("*.xlsx")):
        m = pat.match(f.name)
        if m and (not papers or m.group(1) in papers):
            files[m.group(1)] = f
    return files


def write_dictionary(ctsp2: Path, out: Path):
    sys.path.insert(0, str(ctsp2)); sys.path.insert(0, str(ctsp2 / "CreateStructuredData"))
    from evaluate_extraction import _data_dictionary_rows  # reads the pydantic schema
    pd.DataFrame(_data_dictionary_rows(), columns=["field", "description", "allowed_values"]).to_csv(out, index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--ctsp2", default=str(ROOT.parent / "CTSP2"))
    ap.add_argument("--papers", nargs="*")
    a = ap.parse_args()
    ctsp2 = Path(a.ctsp2)
    files = find_result_files(ctsp2 / "extraction_run_results", a.model, set(a.papers or []))
    if not files:
        sys.exit(f"No result files found for model {a.model!r}")
    df = pd.concat([pd.read_excel(f).assign(paper_id=pid) for pid, f in files.items()], ignore_index=True)
    df = df.drop(columns=[c for c in INTERNAL_COLS if c in df.columns])
    df.insert(0, "paper_id", df.pop("paper_id"))
    (ROOT / "data").mkdir(exist_ok=True)
    df.to_csv(ROOT / "data/microplastics_dataset.csv", index=False)
    df.to_excel(ROOT / "data/microplastics_dataset.xlsx", index=False)
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/data.json").write_text(json.dumps(json.loads(df.to_json(orient="records")), indent=1))
    write_dictionary(ctsp2, ROOT / "data/data_dictionary.csv")
    # docs/ is what Pages serves, so mirror the downloads there
    for n in ["microplastics_dataset.csv", "microplastics_dataset.xlsx", "data_dictionary.csv"]:
        (ROOT / "docs" / n).write_bytes((ROOT / "data" / n).read_bytes())
    print(f"Wrote {len(df)} papers x {len(df.columns)} columns")


if __name__ == "__main__":
    main()

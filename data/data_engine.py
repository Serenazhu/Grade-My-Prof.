"""Clean the college's per-term grade reports and aggregate them.

Reads every spreadsheet in data/excel, writes one cleaned CSV per term to
data/csv, then writes two aggregated files used by the web app:

    data/merged.csv        one row per instructor
    data/merged_class.csv  one row per instructor and course

Usage:
    python data/data_engine.py
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent
EXCEL_DIR = DATA_DIR / "excel"
CSV_DIR = DATA_DIR / "csv"

GRADE_COLS = ["A", "B", "C", "IPP", "D", "F", "INP", "W", "Total"]
RATE_COLS = ["Compl", "Succ."]

# The reports export with either 16 or 17 columns. In the 17-column layout the
# department code lands in one of two adjacent columns.
COLUMNS_16 = ["Division Name", "Dept", "Course", "Name", "Meth", "Succ.", "Compl",
              "A", "B", "C", "IPP", "D", "F", "INP", "W", "Total"]
COLUMNS_17 = ["Division Name", "Dept_1", "Dept_2", "Course", "Name", "Meth", "Succ.", "Compl",
              "A", "B", "C", "IPP", "D", "F", "INP", "W", "Total"]

HEADER_ROWS = 4   # report title block above the table
FOOTER_ROWS = 2   # grand-total block below the table


def clean(file_path):
    """Return one term's report as a tidy DataFrame with one row per section."""
    raw = pd.read_excel(file_path, sheet_name=0, header=None, dtype=str)
    raw = raw.iloc[HEADER_ROWS:].reset_index(drop=True)
    raw = raw.iloc[:-FOOTER_ROWS]

    if raw.shape[1] == 16:
        raw.columns = COLUMNS_16
    else:
        raw.columns = COLUMNS_17
        raw["Dept"] = raw["Dept_1"].fillna(raw["Dept_2"])
        raw = raw.drop(columns=["Dept_1", "Dept_2"])

    # Put Dept back in second position so both layouts share one schema.
    cols = raw.columns.tolist()
    cols.remove("Dept")
    cols.insert(1, "Dept")
    raw = raw[cols]

    # The column header repeats at the top of every page.
    raw = raw[raw["Course"] != "Course"]

    # Division, department and course are merged cells: filled once, blank below.
    raw = raw.ffill()
    # The reports print "-" for a count of zero.
    raw = raw.replace("-", 0)

    raw[GRADE_COLS] = raw[GRADE_COLS].apply(pd.to_numeric)
    for col in RATE_COLS:
        raw[col] = pd.to_numeric(raw[col], errors="coerce")
    raw = raw.dropna(subset=RATE_COLS)

    # Each division ends with a "Total" summary row.
    raw = raw[~raw["Division Name"].str.contains("total", case=False, na=False)]

    # PDF extraction leaves stray line breaks and irregular spacing.
    raw["Name"] = raw["Name"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    raw["Course"] = raw["Course"].astype(str).str.replace(r"\s+", "", regex=True).str.strip()

    raw = raw.drop_duplicates()

    # A fractional student count means the row was garbled in extraction.
    garbled = ((raw[["A", "B", "C"]] % 1) != 0).any(axis=1)
    raw = raw.loc[~garbled].copy()

    raw = raw[raw["Total"] != 0].copy()
    # Course codes ending in "S" are excluded.
    raw = raw[~raw["Course"].str.endswith("S")]

    return raw


def merge(all_data, group_class=False):
    """Aggregate cleaned terms per instructor, or per instructor and course.

    Grade counts are summed; completion and success rates are averaged.
    """
    group_by = ["Name", "Course"] if group_class else "Name"
    all_df = pd.concat(all_data, ignore_index=True)

    return all_df.groupby(group_by, as_index=False).agg({
        "Dept": "first",
        **{c: "sum" for c in ["A", "B", "C", "D", "F", "W", "IPP", "INP", "Total"]},
        **{c: "mean" for c in RATE_COLS},
    })


def main():
    CSV_DIR.mkdir(exist_ok=True)

    all_data = []
    for path in sorted(EXCEL_DIR.glob("*.xlsx")):
        df = clean(path)
        df.to_csv(CSV_DIR / f"{path.stem}.csv", index=False)
        all_data.append(df)
        print(f"{path.name}: {len(df)} sections")

    merge(all_data, group_class=False).to_csv(DATA_DIR / "merged.csv", index=False)
    merge(all_data, group_class=True).to_csv(DATA_DIR / "merged_class.csv", index=False)


if __name__ == "__main__":
    main()

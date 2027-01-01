"""Validate the cleaned per-term CSVs against the college's published rates.

For every section, recompute the success and completion rates from the raw
grade counts and compare them with the rates printed in the source report.
Exits with a non-zero status if any row disagrees.

Usage:
    python data/check_csv.py
"""

import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pandas as pd

CSV_DIR = Path(__file__).resolve().parent / "csv"

NUMERIC_COLS = ["A", "B", "C", "Total", "Succ.", "IPP", "D", "F", "INP", "Compl"]


def round_half_up_scalar(x, ndigits=2):
    """Round half up, as the reports do (Python's round() rounds half to even)."""
    q = Decimal("1").scaleb(-ndigits)  # ndigits=2 -> Decimal('0.01')
    return float(Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP))


def round_half_up_series(s: pd.Series, ndigits=2) -> pd.Series:
    return s.map(lambda v: round_half_up_scalar(v, ndigits))


def check(path):
    """Return (total rows, matching rows) for one cleaned term file."""
    df = pd.read_csv(path, dtype=str)
    for c in NUMERIC_COLS:
        df[c] = pd.to_numeric(df[c])

    succ_ratio = (df["A"] + df["B"] + df["C"] + df["IPP"]) / df["Total"]
    comp_ratio = (df["A"] + df["B"] + df["C"] + df["D"] + df["F"] + df["IPP"] + df["INP"]) / df["Total"]

    succ_matches = round_half_up_series(succ_ratio, 2).eq(df["Succ."])
    comp_matches = round_half_up_series(comp_ratio, 2).eq(df["Compl"])
    matches = succ_matches & comp_matches

    return len(df), int(matches.sum())


def main():
    all_ok = True
    for path in sorted(CSV_DIR.glob("*.csv")):
        total, matching = check(path)
        ok = total == matching
        all_ok = all_ok and ok
        print(f"{path.name}: {matching}/{total} rows match  {'OK' if ok else 'MISMATCH'}")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

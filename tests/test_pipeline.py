"""Tests for the cleaning, aggregation and validation scripts in data/."""

import pandas as pd
import pytest

from check_csv import check, round_half_up_scalar
from data_engine import clean, merge

HEADER = ["Division Name", "Dept", "Course", "Name", "Meth", "Succ.", "Compl",
          "A", "B", "C", "IPP", "D", "F", "INP", "W", "Total"]
BLANK = [None] * 16


def section(division, dept, course, name, succ, compl, a, b, c, d, f, w, total):
    return [division, dept, course, name, "ECC", succ, compl,
            a, b, c, "-", d, f, "-", w, total]


@pytest.fixture()
def report(tmp_path):
    """A small spreadsheet laid out like the college's exported reports."""
    rows = [
        ["Institutional Research"] + [None] * 15,   # four title rows
        BLANK, BLANK, BLANK,
        HEADER,
        section("Natural Sciences", "PHYS", "PHYS-1A", "Doe,  Jane", "0.8", "0.9", 5, 2, 1, 1, "-", 1, 10),
        # merged cells: division, department and course are blank on later rows
        section(None, None, None, "Roe,\nRichard", "0.5", "0.5", 1, "-", "-", "-", "-", 1, 2),
        HEADER,                                       # header repeated on a new page
        section(None, None, "PHYS-\n1B", "Doe, Jane", "1", "1", 4, "-", "-", "-", "-", "-", 4),
        section(None, None, "PHYS-2A", "Garbled, Row", "0.5", "0.5", "1.5", 1, 1, "-", "-", "-", 4),
        section(None, None, "PHYS-3A", "Empty, Section", "0", "0", "-", "-", "-", "-", "-", "-", "-"),
        ["Natural Sciences\nTotal"] + [None] * 4 + ["0.7", "0.8"] + [10, 2, 1, "-", 1, "-", "-", 2, 16],
        ["Grand Total"] + [None] * 15,                # two footer rows
        BLANK,
    ]
    path = tmp_path / "TERM.xlsx"
    pd.DataFrame(rows).to_excel(path, header=False, index=False)
    return path


def test_clean_keeps_only_real_sections(report):
    df = clean(report)
    assert df["Name"].tolist() == ["Doe, Jane", "Roe, Richard", "Doe, Jane"]


def test_clean_fills_merged_cells_and_normalises_text(report):
    df = clean(report)
    assert df["Dept"].tolist() == ["PHYS", "PHYS", "PHYS"]
    assert df["Course"].tolist() == ["PHYS-1A", "PHYS-1A", "PHYS-1B"]


def test_clean_treats_dash_as_zero(report):
    df = clean(report)
    assert df["F"].tolist() == [0, 0, 0]
    assert df["Total"].tolist() == [10, 2, 4]


def test_clean_handles_17_column_layout(report, tmp_path):
    raw = pd.read_excel(report, header=None)
    raw.insert(1, "extra", None)          # department can land in either column
    wide = tmp_path / "WIDE.xlsx"
    raw.to_excel(wide, header=False, index=False)

    df = clean(wide)
    assert df.columns.tolist() == HEADER
    assert df["Dept"].tolist() == ["PHYS", "PHYS", "PHYS"]


def test_merge_per_instructor(report):
    merged = merge([clean(report)])
    jane = merged[merged["Name"] == "Doe, Jane"].iloc[0]
    assert len(merged) == 2
    assert jane["A"] == 9
    assert jane["Total"] == 14
    assert jane["Succ."] == pytest.approx(0.9)   # mean of 0.8 and 1.0


def test_merge_per_instructor_and_course(report):
    merged = merge([clean(report)], group_class=True)
    assert len(merged) == 3
    assert set(merged[merged["Name"] == "Doe, Jane"]["Course"]) == {"PHYS-1A", "PHYS-1B"}


@pytest.mark.parametrize("value, expected", [(0.125, 0.13), (0.675, 0.68), (0.5, 0.5), (0.994, 0.99)])
def test_round_half_up(value, expected):
    assert round_half_up_scalar(value) == expected


def test_check_counts_rows_matching_published_rates(report, tmp_path):
    csv_path = tmp_path / "TERM.csv"
    clean(report).to_csv(csv_path, index=False)
    assert check(csv_path) == (3, 3)

    df = pd.read_csv(csv_path)
    df.loc[0, "Succ."] = 0.42                    # no longer agrees with the grade counts
    df.to_csv(csv_path, index=False)
    assert check(csv_path) == (3, 2)

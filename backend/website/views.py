from pathlib import Path

import pandas as pd
from flask import Blueprint, redirect, render_template, request, url_for

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

# Slices at or below this share are left off the pie charts to keep them readable.
MIN_SLICE_PCT = 1.0


def _load(filename):
    df = pd.read_csv(DATA_DIR / filename)
    df["Name"] = df["Name"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    return df


# The datasets are small, so they are loaded once at startup and served from memory.
df = _load("merged.csv")                    # one row per instructor
df_with_course = _load("merged_class.csv")  # one row per instructor and course

views = Blueprint('views', __name__)


def _chart_data(counts, total):
    """Convert grade counts to percentages of total, dropping tiny slices."""
    if not total:
        return {}
    shares = {label: count / total * 100 for label, count in counts.items()}
    return {label: round(pct, 1) for label, pct in shares.items() if pct > MIN_SLICE_PCT}


def _count(row, column):
    return int(row.get(column, 0))


@views.route('/')
def home():
    return render_template(
        "index.html",
        names=df["Name"].tolist(),
        not_found=request.args.get("not_found", ""),
    )


@views.route("/professor")
def professor():
    name = request.args.get("name", "").strip()
    sub = df[df["Name"] == name]
    if sub.empty:
        return redirect(url_for("views.home", not_found=name))

    row = sub.iloc[0]
    total = _count(row, "Total")

    chart = _chart_data({
        "A": row.get("A", 0),
        "B": row.get("B", 0),
        "C": row.get("C", 0),
        "D": row.get("D", 0),
        "F": row.get("F", 0),
        "W": row.get("W", 0),
        "IP": row.get("IPP", 0) + row.get("INP", 0),  # in progress
    }, total)

    bars = [
        ("A", _count(row, "A")),
        ("B", _count(row, "B")),
        ("C", _count(row, "C")),
        ("D&F", _count(row, "D") + _count(row, "F")),
        ("W", _count(row, "W")),
    ]

    course_cards = []
    for _, r in df_with_course[df_with_course["Name"] == name].iterrows():
        c_total = _count(r, "Total")
        counts = {
            "A": _count(r, "A"),
            "B": _count(r, "B"),
            "C": _count(r, "C"),
            "D+F": _count(r, "D") + _count(r, "F"),
            "W": _count(r, "W"),
        }
        in_progress = _count(r, "IPP") + _count(r, "INP")
        course_cards.append({
            "course": r["Course"],
            "total": c_total,
            "counts": counts,
            "chart": _chart_data({**counts, "IP": in_progress}, c_total),
        })

    return render_template(
        "professor.html",
        name=name,
        dept=row["Dept"],
        chart=chart,
        bars=bars,
        total_cnt=total,
        course_cards=course_cards,
    )

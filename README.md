# Grade My Prof

**Look up any El Camino College instructor and see how their students actually did: grade distribution, withdrawal rate, and a per-course breakdown.**

Students picking classes usually rely on opinion sites. The college already publishes the real numbers, but only as long PDF reports, one per term, that nobody reads. I turned two years of those reports into a searchable web app.

![Search page with name autocomplete](docs/search.png)

![Instructor page with overall grade distribution and student counts](docs/professor.png)

![Per-course breakdown opened for one course](docs/course.png)

## What it does

- **Search with autocomplete** across 980 instructors.
- **Instructor page** with an overall grade distribution (A / B / C / D / F / W / in progress) and raw student counts.
- **Per-course breakdown** for each of 2,832 instructor–course pairs, so you can see how the same instructor's results differ between, say, an intro course and an advanced one.

## By the numbers

| | |
| --- | --- |
| Terms covered | 8 (Summer 2023 – Spring 2025) |
| Section records cleaned | 8,132 |
| Records passing validation | 8,132 (100%) |
| Instructors | 980 |
| Departments | 77 |
| Student enrollments represented | 264,855 |

## How it works

```
College PDF reports ──▶ Excel ──▶ data_engine.py ──▶ per-term CSVs ──▶ merged.csv / merged_class.csv ──▶ Flask app
                                        │
                                  check_csv.py (validates every row)
```

### 1. Data pipeline ([data/data_engine.py](data/data_engine.py))

The source reports are formatted for printing, not for analysis, so most of the work in this project is cleaning. The pipeline handles:

- **Inconsistent layouts.** Some terms export with 16 columns and some with 17 (the department lands in one of two columns). The pipeline detects which layout it has and normalises both to one schema.
- **Page artifacts.** Column headers repeat on every page, and each division ends with a "Total" summary row. Both are stripped so they are not counted as sections.
- **Merged cells.** Division, department, and course appear once and are blank on the rows below. These are forward-filled.
- **Text damage from PDF extraction.** Names and course codes arrive with stray line breaks and irregular spacing (`"Van      Biezen,\nMichel"`). Whitespace is normalised so the same person always matches across terms.
- **Corrupted rows.** Rows where a student count is not a whole number are dropped, along with empty sections and duplicates.

Cleaned terms are then aggregated twice with pandas: once per instructor, once per instructor and course.

### 2. Validation ([data/check_csv.py](data/check_csv.py))

A cleaning bug here would quietly misrepresent a real person's record, so every row is checked against the college's own figures. The script recomputes each section's success rate and completion rate from the raw grade counts and compares the result with the rate printed in the report.

Matching exactly required using decimal half-up rounding instead of Python's default banker's rounding. All 8,132 rows match.

### 3. Web app ([backend/](backend/))

- **Flask** with an application factory and a blueprint.
- **Server-rendered Jinja templates** styled with Bootstrap 5.
- **Chart.js** for the charts. Per-course charts render only when their accordion panel is opened, so a page for an instructor with many courses loads without drawing dozens of hidden charts.
- **No database.** The two aggregated CSVs are about 320 KB combined and are loaded into memory once at startup. Every request is an in-memory lookup.
- **Deployment.** Runs under gunicorn on Render, with a `/healthz` endpoint for health checks. Configuration such as `SECRET_KEY` comes from environment variables.

### 4. Tests and CI ([tests/](tests/))

- **Pipeline tests** build a small spreadsheet with the same quirks as the real reports (repeated headers, merged cells, total rows, garbled rows, both column layouts) and check that cleaning and aggregation handle each one.
- **App tests** cover every route, including the not-found redirect and HTML escaping of user input.
- **GitHub Actions** runs the tests and the dataset validation on every push and pull request.

## Tech stack

Python · pandas · Flask · Jinja2 · Bootstrap 5 · Chart.js · pytest · GitHub Actions · gunicorn · Render

## Run it locally

Requires Python 3.11+.

```bash
git clone https://github.com/Serenazhu/Grade-My-Prof.
cd Grade-My-Prof.
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cd backend
python main.py        # http://127.0.0.1:5000
```

For production, set a `SECRET_KEY` environment variable (see [.env.example](.env.example)) and start with:

```bash
gunicorn --chdir backend main:app
```

### Run the tests

```bash
pip install -r requirements-dev.txt
pytest
```

### Rebuild the dataset

```bash
python data/data_engine.py   # Excel -> cleaned per-term CSVs -> merged CSVs
python data/check_csv.py     # verify every row against the published rates
```

## Project structure

```
backend/
  main.py                  entry point
  website/
    __init__.py            app factory, health check
    views.py               routes and chart data
    templates/             Jinja templates
    static/                CSS
data/
  pdf/                     original reports from the college
  excel/                   reports converted to spreadsheets
  csv/                     cleaned data, one file per term
  merged.csv               one row per instructor
  merged_class.csv         one row per instructor and course
  data_engine.py           cleaning and aggregation pipeline
  check_csv.py             validation
tests/                     pytest suite for the app and the pipeline
notebooks/
  exploration.ipynb        early data exploration
.github/workflows/ci.yml   tests and data validation on every push
```

## What I'd build next

- Automate the PDF-to-table step so a new term can be added with one command.
- Term-by-term trends on each instructor page.
- Browse by course, to compare everyone who teaches it.
- Label each instructor with the department they teach most in. Today an instructor who teaches in several departments is labelled with the first one the pipeline sees.

## Data source and disclaimer

All data comes from the public success and completion reports published by [El Camino College Institutional Research](https://www.elcamino.edu/about/institutional-research/reports-and-briefs.php). This is an independent student project and is not affiliated with or endorsed by the college. Grade distributions depend on the course, the term, and who enrols, and are not a measure of teaching quality.

## Author

**Serena Zhu** · [GitHub](https://github.com/Serenazhu)

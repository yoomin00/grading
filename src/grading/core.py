from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ["sid", "name", "dept", "mid", "fin", "absent", "hw"]
RESULT_COLUMNS = REQUIRED_COLUMNS + ["att", "total", "rank", "grade"]
GRADE_ORDER = ["A", "B", "C", "F"]


def calculate_grades(students: pd.DataFrame) -> pd.DataFrame:
    """Calculate attendance, total, stable ordinal rank, and capped grade bands."""
    missing = set(REQUIRED_COLUMNS) - set(students.columns)
    if missing:
        raise ValueError(f"필수 컬럼이 없습니다: {', '.join(sorted(missing))}")

    result = students[REQUIRED_COLUMNS].copy().reset_index(drop=True)
    for column in ("mid", "fin", "absent", "hw"):
        result[column] = pd.to_numeric(result[column], errors="raise")
    result["sid"] = result["sid"].astype(str)
    result["name"] = result["name"].astype(str)
    result["dept"] = result["dept"].astype(str)
    result["att"] = result["absent"].map(
        lambda count: 10 if count <= 1 else 8 if count <= 3 else 6 if count <= 5 else 0
    )
    result["total"] = result[["mid", "fin", "att", "hw"]].sum(axis=1)

    ranked = result.assign(_input_order=range(len(result))).sort_values(
        ["total", "_input_order"], ascending=[False, True], kind="stable"
    )
    ranked["rank"] = range(1, len(ranked) + 1)
    count = len(ranked)
    a_limit = int(count * 0.30)
    b_limit = int(count * 0.70)
    c_limit = int(count * 0.95)

    def assign_grade(row: pd.Series) -> str:
        if row["att"] == 0 or row["hw"] == 0:
            return "F"
        if row["rank"] <= a_limit:
            return "A"
        if row["rank"] <= b_limit:
            return "B"
        if row["rank"] <= c_limit:
            return "C"
        return "F"

    ranked["grade"] = ranked.apply(assign_grade, axis=1)
    return ranked.sort_values("_input_order").drop(columns="_input_order").reset_index(drop=True)[
        RESULT_COLUMNS
    ]


def read_student_file(path: str | Path) -> pd.DataFrame:
    """Read a CSV or Excel roster, preserving student IDs as text where possible."""
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix == ".csv":
        raw = pd.read_csv(source, dtype={"sid": str})
    elif suffix in {".xlsx", ".xls", ".xlsm"}:
        raw = pd.read_excel(source)
    else:
        raise ValueError("지원하는 입력 형식은 CSV, XLSX, XLS, XLSM입니다.")
    missing = set(REQUIRED_COLUMNS) - set(raw.columns)
    if missing:
        raise ValueError(f"필수 컬럼이 없습니다: {', '.join(sorted(missing))}")
    raw["sid"] = raw["sid"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(8)
    return raw[REQUIRED_COLUMNS]


def initialize_database(
    db_path: str | Path | None = None, source_path: str | Path | None = None
) -> pd.DataFrame:
    """Load saved students, creating/repopulating the SQLite table if needed."""
    project_root = Path(__file__).resolve().parents[2]
    db_file = Path(db_path) if db_path else project_root / "stat2030.db"
    source_file = Path(source_path) if source_path else project_root / "data" / "scr.csv"
    db_file.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_file) as connection:
        table_exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='students'"
        ).fetchone()
        row_count = (
            connection.execute("SELECT COUNT(*) FROM students").fetchone()[0]
            if table_exists
            else 0
        )
        if row_count == 0:
            calculated = calculate_grades(read_student_file(source_file))
            calculated.to_sql("students", connection, if_exists="replace", index=False)
        return pd.read_sql_query("SELECT * FROM students ORDER BY rowid", connection)


def search_students(
    students: pd.DataFrame, sid: str = "", name: str = ""
) -> pd.DataFrame:
    """Filter by exact student ID and/or case-insensitive name substring."""
    matches = pd.Series(True, index=students.index)
    if sid.strip():
        matches &= students["sid"].astype(str).eq(sid.strip())
    if name.strip():
        matches &= students["name"].astype(str).str.contains(
            name.strip(), case=False, regex=False, na=False
        )
    return students.loc[matches].copy()

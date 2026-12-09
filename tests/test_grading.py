import pandas as pd

from grading.core import calculate_grades, initialize_database, read_student_file, search_students


def sample_students() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"sid": "10000001", "name": "가온", "dept": "컴퓨터", "mid": 40, "fin": 40, "absent": 0, "hw": 10},
            {"sid": "10000002", "name": "나래", "dept": "수학", "mid": 39, "fin": 38, "absent": 2, "hw": 10},
            {"sid": "10000003", "name": "다온", "dept": "물리", "mid": 38, "fin": 37, "absent": 4, "hw": 10},
            {"sid": "10000004", "name": "라온", "dept": "컴퓨터", "mid": 5, "fin": 5, "absent": 6, "hw": 10},
            {"sid": "10000005", "name": "마루", "dept": "수학", "mid": 4, "fin": 4, "absent": 0, "hw": 0},
            {"sid": "10000006", "name": "바다", "dept": "물리", "mid": 35, "fin": 34, "absent": 0, "hw": 10},
            {"sid": "10000007", "name": "사랑", "dept": "컴퓨터", "mid": 34, "fin": 33, "absent": 0, "hw": 10},
            {"sid": "10000008", "name": "아름", "dept": "수학", "mid": 33, "fin": 32, "absent": 0, "hw": 10},
            {"sid": "10000009", "name": "자람", "dept": "물리", "mid": 32, "fin": 31, "absent": 0, "hw": 10},
            {"sid": "10000010", "name": "차오름", "dept": "컴퓨터", "mid": 31, "fin": 30, "absent": 0, "hw": 10},
        ]
    )


def test_attendance_score_uses_absence_thresholds_and_total_is_calculated():
    result = calculate_grades(sample_students())
    assert result["att"].tolist() == [10, 8, 6, 0, 10, 10, 10, 10, 10, 10]
    assert result.loc[0, "total"] == 100
    assert result.loc[3, "total"] == 20


def test_rank_and_grade_quotas_are_stable_and_exceptions_are_always_f():
    students = sample_students()
    students.loc[0, ["mid", "fin"]] = [39, 39]
    students.loc[1, ["mid", "fin"]] = [40, 40]  # equal total: earlier input wins
    result = calculate_grades(students)
    assert result.loc[0, "total"] == result.loc[1, "total"]
    assert sorted(result["rank"].tolist()) == list(range(1, 11))
    assert result.loc[0, "rank"] < result.loc[1, "rank"]
    assert result["grade"].value_counts().to_dict() == {"A": 3, "B": 4, "C": 1, "F": 2}
    assert result.loc[3, "grade"] == "F"  # attendance exception
    assert result.loc[4, "grade"] == "F"  # zero homework exception


def test_attendance_threshold_boundaries_are_inclusive():
    students = sample_students().iloc[:7].copy()
    students["absent"] = list(range(7))
    result = calculate_grades(students)
    assert result["att"].tolist() == [10, 10, 8, 8, 6, 6, 0]


def test_csv_and_excel_inputs_and_empty_database_initialization(tmp_path):
    source = tmp_path / "scr.csv"
    workbook = tmp_path / "scr.xlsx"
    sample_students().to_csv(source, index=False)
    excel_students = sample_students()
    excel_students.loc[0, "sid"] = "1234567"
    excel_students.to_excel(workbook, index=False)
    assert read_student_file(source).shape == (10, 7)
    assert read_student_file(workbook).shape == (10, 7)
    assert read_student_file(workbook).loc[0, "sid"] == "01234567"

    database = tmp_path / "stat2030.db"
    first_load = initialize_database(database, source)
    assert first_load.shape == (10, 11)
    assert first_load["rank"].min() == 1
    source.write_text("sid,name,dept,mid,fin,absent,hw" + chr(10) + "10000099,새학생,수학,30,30,0,10" + chr(10))
    second_load = initialize_database(database, source)
    assert second_load["sid"].tolist() == first_load["sid"].tolist()


def test_search_supports_student_id_name_and_both_filters():
    result = calculate_grades(sample_students())
    assert search_students(result, sid="10000001")["name"].tolist() == ["가온"]
    assert search_students(result, name="가온")["sid"].tolist() == ["10000001"]
    assert search_students(result, sid="10000001", name="가온").shape[0] == 1
    assert search_students(result, name="없는이름").empty


def test_name_search_keeps_duplicate_names_as_separate_choices():
    students = sample_students()
    students.loc[1, "name"] = students.loc[0, "name"]
    result = calculate_grades(students)
    matches = search_students(result, name="가온")
    assert matches["sid"].tolist() == ["10000001", "10000002"]

from pathlib import Path
import sqlite3

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_lookup_displays_one_student_and_completion_resets_search():
    app = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
    assert not app.exception
    app.text_input(key="sid_input").set_value("20260001")
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["searched"] is True
    assert app.session_state["matches"].iloc[0]["sid"] == "20260001"
    assert any("조회 결과" in element.value for element in app.subheader)

    app.button[1].click().run()
    assert app.text_input(key="sid_input").value == ""
    assert app.session_state["searched"] is False
    assert any("총점 분포" in element.value for element in app.subheader)


def test_duplicate_name_lookup_offers_separate_student_choices():
    database = APP_PATH.parent / "stat2030.db"
    with sqlite3.connect(database) as connection:
        original_name = connection.execute(
            "SELECT name FROM students WHERE sid = ?", ("20260002",)
        ).fetchone()[0]
        first_name = connection.execute(
            "SELECT name FROM students WHERE sid = ?", ("20260001",)
        ).fetchone()[0]
        connection.execute("UPDATE students SET name = ? WHERE sid = ?", (first_name, "20260002"))

    try:
        app = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
        app.text_input(key="name_input").set_value(first_name)
        app.button[0].click().run()
        assert not app.exception
        assert len(app.selectbox[0].options) == 2
        selected_option = app.selectbox[0].options[1]
        app.selectbox[0].set_value(selected_option).run()
        assert app.dataframe[-1].value.shape == (1, 9)
        assert app.dataframe[-1].value.iloc[0]["학번"] == "20260002"
    finally:
        with sqlite3.connect(database) as connection:
            connection.execute("UPDATE students SET name = ? WHERE sid = ?", (original_name, "20260002"))


def test_lookup_reports_missing_students_and_blank_search():
    app = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
    app.text_input(key="name_input").set_value("존재하지않는학생")
    app.button[0].click().run()
    assert app.session_state["search_error"] == "해당 학생을 찾을 수 없습니다."

    app.button[0].click().run()
    app.text_input(key="sid_input").set_value("")
    app.text_input(key="name_input").set_value("")
    app.button[0].click().run()
    assert app.session_state["search_error"] == "학번 또는 이름을 입력해 주세요."

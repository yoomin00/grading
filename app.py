from __future__ import annotations

import random

import pandas as pd
import streamlit as st

from grading.core import GRADE_ORDER, initialize_database, search_students

MESSAGES = {
    "A": [
        "탁월한 성과예요! 꾸준한 노력이 빛났습니다.",
        "멋진 결과입니다. 지금의 학습 습관을 이어가세요!",
        "정말 잘했어요. 깊이 있는 이해가 돋보입니다.",
        "훌륭합니다! 다음 단계에서도 좋은 활약을 기대할게요.",
        "최고의 집중력이 만든 결과예요. 스스로를 자랑스러워하세요!",
    ],
    "B": [
        "좋은 성과예요! 조금만 더 다듬으면 더 큰 성장을 할 수 있어요.",
        "탄탄하게 잘 해냈어요. 다음 목표도 충분히 이룰 수 있습니다.",
        "수고 많았어요! 꾸준함을 이어가며 한 단계 더 도전해 봅시다.",
        "좋은 흐름입니다. 강점을 살리면 더 좋은 결과가 기다릴 거예요.",
        "잘했어요! 이번 경험을 바탕으로 다음에는 더 도약해 봐요.",
    ],
    "C": [
        "수고 많았어요. 배운 내용을 차근차근 복습하면 더 좋아질 거예요.",
        "한 학기 동안 노력했어요! 다음에는 작은 목표부터 세워 봅시다.",
        "괜찮아요. 부족했던 부분을 찾은 것만으로도 좋은 출발입니다.",
        "꾸준히 쌓아가면 분명 성장할 수 있어요. 다음 도전을 응원합니다.",
        "이번 결과를 발판 삼아, 다음에는 한 걸음 더 나아가 봐요!",
    ],
    "F": [
        "이번 결과가 전부는 아니에요. 충분히 다시 시작할 수 있습니다.",
        "고생 많았어요. 부족한 부분을 하나씩 채우며 다시 도전해 봐요.",
        "괜찮습니다. 쉬어가도 좋아요. 다음 기회를 응원할게요.",
        "한 번의 결과로 가능성을 정할 수 없어요. 다시 도전할 수 있어요!",
        "이번 경험을 바탕으로 새롭게 시작해 봅시다. 응원하고 있어요.",
    ],
}


def reset_lookup() -> None:
    for key in ("searched", "matches", "message", "message_sid", "search_error", "sid_input", "name_input", "student_choice"):
        st.session_state.pop(key, None)


def main() -> None:
    st.set_page_config(page_title="STAT2030 성적 조회", page_icon="📊", layout="wide")
    st.title("STAT2030 성적 조회")

    try:
        students = initialize_database()
    except (FileNotFoundError, ValueError, OSError) as error:
        st.error(f"성적 데이터를 불러오지 못했습니다: {error}")
        st.stop()

    state_defaults = {
        "searched": False,
        "matches": None,
        "message": None,
        "message_sid": None,
        "search_error": None,
    }
    for key, value in state_defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    if not st.session_state.searched:
        st.subheader("성적 분포")
        counts = students["grade"].value_counts().reindex(GRADE_ORDER, fill_value=0)
        distribution = pd.DataFrame(
            {
                "등급": GRADE_ORDER,
                "인원": [int(counts[grade]) for grade in GRADE_ORDER],
                "비율(%)": [round(float(counts[grade]) / len(students) * 100, 1) for grade in GRADE_ORDER],
            }
        )
        chart_col, table_col = st.columns([2, 1])
        with chart_col:
            st.bar_chart(distribution, x="등급", y="인원", color="#4C78A8")
        with table_col:
            st.dataframe(distribution, hide_index=True, width="stretch")

        st.subheader("총점 분포")
        histogram = pd.cut(students["total"], bins=10, include_lowest=True).value_counts().sort_index()
        histogram_frame = pd.DataFrame(
            {"점수 구간": histogram.index.astype(str), "인원": histogram.to_numpy()}
        )
        st.bar_chart(histogram_frame, x="점수 구간", y="인원", color="#F58518")

    with st.form("student_lookup"):
        col_sid, col_name = st.columns(2)
        with col_sid:
            sid = st.text_input("학번", key="sid_input", placeholder="8자리 학번")
        with col_name:
            name = st.text_input("이름", key="name_input", placeholder="이름 또는 일부")
        submitted = st.form_submit_button("조회")

    if submitted:
        if not sid.strip() and not name.strip():
            st.session_state.search_error = "학번 또는 이름을 입력해 주세요."
            st.session_state.matches = None
        else:
            matches = search_students(students, sid=sid, name=name)
            st.session_state.matches = matches
            st.session_state.search_error = None if not matches.empty else "해당 학생을 찾을 수 없습니다."
            st.session_state.message = (
                random.choice(MESSAGES[matches.iloc[0]["grade"]]) if len(matches) == 1 else None
            )
            st.session_state.message_sid = matches.iloc[0]["sid"] if len(matches) == 1 else None
        st.session_state.searched = True
        st.rerun()

    if st.session_state.searched:
        if st.session_state.search_error:
            st.info(st.session_state.search_error)
        elif st.session_state.matches is not None and not st.session_state.matches.empty:
            matches = st.session_state.matches
            if len(matches) > 1:
                options = [
                    f"{row.name} · {row.sid} · {row.dept}"
                    for row in matches.itertuples(index=False)
                ]
                selected = st.selectbox("동명이인 목록에서 학생을 선택하세요", options, key="student_choice")
                student = matches.iloc[options.index(selected)]
                if st.session_state.message_sid != student["sid"]:
                    st.session_state.message = random.choice(MESSAGES[student["grade"]])
                    st.session_state.message_sid = student["sid"]
            else:
                student = matches.iloc[0]

            result = pd.DataFrame(
                [
                    {
                        "학번": student["sid"],
                        "이름": student["name"],
                        "중간": student["mid"],
                        "기말": student["fin"],
                        "출석": student["att"],
                        "과제": student["hw"],
                        "총점": student["total"],
                        "순위": student["rank"],
                        "등급": student["grade"],
                    }
                ]
            )
            st.subheader("조회 결과")
            st.dataframe(result, hide_index=True, width="stretch")
            st.success(st.session_state.message)

        st.button("조회 완료", on_click=reset_lookup)


if __name__ == "__main__":
    main()

# STAT2030 성적 조회 시스템

CSV/Excel 성적 파일을 Pandas로 계산해 SQLite에 저장하고, Streamlit 대시보드에서 분포 및 학생별 결과를 조회합니다. 외부 API나 API 키는 사용하지 않습니다.

## 실행

WSL2 Ubuntu의 프로젝트 디렉터리에서 실행합니다.

```bash
cd ~/prj/grading
uv sync
uv run streamlit run app.py
```

브라우저에서 `http://localhost:8501`에 접속합니다. `stat2030.db`가 없거나 `students` 테이블이 비어 있으면 `data/scr.csv`를 읽어 계산한 뒤 자동 생성합니다. CSV와 `.xlsx`, `.xls`, `.xlsm` 입력을 지원합니다. 원본 입력 파일의 필수 컬럼은 `sid, name, dept, mid, fin, absent, hw`입니다.

연습용 `data/scr.csv`에는 가상 학생 100명이 있습니다. 결석 6회 이상인 학생 7명과 과제 0점인 학생 5명을 포함합니다.

## 계산 규칙

- 출석점수: 결석 0~1회 10점, 2~3회 8점, 4~5회 6점, 6회 이상 0점
- 총점: 중간 + 기말 + 출석점수 + 과제
- 순위: 총점 내림차순이며, 동점이면 원본 파일에서 먼저 나온 학생이 앞섭니다.
- 등급 구간은 전체 인원의 30%, 70%, 95%를 내림한 순위 인원으로 계산합니다. 예외 F 학생도 순위에 포함됩니다. 출석점수 또는 과제점수가 0점이면 구간과 관계없이 F이므로 각 등급의 실제 인원은 상한보다 적을 수 있습니다.

## 테스트

```bash
uv run pytest -q
```

## SQLite 데이터 확인

SQLite CLI가 설치되어 있으면 다음처럼 확인합니다.

```bash
sqlite3 stat2030.db
.tables
.schema students
SELECT sid, name, total, rank, grade FROM students ORDER BY rank LIMIT 10;
.quit
```

Python으로 확인하려면:

```bash
uv run python -c 'import sqlite3; print(*sqlite3.connect("stat2030.db").execute("SELECT sid, name, total, rank, grade FROM students ORDER BY rank LIMIT 10"), sep="\n")'
```

import streamlit as st  # 화면(웹페이지)을 만드는 라이브러리
import pandas as pd  # 표 형태 데이터를 다루는 라이브러리

# 페이지 기본 설정: 탭 제목과 넓은 화면(wide) 사용
st.set_page_config(page_title="매출 현황", layout="wide")

DATA_FILE = "sales_sample.csv"  # 불러올 데이터 파일 이름
REQUIRED_COLUMNS = ["date", "region", "category", "sales", "quantity"]  # 꼭 있어야 하는 열


# 데이터 불러오기 함수
# @st.cache_data: 처음 한 번만 파일을 읽고, 그 결과를 기억해 두었다가 다음부터는 바로 꺼내 씀
# (오류가 나면 기억하지 않으므로, 파일을 고친 뒤 새로고침하면 다시 읽음)
@st.cache_data
def load_data(file_name):
    df = pd.read_csv(
        file_name,
        encoding="utf-8-sig",  # 파일 맨 앞의 보이지 않는 표시(BOM) 때문에 첫 열 이름이 깨지지 않게 함
    )
    df.columns = df.columns.str.strip()  # 열 이름 앞뒤의 불필요한 공백 제거 (" sales" → "sales")
    return df


# 제목과 캡션(작은 설명 글): 오류가 나도 제목은 보이도록 데이터보다 먼저 표시
st.title("영업팀 매출 현황")
st.caption("데이터 기준: 2026년 1~10월")

# ===== 안전장치 1: 파일 읽기 =====
try:  # try: 일단 실행해 보고, 문제가 생기면 아래 except로 넘어감
    df = load_data(DATA_FILE)
except FileNotFoundError:  # 파일이 없을 때
    st.error(
        f"데이터 파일 '{DATA_FILE}'을(를) 찾을 수 없습니다.\n\n"
        f"- 파일 이름이 정확히 '{DATA_FILE}'인지 확인해 주세요.\n"
        "- 파일이 app.py와 같은 폴더에 있는지 확인해 주세요.\n"
        "- 터미널에서 그 폴더로 이동한 뒤 `streamlit run app.py`로 실행해 주세요."
    )
    st.stop()  # 아래 코드는 실행하지 않고 여기서 멈춤
except pd.errors.EmptyDataError:  # 파일은 있지만 내용이 비어 있을 때
    st.error(f"데이터 파일 '{DATA_FILE}'이(가) 비어 있습니다. 파일 내용을 확인해 주세요.")
    st.stop()
except Exception as e:  # 그 밖의 읽기 문제 (인코딩 깨짐, 형식 오류 등)
    st.error(f"데이터 파일 '{DATA_FILE}'을(를) 읽는 중 문제가 생겼습니다. 파일 형식을 확인해 주세요.\n\n(상세: {e})")
    st.stop()

# ===== 안전장치 2: 필요한 열이 모두 있는지 확인 =====
missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]  # 없는 열만 모음
if missing_columns:  # 목록이 비어 있지 않으면 (= 없는 열이 하나라도 있으면)
    st.error(
        f"데이터 파일에 필요한 열이 없습니다: {', '.join(missing_columns)}\n\n"
        f"- 필요한 열: {', '.join(REQUIRED_COLUMNS)}\n"
        f"- 현재 파일의 열: {', '.join(map(str, df.columns))}"
    )
    st.stop()

# ===== 안전장치 3: 값 형식 정리 =====
# errors="coerce": 날짜·숫자로 바꿀 수 없는 값은 오류 대신 빈칸(NaT/NaN)으로 만듦
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["sales"] = pd.to_numeric(df["sales"], errors="coerce")
df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
# 지역·카테고리 빈칸은 '(미입력)'으로 채우고 모두 글자로 맞춤 (정렬할 때 오류 방지)
df["region"] = df["region"].fillna("(미입력)").astype(str)
df["category"] = df["category"].fillna("(미입력)").astype(str)

# 날짜나 매출이 잘못된 행은 계산에서 빼고, 몇 건 뺐는지 알려 줌
bad_rows = df["date"].isna() | df["sales"].isna()  # 날짜 또는 매출이 빈칸인 행 (|: 또는)
if bad_rows.sum() > 0:
    st.warning(f"날짜 또는 매출 값이 잘못된 {bad_rows.sum():,}건은 제외하고 보여 줍니다.")
    df = df[~bad_rows]  # ~: True/False를 뒤집음 → 잘못되지 않은 행만 남김

if len(df) == 0:  # 남은 데이터가 하나도 없으면
    st.error("사용할 수 있는 데이터가 없습니다. 데이터 파일의 내용을 확인해 주세요.")
    st.stop()

# ===== 왼쪽 사이드바: 조건(필터) 선택 =====
st.sidebar.header("조건 선택")

# 1) 지역: 여러 개 선택 가능, 처음에는 전체 지역이 선택된 상태
region_list = sorted(df["region"].unique())  # 지역 이름을 중복 없이 뽑아 가나다순 정렬
selected_regions = st.sidebar.multiselect("지역", region_list, default=region_list)

# 2) 카테고리: 드롭다운에서 하나 선택, 맨 앞에 '전체' 추가
category_list = ["전체"] + sorted(df["category"].unique())
selected_category = st.sidebar.selectbox("카테고리", category_list)

# 3) 기간: 시작일~종료일을 고르는 슬라이더
min_date = df["date"].min().date()  # 데이터의 가장 이른 날짜 (.date(): 시간 빼고 날짜만)
max_date = df["date"].max().date()  # 데이터의 가장 늦은 날짜
if min_date < max_date:
    start_date, end_date = st.sidebar.slider(
        "기간",
        min_value=min_date,
        max_value=max_date,
        value=(min_date, max_date),  # 값을 2개 주면 양쪽 끝을 움직이는 범위 슬라이더가 됨
        format="YYYY-MM-DD",  # 슬라이더에 날짜를 보여 주는 모양
    )
else:  # 데이터가 하루치뿐이면 슬라이더를 만들 수 없으므로 날짜만 안내
    start_date, end_date = min_date, max_date
    st.sidebar.caption(f"기간: {min_date} (하루치 데이터만 있습니다)")

# ===== 조건으로 데이터 걸러내기 → filtered =====
is_region = df["region"].isin(selected_regions)  # 선택한 지역 목록 안에 있는지 (True/False)
if selected_category == "전체":
    is_category = pd.Series(True, index=df.index)  # '전체'면 모든 행을 True로 (조건 없음)
else:
    is_category = df["category"] == selected_category  # 선택한 카테고리와 같은지
is_period = df["date"].dt.date.between(start_date, end_date)  # 시작일~종료일 사이인지 (양 끝 포함)

filtered = df[is_region & is_category & is_period]  # 세 조건을 모두 만족하는 행만 남김

# 필터 아래에 몇 건이 선택됐는지 표시
st.sidebar.markdown(f"**선택 조건: {len(filtered):,}건 / 전체 {len(df):,}건**")

# ===== 안전장치 4: 조건에 맞는 데이터가 0건이면 안내 후 멈춤 =====
if len(filtered) == 0:
    st.info("선택한 조건에 맞는 데이터가 없습니다. 조건을 넓혀 보세요. (예: 지역을 더 선택하거나 기간을 늘리기)")
    st.stop()  # 아래의 지표·그래프·표는 그리지 않음 (0으로 나누기 오류도 방지)

# 본문 탭 두 개 만들기
tab_summary, tab_detail = st.tabs(["요약", "상세 데이터"])

with tab_summary:
    # --- 1) 핵심 숫자 3개 계산 (filtered 기준) ---
    total_sales = filtered["sales"].sum()  # 총 매출: sales 열을 모두 더함
    order_count = len(filtered)  # 주문 건수: 표의 행 개수
    avg_order = total_sales / order_count  # 평균 주문액: 총 매출 ÷ 주문 건수

    # --- 2) 숫자 3개를 가로로 나란히 표시 ---
    col1, col2, col3 = st.columns(3)  # 화면을 가로로 3칸으로 나눔
    col1.metric("총 매출", f"{total_sales:,.0f}원")  # :,.0f → 천 단위 쉼표, 소수점 없음
    col2.metric("주문 건수", f"{order_count:,}건")
    col3.metric("평균 주문액", f"{avg_order:,.0f}원")

    # --- 3) 그래프용 데이터 만들기 (filtered 기준) ---
    # assign: 원래 표는 그대로 두고, '2026-01' 같은 연-월(month) 열이 붙은 복사본을 만듦
    df_month = filtered.assign(month=filtered["date"].dt.strftime("%Y-%m"))
    month_sales = df_month.groupby("month", as_index=False)["sales"].sum()  # 월별 매출 합계
    region_sales = filtered.groupby("region", as_index=False)["sales"].sum()  # 지역별 매출 합계

    # --- 4) 그래프 두 개를 가로로 나란히 표시 ---
    left, right = st.columns(2)  # 화면을 가로로 2칸으로 나눔

    with left:
        st.subheader("월별 매출")
        st.line_chart(month_sales, x="month", y="sales", x_label="월", y_label="매출(원)")  # 선 그래프

    with right:
        st.subheader("지역별 매출")
        st.bar_chart(
            region_sales, x="region", y="sales", x_label="지역", y_label="매출(원)",
            sort="-sales",  # 매출이 큰 지역부터 왼쪽에 오도록 정렬 (-는 큰 순서)
        )  # 막대 그래프

with tab_detail:
    # 걸러낸 데이터를 표로 보여 줌
    st.dataframe(
        filtered,
        width="stretch",  # 표를 화면 폭에 꽉 맞춤
        hide_index=True,  # 왼쪽의 행 번호(0, 1, 2...)를 숨김
    )

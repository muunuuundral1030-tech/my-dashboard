import pandas as pd  # 표 형태 데이터를 다루는 라이브러리

# CSV 파일 불러오기 (utf-8-sig: 파일 맨 앞의 보이지 않는 표시(BOM)를 없애서 첫 열 이름이 깨지지 않게 함)
df = pd.read_csv("sales_sample.csv", encoding="utf-8-sig")

# 1) 행·열 개수
print("=== 1) 행·열 개수 ===")
print("행 개수:", df.shape[0])  # shape[0] = 행(줄) 수
print("열 개수:", df.shape[1])  # shape[1] = 열(칸) 수
print()

# 2) 열 이름과 자료형
print("=== 2) 열 이름과 자료형 ===")
print(df.dtypes)  # 각 열이 숫자(int64)인지 글자(object)인지 보여줌
print()

# 3) 열별 빈칸 개수
print("=== 3) 열별 빈칸 개수 ===")
print(df.isna().sum())  # isna(): 빈칸이면 True, sum(): True 개수를 셈
print()

# 4) 숫자 열 요약 통계
print("=== 4) 숫자 열 요약 ===")
print(df.describe())  # 개수, 평균, 표준편차, 최솟값, 사분위수, 최댓값
print()

# 5) 조건으로 골라내기: 서울 지역 + 매출 10만 원 이상
print("=== 5) 서울 & 매출 10만 원 이상 주문 ===")
is_seoul = df["region"] == "서울"        # 지역이 '서울'인지 행마다 True/False
is_big = df["sales"] >= 100000           # 매출이 10만 원 이상인지 행마다 True/False
seoul_big = df[is_seoul & is_big]        # 두 조건이 모두 True인 행만 남김 (&: 그리고)
print("건수:", len(seoul_big))           # len(): 남은 행 개수
print()

# 6) 지역별 매출 합계 (큰 순서)
print("=== 6) 지역별 매출 합계 (큰 순서) ===")
region_sales = df.groupby("region")["sales"].sum()            # 지역끼리 묶어서 매출을 더함
region_sales = region_sales.sort_values(ascending=False)      # ascending=False: 큰 값부터 정렬
print(region_sales)
print()

# 7) 월별 매출 합계
print("=== 7) 월별 매출 합계 ===")
df["date"] = pd.to_datetime(df["date"])                       # 글자로 된 날짜를 진짜 날짜형으로 바꿈
df["month"] = df["date"].dt.strftime("%Y-%m")                 # 날짜에서 '2026-01' 같은 연-월만 뽑아 새 열로 저장
month_sales = df.groupby("month")["sales"].sum()              # 월끼리 묶어서 매출을 더함 (월 순서대로 정렬됨)
print(month_sales)

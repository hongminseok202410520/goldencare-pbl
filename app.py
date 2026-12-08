import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# 페이지 설정 (와이드 모드)
st.set_page_config(page_title="골든케어 대시보드", page_icon="🏥", layout="wide")


# 1. 데이터 불러오기 (캐싱 적용)
@st.cache_data
def load_data():
    return pd.read_csv("merged.csv")


df = load_data()

# ---------------------------------------------------------
# 2. 사이드바 필터 컨트롤
# ---------------------------------------------------------
st.sidebar.header("⚙️ 분석 필터 설정")

# 연도 선택
selected_year = st.sidebar.radio("1. 기준 연도 선택", [2023, 2022], index=0)

# 시도 선택
sido_list = sorted(list(df["시도명"].unique()))
selected_sido = st.sidebar.multiselect(
    "2. 광역시·도 선택 (미선택 시 전체)", sido_list, default=[]
)

# 고령화 단계 선택
stage_option = st.sidebar.selectbox(
    "3. 고령화 단계 구분", ["전체", "일반지역 (<20%)", "초고령지역 (≥20%)"]
)

# 데이터 필터링 적용
filtered_df = df[df["기준연도"] == selected_year].copy()
if selected_sido:
    filtered_df = filtered_df[filtered_df["시도명"].isin(selected_sido)]

if stage_option == "일반지역 (<20%)":
    filtered_df = filtered_df[filtered_df["고령화단계"] == "일반지역"]
elif stage_option == "초고령지역 (≥20%)":
    filtered_df = filtered_df[filtered_df["고령화단계"] == "초고령지역"]

# ---------------------------------------------------------
# 3. 메인 타이틀 및 질문 안내
# ---------------------------------------------------------
st.title("🏥 전국 시군구별 고령화율과 필수 병상 인프라 불균형 분석")
st.markdown(
    "**Q. 고령인구 비율이 높은 시군구일수록 인구 대비 병상 인프라(인구 천명당 병상수)가 더 충분하게 갖춰져 있을까?**"
)
st.caption("의료AI융합과 골든케어 (GoldenCare) 팀 | 전국 229개 시군구 KOSIS 공공데이터 기반")

# ---------------------------------------------------------
# 4. 상단 핵심 KPI 3종 카드
# ---------------------------------------------------------
col1, col2, col3 = st.columns(3)
total_year_df = df[df["기준연도"] == selected_year]

avg_elderly = filtered_df["고령인구비율"].mean()
avg_beds = filtered_df["천명당_병상수"].mean()
vulnerable_count = filtered_df["is_vulnerable"].sum()

with col1:
    st.metric(
        label="선택 지역 평균 고령인구비율",
        value=f"{avg_elderly:.1f}%",
        delta=f"전국 평균 {total_year_df['고령인구비율'].mean():.1f}%",
    )

with col2:
    st.metric(
        label="선택 지역 평균 병상 인프라",
        value=f"{avg_beds:.1f}개 / 천명",
        delta=f"전국 평균 {total_year_df['천명당_병상수'].mean():.1f}개",
    )

with col3:
    st.metric(
        label="🚨 병상 결핍 고령 취약 시군구 수",
        value=f"{vulnerable_count}개 지자체",
        delta="핵심 사각지대 (병상 미달)",
        delta_color="inverse",
    )

st.divider()

# ---------------------------------------------------------
# 5. 메인 분석 차트 영역 (2단 레이아웃)
# ---------------------------------------------------------
chart_left, chart_right = st.columns([7, 5])

with chart_left:
    st.subheader("[차트 1] 고령화율 vs 병상 인프라 상관관계 (가설 검증)")
    fig_scatter = px.scatter(
        filtered_df,
        x="고령인구비율",
        y="천명당_병상수",
        color="고령화단계",
        hover_name="시도_시군구명",
        trendline="ols",
        color_discrete_map={"일반지역": "#38bdf8", "초고령지역": "#f43f5e"},
        labels={
            "고령인구비율": "고령인구비율 (%)",
            "천명당_병상수": "인구 천명당 병상수 (개)",
        },
    )
    fig_scatter.update_layout(height=420, margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig_scatter, use_container_width=True)
    st.caption(
        "💡 **해석:** 고령인구비율이 높은 농어촌 지역일수록 병상이 부족한 '역설적 불일치'가 실증적으로 확인됩니다."
    )

with chart_right:
    st.subheader("[차트 2] 단계별 평균 병상수 비교")
    stage_avg = (
        filtered_df.groupby("고령화단계")["천명당_병상수"]
        .mean()
        .reset_index()
    )
    fig_bar = px.bar(
        stage_avg,
        x="고령화단계",
        y="천명당_병상수",
        color="고령화단계",
        color_discrete_map={"일반지역": "#38bdf8", "초고령지역": "#f43f5e"},
        labels={"천명당_병상수": "평균 병상수 (개)"},
    )
    fig_bar.update_layout(
        height=190, showlegend=False, margin=dict(l=10, r=10, t=10, b=10)
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    st.subheader("[차트 3] 권역별 병상 편차 (중위수)")
    sido_summary = (
        filtered_df.groupby("시도명")["천명당_병상수"]
        .median()
        .reset_index()
        .sort_values(by="천명당_병상수")
    )
    fig_sido = px.bar(
        sido_summary.head(7),
        x="천명당_병상수",
        y="시도명",
        orientation="h",
        labels={"천명당_병상수": "중위 병상수 (개)"},
    )
    fig_sido.update_layout(height=190, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_sido, use_container_width=True)

# ---------------------------------------------------------
# 6. 하단 데이터 표 (접기)
# ---------------------------------------------------------
with st.expander("📋 전국 시군구별 최종 정제 데이터 보기 (클릭하여 펼치기)"):
    st.dataframe(filtered_df, use_container_width=True)

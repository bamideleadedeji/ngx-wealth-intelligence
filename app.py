import streamlit as st
import pandas as pd
import plotly.express as px
from hidden_gem_engine import build_engine_room_table, MMF_HURDLE_RATE_PCT, NGX_ROUND_TRIP_FEE_PCT, MIN_NET_UPSIDE_PCT, RSI_SWEET_MIN, RSI_SWEET_MAX, RSI_OVERBOUGHT_CAP

st.set_page_config(page_title="Nigeria Wealth Intelligence — Automated CardinalStone Engine", layout="wide")

st.sidebar.title("CardinalStone Engine Room")
app_mode = st.sidebar.radio(
    "Select Intelligence Module",
    [
        "1. Automated Monday Pre-List Screener",
        "2. PGD Cadbury Auto-Profitability Ranking",
        "3. NGX Elite 20 (Live Heavyweights)",
        "4. Mutual Fund ROI & Yield Gap",
    ],
)
budget = st.sidebar.number_input("CardinalStone Budget (₦)", min_value=500, max_value=5000000, value=15000, step=500)
max_px = st.sidebar.number_input("Max Share Price (₦)", min_value=2.0, max_value=3000.0, value=150.0, step=5.0)
min_liq = st.sidebar.number_input("Min Daily Traded Value (₦)", min_value=100000, max_value=100000000, value=2000000, step=500000)
st.sidebar.caption(f"Auto-Guards: Audited Fundamentals + RSI {RSI_SWEET_MIN:.0f}-{RSI_SWEET_MAX:.0f} + Net Upside >= +{MIN_NET_UPSIDE_PCT:.1f}%")


@st.cache_data(ttl=600)
def get_live_market(b, mp, ml):
    return build_engine_room_table(budget_ngn=float(b), max_share_price=float(mp), min_daily_val=float(ml))


@st.cache_data
def get_fund_data():
    return pd.DataFrame({
        "Fund Name": ["Stanbic IBTC Money Market", "ARM Ethical Fund", "United Capital Equity", "FBN Smart Beta"],
        "Fund Category": ["Money Market", "Ethical/Shari’ah", "Equity-Based", "Equity-Based"],
        "Annual_ROI_%": [14.5, 18.2, 24.5, 21.0],
        "Volatility": ["Low", "Medium", "High", "High"],
    })


df, feed_status = get_live_market(budget, max_px, min_liq)
st.sidebar.success(feed_status)

if app_mode == "1. Automated Monday Pre-List Screener":
    st.title("Automated CardinalStone Pre-List Screener (Zero Manual PDF Checking)")
    if df.empty:
        st.error("NSENG scanner unreachable. Click Rerun.")
    else:
        ready = df[df["Signal"].str.startswith(("1.", "2."))]
        blocked_ob = df[df["Signal"].str.startswith("4.")]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Live NSENG Equities", f"{len(df)}", "100% Auto-Extracted")
        k2.metric("Auto-Verified Buy Ready", f"{len(ready)}", "Fundamentals + Technicals Pass")
        k3.metric("Blocked Overbought", f"{len(blocked_ob)}", "RSI > 75 Blocked")
        k4.metric("Top Pick", next(iter(ready["Ticker"]), "NONE") if not ready.empty else "NONE", f"Cadbury Score {next(iter(ready['Cadbury_Score']), 0.0)}/100" if not ready.empty else "")

        cols = ["Ticker", "Company", "Sector", "Price_NGN", "Limit_Buy_NGN", "Stop_Loss_NGN", "Target_2R_NGN", "Net_Upside_Pct", "RVOL", "RSI14", "Rev_YoY_Pct", "Op_Margin_Pct", "ROE_Pct", "Debt_to_Equity", "Cadbury_Score", "Shares_For_Budget", "Signal"]
        st.subheader("Ready-to-Execute CardinalStone Limit Orders (100% Automated Audit)")
        st.dataframe(ready[cols] if not ready.empty else df[cols].head(15), width="stretch")

        with st.expander("Explore Full Live NSENG Market Table (All 132 Equities)"):
            st.dataframe(df[cols], width="stretch")

elif app_mode == "2. PGD Cadbury Auto-Profitability Ranking":
    st.title("PGD Cadbury Automated Profitability & Balance-Sheet Engine")
    st.caption("Automatically extracted from audited NGX TTM filings: YoY Revenue Growth + Operating Margin + Return on Equity + Free Cash Flow + Debt-to-Equity Safety.")
    if not df.empty:
        ranked = df[df["Price_NGN"] <= max_px].sort_values("Cadbury_Score", ascending=False).head(25)
        fig = px.bar(ranked.head(15), x="Ticker", y="Cadbury_Score", color="Sector", title="Top 15 Affordable NGX Stocks by Automated PGD Cadbury Score (0-100)")
        st.plotly_chart(fig, width="stretch")
        fcols = ["Ticker", "Company", "Sector", "Price_NGN", "Rev_YoY_Pct", "Op_Margin_Pct", "Gross_Margin_Pct", "ROE_Pct", "FCF_to_NI", "Debt_to_Equity", "Current_Ratio", "PE_TTM", "Cadbury_Score", "Fund_Verdict"]
        st.dataframe(ranked[fcols], width="stretch")

elif app_mode == "3. NGX Elite 20 (Live Heavyweights)":
    st.title("NGX Alpha Tracker: Live Heavyweights")
    if not df.empty:
        top20 = df.sort_values("Traded_Value_NGN", ascending=False).head(20)
        fig = px.bar(top20, x="Ticker", y="Change_Pct", color="Sector", title="Top 20 Most Actively Traded NGX Stocks Today")
        st.plotly_chart(fig, width="stretch")
        st.dataframe(top20[["Ticker", "Company", "Sector", "Price_NGN", "Change_Pct", "Volume", "Traded_Value_NGN", "PE_TTM", "Div_Yield_Pct"]], width="stretch")

elif app_mode == "4. Mutual Fund ROI & Yield Gap":
    st.title("Nigeria Mutual Fund ROI & Equity Risk Premium Tracker")
    df_funds = get_fund_data()
    f1, f2, f3 = st.columns(3)
    f1.metric("Highest Fund ROI", "United Capital Equity", "24.5%")
    f2.metric("Risk-Free Safe Haven", "Stanbic IBTC MMF", "14.5%")
    f3.metric("Equity Hurdle Spread", "+10.0%", "Over Money Market")
    fig_fund = px.scatter(df_funds, x="Fund Name", y="Annual_ROI_%", size="Annual_ROI_%", color="Fund Category", title="Mutual Fund Annual Yields vs. Risk Category")
    st.plotly_chart(fig_fund, width="stretch")
    st.dataframe(df_funds, width="stretch")


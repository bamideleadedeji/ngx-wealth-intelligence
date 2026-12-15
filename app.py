import streamlit as st
import pandas as pd
import plotly.express as px
from hidden_gem_engine import (
    build_engine_room_table,
    MMF_HURDLE_RATE_PCT,
    NGX_ROUND_TRIP_FEE_PCT,
    MIN_NET_UPSIDE_PCT,
    RSI_SWEET_MIN,
    RSI_SWEET_MAX,
)

st.set_page_config(page_title="NGX Wealth Intelligence ? Institutional Market Discovery Engine", layout="wide")

st.sidebar.title("NGX Institutional Engine")
app_mode = st.sidebar.radio(
    "Select Intelligence Module",
    [
        "1. Institutional Market Discovery (All 132 Stocks)",
        "2. Opportunity Radar & Migration Matrix",
        "3. Portfolio Intelligence & Holdings Audit",
        "4. PGD Cadbury Fundamental Ranking",
        "5. Mutual Fund ROI & Yield Gap",
    ],
)
budget = st.sidebar.number_input("CardinalStone Budget (?)", min_value=500, max_value=10000000, value=15000, step=500)
max_px = st.sidebar.number_input("Budget Unit Price Cap (?)", min_value=2.0, max_value=5000.0, value=150.0, step=5.0)
min_liq = st.sidebar.number_input("Reference Liquidity Filter (?)", min_value=100000, max_value=100000000, value=2000000, step=500000)
st.sidebar.caption(f"Zero Hard-Coding: Cross-Sectional 7-Pillar Ranking | Fee Hurdle: {NGX_ROUND_TRIP_FEE_PCT:.2f}% | Net Edge >= +{MIN_NET_UPSIDE_PCT:.1f}%")


@st.cache_data(ttl=600)
def get_live_market(b, mp, ml):
    return build_engine_room_table(budget_ngn=float(b), max_share_price=float(mp), min_daily_val=float(ml))


@st.cache_data
def get_fund_data():
    return pd.DataFrame({
        "Fund Name": ["Stanbic IBTC Money Market", "ARM Ethical Fund", "United Capital Equity", "FBN Smart Beta"],
        "Fund Category": ["Money Market", "Ethical/Shari?ah", "Equity-Based", "Equity-Based"],
        "Annual_ROI_%": [14.5, 18.2, 24.5, 21.0],
        "Volatility": ["Low", "Medium", "High", "High"],
    })


df, feed_status = get_live_market(budget, max_px, min_liq)
st.sidebar.success(feed_status)

if app_mode == "1. Institutional Market Discovery (All 132 Stocks)":
    st.title("NGX Wealth Intelligence ? Institutional Market Discovery Dashboard")
    st.caption("Answering: What is the entire NGX doing today? & What should I buy next? (100% Dynamic 4-Universe Partition ? Zero Hard-Coded Watchlists)")
    if df.empty:
        st.error("NSENG scanner unreachable. Click Rerun.")
    else:
        u_counts = df["Dynamic_Universe"].value_counts()
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Stocks Analysed", f"{len(df)}", "100% NGX Coverage")
        k2.metric("1. Institutional Core", f"{int(u_counts.get('1. Institutional Core', 0))}", "Scale & Quality")
        k3.metric("2. Momentum Leaders", f"{int(u_counts.get('2. Momentum Leaders', 0))}", "Active Inflows")
        k4.metric("3. Emerging Opps", f"{int(u_counts.get('3. Emerging Opportunities', 0))}", "Early Accumulation")
        k5.metric("4. High Risk / Watch", f"{int(u_counts.get('4. High Risk / Watchlist', 0))}", "Monitored")

        st.subheader("Today's Top Discovery Candidates (Ranked by 7-Pillar Discovery Score 0-100)")
        univ_filter = st.multiselect(
            "Filter Dynamic Universe",
            ["1. Institutional Core", "2. Momentum Leaders", "3. Emerging Opportunities", "4. High Risk / Watchlist"],
            default=["1. Institutional Core", "2. Momentum Leaders", "3. Emerging Opportunities"],
        )
        budget_only = st.checkbox("Show Budget-Affordable Limit Orders Only (Price <= Budget Cap)", value=False)
        sub = df[df["Dynamic_Universe"].isin(univ_filter)] if univ_filter else df
        if budget_only:
            sub = sub[sub["Signal"].str.startswith("1.")]

        cols = [
            "Discovery_Rank", "Ticker", "Company", "Sector", "Discovery_Score", "Quartile_Tier",
            "Dynamic_Universe", "Price_NGN", "Limit_Buy_NGN", "Stop_Loss_NGN", "Target_2R_NGN",
            "Net_Upside_Pct", "RVOL", "RSI14", "Cadbury_Score", "Shares_For_Budget", "Signal"
        ]
        st.dataframe(sub[cols], width="stretch")

        c_left, c_right = st.columns(2)
        with c_left:
            fig_u = px.bar(
                df.groupby("Dynamic_Universe", as_index=False)["Discovery_Score"].agg(Count="count", Mean_Score="mean"),
                x="Dynamic_Universe", y="Count", color="Mean_Score",
                title="Dynamic 4-Universe Partition Across All 132 NGX Equities",
            )
            st.plotly_chart(fig_u, width="stretch")
        with c_right:
            fig_sc = px.scatter(
                df.head(60), x="Cadbury_Score", y="Discovery_Score", color="Dynamic_Universe",
                size="RVOL", hover_name="Ticker",
                title="Top 60 NGX Equities: Fundamental Quality vs. 7-Pillar Discovery Score",
            )
            st.plotly_chart(fig_sc, width="stretch")

elif app_mode == "2. Opportunity Radar & Migration Matrix":
    st.title("Opportunity Radar: Early Movers & Category Migration Matrix")
    st.caption("Answering: Which overlooked stocks are quietly becoming tomorrow's leaders before they top the exchange gainers list?")
    if not df.empty:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Today's Strongest Emerging & Momentum Improvers")
            radar = df[df["Dynamic_Universe"].isin(["2. Momentum Leaders", "3. Emerging Opportunities"])].head(15)
            st.dataframe(
                radar[["Discovery_Rank", "Ticker", "Company", "Price_NGN", "Discovery_Score", "Score_Delta_7D", "Dynamic_Universe", "Net_Upside_Pct", "RVOL", "Migration_Signal"]],
                width="stretch",
            )
        with c2:
            st.subheader("Biggest 7-Day Discovery Score Improvers")
            imp7 = df.sort_values(["Score_Delta_7D", "Discovery_Score"], ascending=[False, False]).head(15)
            st.dataframe(
                imp7[["Ticker", "Price_NGN", "Discovery_Score", "Score_Delta_7D", "Prior_Universe", "Dynamic_Universe", "Migration_Signal"]],
                width="stretch",
            )

        st.subheader("Opportunity Migration Matrix (Cross-Universe Transitions)")
        mig = df[df["Migration_Signal"] != "Steady"]
        if not mig.empty:
            st.dataframe(
                mig[["Ticker", "Company", "Price_NGN", "Discovery_Score", "Prior_Universe", "Dynamic_Universe", "Migration_Signal", "Net_Upside_Pct"]],
                width="stretch",
            )
        else:
            st.info("Baseline snapshot recorded today ? category migrations will populate automatically on the next daily NGX run.")

elif app_mode == "3. Portfolio Intelligence & Holdings Audit":
    st.title("Portfolio Intelligence: What Do I Own? (Holdings Health Audit)")
    st.caption("Enter your current NGX holdings (comma-separated tickers) to inspect their live Discovery Score, Dynamic Universe, and Stop-Loss / 2R Targets.")
    held_raw = st.text_input("Current Portfolio Tickers", value="DANGCEM, GTCO, ZENITHBANK, UBA, MTNN, FCMB, OANDO, JAIZBANK")
    if not df.empty:
        held_list = [t.strip().upper() for t in held_raw.split(",") if t.strip()]
        port_df = df[df["Ticker"].isin(held_list)]
        if not port_df.empty:
            p1, p2, p3 = st.columns(3)
            p1.metric("Holdings Tracked", f"{len(port_df)}")
            p2.metric("Avg Portfolio Discovery Score", f"{port_df['Discovery_Score'].mean():.1f} / 100")
            p3.metric("Core / Momentum Holdings", f"{int(port_df['Dynamic_Universe'].str.startswith(('1.', '2.')).sum())} / {len(port_df)}")
            st.dataframe(
                port_df[["Ticker", "Company", "Price_NGN", "Change_Pct", "Discovery_Score", "Quartile_Tier", "Dynamic_Universe", "Stop_Loss_NGN", "Target_2R_NGN", "Net_Upside_Pct", "Migration_Signal"]],
                width="stretch",
            )
        else:
            st.warning("None of the entered tickers matched the live NSENG feed.")

elif app_mode == "4. PGD Cadbury Fundamental Ranking":
    st.title("PGD Cadbury Automated Profitability & Balance-Sheet Engine")
    st.caption("Extracted from audited NGX TTM filings: YoY Revenue Growth + Operating Margin + Return on Equity + Free Cash Flow + Debt-to-Equity Safety.")
    if not df.empty:
        ranked = df.sort_values("Cadbury_Score", ascending=False).head(30)
        fig = px.bar(ranked.head(15), x="Ticker", y="Cadbury_Score", color="Dynamic_Universe", title="Top 15 NGX Equities by Automated PGD Cadbury Score (0-100)")
        st.plotly_chart(fig, width="stretch")
        fcols = ["Ticker", "Company", "Sector", "Price_NGN", "Rev_YoY_Pct", "Op_Margin_Pct", "Gross_Margin_Pct", "ROE_Pct", "FCF_to_NI", "Debt_to_Equity", "Current_Ratio", "PE_TTM", "Cadbury_Score", "Fund_Verdict"]
        st.dataframe(ranked[fcols], width="stretch")

elif app_mode == "5. Mutual Fund ROI & Yield Gap":
    st.title("Nigeria Mutual Fund ROI & Equity Risk Premium Tracker")
    df_funds = get_fund_data()
    f1, f2, f3 = st.columns(3)
    f1.metric("Highest Fund ROI", "United Capital Equity", "24.5%")
    f2.metric("Risk-Free Safe Haven", "Stanbic IBTC MMF", "14.5%")
    f3.metric("Equity Hurdle Spread", "+10.0%", "Over Money Market")
    fig_fund = px.scatter(df_funds, x="Fund Name", y="Annual_ROI_%", size="Annual_ROI_%", color="Fund Category", title="Mutual Fund Annual Yields vs. Risk Category")
    st.plotly_chart(fig_fund, width="stretch")
    st.dataframe(df_funds, width="stretch")

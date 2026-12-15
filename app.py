import json
import os
import streamlit as st
import pandas as pd
import plotly.express as px
from hidden_gem_engine import (
    build_engine_room_table,
    compute_ngx_market_health,
    generate_budget_allocation_plan,
    summarize_allocation_exposure,
    compute_ledger_validation_analytics,
    build_discovery_score_breakdown,
    LEDGER_JSON,
    NGX_ROUND_TRIP_FEE_PCT,
    MIN_NET_UPSIDE_PCT,
)

st.set_page_config(page_title="NGX Wealth Intelligence ? Institutional Decision-Support System", layout="wide")

st.sidebar.title("NGX Institutional Desk")
app_mode = st.sidebar.radio(
    "Select Research Engine",
    [
        "1. NGX Market Health & 5-Universe Discovery",
        "2. Score Audit, Opportunity Age & Track Record",
        "3. Regime-Adaptive Capital Allocation",
        "4. Portfolio Intelligence (Holdings Audit)",
        "5. Fundamental Quality & Yield Gap",
    ],
)
budget = st.sidebar.number_input("CardinalStone Budget (?)", min_value=500, max_value=10000000, value=15000, step=500)
max_px = st.sidebar.number_input("Budget Unit Price Cap (?)", min_value=2.0, max_value=5000.0, value=150.0, step=5.0)
min_liq = st.sidebar.number_input("Reference Liquidity Filter (?)", min_value=100000, max_value=100000000, value=2000000, step=500000)
st.sidebar.caption(f"Conviction Tiers: 90-100% Consensus | 80-89% Strong | 70-79% Moderate | <70% Mixed | Fee Hurdle: {NGX_ROUND_TRIP_FEE_PCT:.2f}%")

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

if df.empty:
    st.error("NSENG scanner unreachable. Click Rerun.")
else:
    health = compute_ngx_market_health(df)

    if app_mode == "1. NGX Market Health & 5-Universe Discovery":
        st.title("NGX Market Health & 5-Universe Institutional Discovery Engine")
        st.caption(f"Market Regime: {health['market_regime']} (Recommended Cash Buffer: {health['recommended_cash_pct']:.0f}%) | Strongest Sector: {health['strongest_sector']} | Weakest Sector: {health['weakest_sector']}")

        h1, h2, h3, h4, h5, h6 = st.columns(6)
        h1.metric("Stocks Analysed", f"{health['total_stocks']}", f"{health['breadth_pct']}% Bullish")
        h2.metric("Adv / Dec Ratio", f"{health['ad_ratio']}x", f"{health['advancers']} Adv / {health['decliners']} Dec")
        h3.metric("Adv / Dec Vol Ratio", f"{health['ad_vol_ratio']}x", "Naira Flow Breadth")
        h4.metric("Above 20DMA / 50DMA", f"{health['pct_above_ema20']}% / {health['pct_above_ema50']}%", f"Near 52W High: {health['near_52w_high']}")
        h5.metric("Promoted / Demoted", f"+{health['promoted_today']} / -{health['demoted_today']}", f"Highest: {health['highest_score']}")
        h6.metric("Elite / Breakouts", f"{health['elite_count']} / {health['potential_breakouts']}", f"Watchlist: {health['tomorrows_watchlist']}")

        u_counts = df["Dynamic_Universe"].value_counts()
        u1, u2, u3, u4, u5 = st.columns(5)
        u1.metric("1. Institutional Core", f"{int(u_counts.get('1. Institutional Core', 0))}", "Scale & Quality")
        u2.metric("2. Momentum Leaders", f"{int(u_counts.get('2. Momentum Leaders', 0))}", "Active Inflows")
        u3.metric("3. Emerging Opps", f"{int(u_counts.get('3. Emerging Opportunities', 0))}", "Early Accumulation")
        u4.metric("4. Fallen Angels", f"{int(u_counts.get('4. Fallen Angels', 0))}", "Quality Value Pullback")
        u5.metric("5. High Risk / Watch", f"{int(u_counts.get('5. High Risk / Watchlist', 0))}", "Monitored")

        st.subheader("Explainable Full-Market Discovery Rankings (All 132 NGX Equities)")
        univ_filter = st.multiselect(
            "Filter Dynamic Universe",
            ["1. Institutional Core", "2. Momentum Leaders", "3. Emerging Opportunities", "4. Fallen Angels", "5. High Risk / Watchlist"],
            default=["1. Institutional Core", "2. Momentum Leaders", "3. Emerging Opportunities", "4. Fallen Angels"],
        )
        budget_only = st.checkbox("Show Budget-Affordable Limit Orders Only (Price <= Budget Cap)", value=False)
        sub = df[df["Dynamic_Universe"].isin(univ_filter)] if univ_filter else df
        if budget_only:
            sub = sub[sub["Signal"].str.startswith("1.")]

        cols = [
            "Rec_ID", "Rec_Status", "Discovery_Rank", "Ticker", "Sector", "Score_Badge", "Conviction_Pct",
            "Opportunity_Age", "Expected_Horizon", "Entry_Reason", "Why_Not_Rank_1",
            "Limit_Buy_NGN", "Stop_Loss_NGN", "Target_2R_NGN", "Reward_Risk_Ratio", "Net_Upside_Pct"
        ]
        st.dataframe(sub[cols], width="stretch")

        c_left, c_right = st.columns(2)
        with c_left:
            fig_u = px.bar(
                df.groupby("Dynamic_Universe", as_index=False)["Discovery_Score"].agg(Count="count", Mean_Score="mean"),
                x="Dynamic_Universe", y="Count", color="Mean_Score",
                title="5-Universe Dynamic Partition Across All 132 NGX Stocks",
            )
            st.plotly_chart(fig_u, width="stretch")
        with c_right:
            sec_df = df.groupby("Sector", as_index=False)["Discovery_Score"].agg(Mean_Score="mean", Stocks="count").sort_values("Mean_Score", ascending=False)
            fig_sec = px.bar(sec_df, x="Sector", y="Mean_Score", color="Stocks", title="NGX Sector Rotation & Mean Discovery Score")
            st.plotly_chart(fig_sec, width="stretch")

    elif app_mode == "2. Score Audit, Opportunity Age & Track Record":
        st.title("Auditable Discovery Score Breakdown, Opportunity Age & Validation Ledger")
        sel_tkr = st.selectbox("Inspect 7-Pillar Discovery Score Decomposition for Any NGX Stock", df["Ticker"].tolist(), index=0)
        sel_row = df[df["Ticker"] == sel_tkr].iloc[0]
        a1, a2, a3, a4 = st.columns(4)
        a1.metric("Discovery Score", sel_row["Score_Badge"], f"{sel_row['Rec_ID']} | {sel_row['Opportunity_Age']}")
        a2.metric("Conviction Level", f"{sel_row['Conviction_Pct']}%", sel_row["Conviction_Tier"])
        a3.metric("Fundamental Score", f"{sel_row['Fundamental_Score']:.1f} / 100", sel_row["Fund_Verdict"])
        a4.metric("Net 2R Upside", f"+{sel_row['Net_Upside_Pct']:.2f}%", f"R/R: {sel_row['Reward_Risk_Ratio']} | {sel_row['Expected_Horizon']}")
        st.info(f"Comparative Ranking Audit: {sel_row['Why_Not_Rank_1']}")
        st.dataframe(build_discovery_score_breakdown(sel_row), width="stretch")

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Most Improved (Last 5 Days Score Velocity)")
            imp5 = df.sort_values(["Score_Delta_5D", "Discovery_Score"], ascending=[False, False]).head(15)
            st.dataframe(
                imp5[["Ticker", "Score_Badge", "Score_Delta_5D", "Opportunity_Age", "Conviction_Pct", "Entry_Reason"]],
                width="stretch",
            )
        with c2:
            st.subheader("Opportunity Migration Matrix & Tenure")
            st.dataframe(
                df[["Ticker", "Score_Badge", "Opportunity_Age", "Migration_Signal", "Return_Since_Entry_Pct", "Movement_Path"]].head(20),
                width="stretch",
            )

        st.subheader("Research Validation Analytics (Empirical Hit Rate & Return by Universe & Score Band)")
        by_u, by_b = compute_ledger_validation_analytics(LEDGER_JSON)
        if not by_u.empty:
            v1, v2 = st.columns(2)
            with v1:
                st.caption("Empirical Performance by Dynamic Universe")
                st.dataframe(by_u, width="stretch")
            with v2:
                st.caption("Empirical Performance by Discovery Score Band")
                st.dataframe(by_b, width="stretch")
        st.subheader("Forward Recommendation Performance Attribution Ledger (REC-ID Audit Trail)")
        if os.path.exists(LEDGER_JSON):
            with open(LEDGER_JSON, "r", encoding="utf-8") as f:
                led_df = pd.DataFrame(json.load(f))
            if not led_df.empty:
                st.dataframe(led_df.sort_values(["Rec_Date", "Discovery_Score"], ascending=[False, False]), width="stretch")

    elif app_mode == "3. Regime-Adaptive Capital Allocation":
        st.title(f"Regime-Adaptive Naira Capital Allocation Plan (Budget: ?{budget:,.0f})")
        st.caption(f"Live Regime: {health['market_regime']} -> Automatic Cash Reserve Buffer: {health['recommended_cash_pct']:.0f}% (5% Bull -> 10% Accumulation -> 20% Neutral -> 30% Defensive -> 60% Crisis)")
        alloc_df = generate_budget_allocation_plan(df, budget_ngn=float(budget), max_share_price=float(max_px), health=health)
        if not alloc_df.empty:
            st.dataframe(alloc_df, width="stretch")
            exp_df = summarize_allocation_exposure(alloc_df)
            c_al1, c_al2 = st.columns(2)
            with c_al1:
                fig_al = px.pie(alloc_df, names="Ticker", values="Allocated_NGN", title=f"Position Allocation (?{budget:,.0f} | Cash: {health['recommended_cash_pct']:.0f}%)")
                st.plotly_chart(fig_al, width="stretch")
            with c_al2:
                st.subheader("Resulting Portfolio Sector & Cash Exposure")
                st.dataframe(exp_df, width="stretch")
                fig_ex = px.bar(exp_df, x="Sector", y="Portfolio_Exposure_Pct", title="Portfolio Concentration & Sector Exposure (%)")
                st.plotly_chart(fig_ex, width="stretch")

    elif app_mode == "4. Portfolio Intelligence (Holdings Audit)":
        st.title("Portfolio Intelligence: Holdings Quality, Conviction & Risk Audit")
        held_raw = st.text_input("Current Portfolio Tickers", value="DANGCEM, GTCO, ZENITHBANK, UBA, MTNN, FCMB, OANDO, JAIZBANK")
        held_list = [t.strip().upper() for t in held_raw.split(",") if t.strip()]
        port_df = df[df["Ticker"].isin(held_list)]
        if not port_df.empty:
            p1, p2, p3 = st.columns(3)
            p1.metric("Holdings Tracked", f"{len(port_df)}")
            p2.metric("Avg Portfolio Discovery Score", f"{port_df['Discovery_Score'].mean():.1f} / 100")
            p3.metric("Fallen Angels Held", f"{int((port_df['Dynamic_Universe'] == '4. Fallen Angels').sum())}", "Temporarily Out of Favor")
            st.dataframe(
                port_df[["Ticker", "Company", "Price_NGN", "Change_Pct", "Score_Badge", "Conviction_Pct", "Opportunity_Age", "Entry_Reason", "Stop_Loss_NGN", "Target_2R_NGN", "Movement_Path"]],
                width="stretch",
            )

    elif app_mode == "5. Fundamental Quality & Yield Gap":
        st.title("Audited NGX Fundamental Quality Score & Mutual Fund Yield Gap")
        ranked = df.sort_values("Fundamental_Score", ascending=False).head(30)
        fig = px.bar(ranked.head(15), x="Ticker", y="Fundamental_Score", color="Dynamic_Universe", title="Top 15 NGX Equities by Audited Fundamental Quality Score (0-100)")
        st.plotly_chart(fig, width="stretch")
        fcols = ["Ticker", "Company", "Sector", "Price_NGN", "Rev_YoY_Pct", "Op_Margin_Pct", "Gross_Margin_Pct", "ROE_Pct", "FCF_to_NI", "Debt_to_Equity", "Fundamental_Score", "Fund_Verdict"]
        st.dataframe(ranked[fcols], width="stretch")
        st.subheader("Nigeria Mutual Fund Yield Gap Reference")
        st.dataframe(get_fund_data(), width="stretch")

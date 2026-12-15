import streamlit as st
import pandas as pd
import plotly.express as px
from hidden_gem_engine import (
    build_engine_room_table,
    compute_ngx_market_health,
    generate_budget_allocation_plan,
    NGX_ROUND_TRIP_FEE_PCT,
    MIN_NET_UPSIDE_PCT,
)

st.set_page_config(page_title="NGX Wealth Intelligence ? Institutional Decision-Support System", layout="wide")

st.sidebar.title("NGX Institutional Desk")
app_mode = st.sidebar.radio(
    "Select Research Engine",
    [
        "1. NGX Market Health & 5-Universe Discovery",
        "2. Opportunity Radar & Migration History",
        "3. Capital Allocation & Risk Engine",
        "4. Portfolio Intelligence (Holdings Audit)",
        "5. PGD Cadbury Fundamentals & Yield Gap",
    ],
)
budget = st.sidebar.number_input("CardinalStone Budget (?)", min_value=500, max_value=10000000, value=15000, step=500)
max_px = st.sidebar.number_input("Budget Unit Price Cap (?)", min_value=2.0, max_value=5000.0, value=150.0, step=5.0)
min_liq = st.sidebar.number_input("Reference Liquidity Filter (?)", min_value=100000, max_value=100000000, value=2000000, step=500000)
st.sidebar.caption(f"4-Engine Institutional Architecture | Fee Hurdle: {NGX_ROUND_TRIP_FEE_PCT:.2f}% | Net Edge >= +{MIN_NET_UPSIDE_PCT:.1f}%")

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
        st.caption(f"Market Regime: {health['market_regime']} | Strongest Sector: {health['strongest_sector']} | Weakest Sector: {health['weakest_sector']}")

        h1, h2, h3, h4, h5, h6 = st.columns(6)
        h1.metric("Stocks Analysed", f"{health['total_stocks']}", f"{health['breadth_pct']}% Bullish")
        h2.metric("Bullish / Bearish", f"{health['bullish_stocks']} / {health['bearish_stocks']}", "Market Breadth")
        h3.metric("Promoted / Demoted", f"+{health['promoted_today']} / -{health['demoted_today']}", "Today's Migrations")
        h4.metric("Highest / Avg Score", f"{health['highest_score']} / {health['avg_score']}", "0-100 Scale")
        h5.metric("Elite (A/AA/AAA)", f"{health['elite_count']}", "Score >= 80")
        h6.metric("Potential Breakouts", f"{health['potential_breakouts']}", f"Watchlist: {health['tomorrows_watchlist']}")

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
            "Discovery_Rank", "Ticker", "Company", "Sector", "Score_Badge", "Conviction_Pct",
            "Dynamic_Universe", "Entry_Reason", "Price_NGN", "Limit_Buy_NGN", "Stop_Loss_NGN",
            "Target_2R_NGN", "Net_Upside_Pct", "RVOL", "RSI14", "Signal"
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

    elif app_mode == "2. Opportunity Radar & Migration History":
        st.title("Opportunity Radar: 5-Day Score Improvers & Movement History")
        st.caption("Tracking cross-universe promotions, days spent in universe, and cumulative return since entry.")
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Most Improved (Last 5 Days Score Velocity)")
            imp5 = df.sort_values(["Score_Delta_5D", "Discovery_Score"], ascending=[False, False]).head(15)
            st.dataframe(
                imp5[["Ticker", "Company", "Score_Badge", "Score_Delta_5D", "Conviction_Pct", "Dynamic_Universe", "Entry_Reason"]],
                width="stretch",
            )
        with c2:
            st.subheader("Fallen Angels & Emerging Breakout Radar")
            radar = df[df["Dynamic_Universe"].isin(["3. Emerging Opportunities", "4. Fallen Angels"])].head(15)
            st.dataframe(
                radar[["Discovery_Rank", "Ticker", "Score_Badge", "Dynamic_Universe", "Price_NGN", "Net_Upside_Pct", "Entry_Reason"]],
                width="stretch",
            )

        st.subheader("Opportunity Migration Matrix & Tenure Tracker")
        st.dataframe(
            df[["Ticker", "Score_Badge", "Prior_Universe", "Dynamic_Universe", "Migration_Signal", "Days_In_Universe", "Return_Since_Entry_Pct", "Movement_Path"]].head(40),
            width="stretch",
        )

    elif app_mode == "3. Capital Allocation & Risk Engine":
        st.title(f"Actionable Naira Capital Allocation Plan (Budget: ?{budget:,.0f})")
        st.caption("Risk-budgeted 40% / 30% / 20% equity sleeves + 10% Cash Reserve buffer across top budget-fit discovery candidates.")
        alloc_df = generate_budget_allocation_plan(df, budget_ngn=float(budget), max_share_price=float(max_px))
        if not alloc_df.empty:
            st.dataframe(alloc_df, width="stretch")
            fig_al = px.pie(alloc_df, names="Ticker", values="Allocated_NGN", title=f"Recommended Capital Allocation (?{budget:,.0f})")
            st.plotly_chart(fig_al, width="stretch")
        else:
            st.info("No candidates currently clear all net-fee criteria under this unit price cap; hold 100% Cash Reserve.")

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
                port_df[["Ticker", "Company", "Price_NGN", "Change_Pct", "Score_Badge", "Conviction_Pct", "Dynamic_Universe", "Entry_Reason", "Stop_Loss_NGN", "Target_2R_NGN", "Movement_Path"]],
                width="stretch",
            )
        else:
            st.warning("None of the entered tickers matched the live NSENG feed.")

    elif app_mode == "5. PGD Cadbury Fundamentals & Yield Gap":
        st.title("PGD Cadbury Automated Profitability & Mutual Fund Yield Gap")
        ranked = df.sort_values("Cadbury_Score", ascending=False).head(30)
        fig = px.bar(ranked.head(15), x="Ticker", y="Cadbury_Score", color="Dynamic_Universe", title="Top 15 NGX Equities by Automated PGD Cadbury Score (0-100)")
        st.plotly_chart(fig, width="stretch")
        fcols = ["Ticker", "Company", "Sector", "Price_NGN", "Rev_YoY_Pct", "Op_Margin_Pct", "Gross_Margin_Pct", "ROE_Pct", "FCF_to_NI", "Debt_to_Equity", "Cadbury_Score", "Fund_Verdict"]
        st.dataframe(ranked[fcols], width="stretch")
        st.subheader("Nigeria Mutual Fund Yield Gap Reference")
        st.dataframe(get_fund_data(), width="stretch")

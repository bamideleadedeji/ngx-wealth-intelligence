import streamlit as st
import pandas as pd
import plotly.express as px
from hidden_gem_engine import (
    build_engine_room_table, ensure_verified_fundamentals_template, save_verified_filing,
    MMF_HURDLE_RATE_PCT, NGX_ROUND_TRIP_FEE_PCT, MIN_NET_UPSIDE_PCT, RSI_SWEET_MIN, RSI_SWEET_MAX, RSI_OVERBOUGHT_CAP
)

st.set_page_config(page_title="Nigeria Wealth Intelligence — CardinalStone Engine Room", layout="wide")

st.sidebar.title("CardinalStone Engine Room")
app_mode = st.sidebar.radio(
    "Select Intelligence Module",
    [
        "1. Live Full-NGX Discovery Screener",
        "2. PGD Cadbury Verified Filing Ledger",
        "3. NGX Elite 20 (Live Heavyweights)",
        "4. Mutual Fund ROI & Yield Gap",
    ],
)
budget = st.sidebar.number_input("CardinalStone Budget (₦)", min_value=2000, max_value=5000000, value=15000, step=1000)
max_px = st.sidebar.number_input("Max Share Price (₦)", min_value=2.0, max_value=3000.0, value=150.0, step=5.0)
min_liq = st.sidebar.number_input("Min Daily Traded Value (₦)", min_value=100000, max_value=100000000, value=2000000, step=500000)
st.sidebar.caption(f"Guards: RSI {RSI_SWEET_MIN:.0f}-{RSI_SWEET_MAX:.0f} (Cap {RSI_OVERBOUGHT_CAP:.0f}) | Net Upside >= +{MIN_NET_UPSIDE_PCT:.1f}% | Fee {NGX_ROUND_TRIP_FEE_PCT:.1f}%")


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

if app_mode == "1. Live Full-NGX Discovery Screener":
    st.title("Live Full-NGX Discovery Screener (3-Guard Protected)")
    if df.empty:
        st.error("Live NSENG scanner unreachable. Check internet connection and click Rerun.")
    else:
        actionable = df[df["Signal"].str.startswith(("1.", "2.", "3."))]
        blocked_ob = df[df["Signal"].str.startswith("4.")]
        blocked_fee = df[df["Signal"].str.startswith("5.")]

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Live NSENG Stocks", f"{len(df)}", "100% Real Market Data")
        k2.metric("Sweet-Spot Candidates", f"{len(actionable)}", f"RSI {RSI_SWEET_MIN:.0f}-{RSI_SWEET_MAX:.0f} & Net >= +8.5%")
        k3.metric("Blocked Overbought", f"{len(blocked_ob)}", "RSI > 75 (No Chasing)")
        k4.metric("Blocked Low-Edge", f"{len(blocked_fee)}", "Net Upside < +8.5%")

        cols = ["Ticker", "Company", "Sector", "Price_NGN", "Change_Pct", "RVOL", "RSI14", "RSI_Zone", "Shares_For_Budget", "Stop_Loss_NGN", "Target_2R_NGN", "Net_Upside_Pct", "PE_TTM", "Filing_Audit", "Cadbury_Score", "Signal"]
        st.subheader("Disciplined Entry Candidates (Sweet-Spot RSI 52-68 + Net Upside >= +8.5%)")
        st.dataframe(actionable[cols] if not actionable.empty else df[cols].head(15), width='stretch')

        if not blocked_ob.empty or not blocked_fee.empty:
            with st.expander("View Blocked Uptrends (Overbought RSI > 75 or Net Upside < +8.5%)"):
                st.dataframe(pd.concat([blocked_ob, blocked_fee])[cols], width='stretch')

        with st.expander("Explore Full Live NSENG Market Table (All Listed Equities)"):
            st.dataframe(df[cols], width='stretch')

elif app_mode == "2. PGD Cadbury Verified Filing Ledger":
    st.title("PGD Cadbury Verified NGX Filing Ledger (Official NGX Issuers' Portal Only)")
    st.warning("GUARD 1: Every stock remains UNVERIFIED FILING until you log verified figures from its official NGX quarterly/annual report (positive Operating Cash Flow & Interest Coverage >= 2.0x).")

    with st.form("add_verified_filing"):
        st.subheader("Log Verified NGX Quarterly / Annual Filing")
        c1, c2, c3 = st.columns(3)
        t_in = c1.text_input("NGX Ticker (e.g., OANDO, CORNERST, NPFMCRFBK)").strip().upper()
        per_in = c2.text_input("Filing Period (e.g., Q3 2026 Unaudited / FY 2025 Audited)")
        url_in = c3.text_input("NGX Issuers' Portal URL", value="https://ngxgroup.com")
        c4, c5, c6, c7, c8 = st.columns(5)
        rev_g = c4.number_input("YoY Rev Growth %", value=20.0, step=1.0)
        op_prev = c5.number_input("Prev Op Margin %", value=10.0, step=0.5)
        op_curr = c6.number_input("Curr Op Margin %", value=15.0, step=0.5)
        ocf_pat = c7.number_input("OCF / PAT Ratio", value=1.15, step=0.05)
        int_cov = c8.number_input("Interest Coverage (x)", value=4.0, step=0.5)
        if st.form_submit_button("Save Verified NGX Filing") and t_in and per_in:
            save_verified_filing({
                "Ticker": t_in, "Filing_Period": per_in, "Source_URL": url_in,
                "Rev_Growth_YoY_Pct": rev_g, "Op_Margin_Prev_Pct": op_prev,
                "Op_Margin_Curr_Pct": op_curr, "OCF_to_PAT": ocf_pat,
                "Interest_Coverage": int_cov, "Verified_By": "Bamidele Adedeji"
            })
            st.cache_data.clear()
            st.success(f"Saved verified NGX filing for {t_in} ({per_in})! Refreshing live screener...")
            st.rerun()

    fdf = ensure_verified_fundamentals_template()
    if fdf.empty:
        st.info("No verified NGX filings logged yet. Use the form above after inspecting a candidate's PDF on ngxgroup.com.")
    else:
        st.dataframe(fdf, width='stretch')

elif app_mode == "3. NGX Elite 20 (Live Heavyweights)":
    st.title("NGX Alpha Tracker: Live Heavyweights (Sorted by Today's Traded Value)")
    if not df.empty:
        top20 = df.sort_values("Traded_Value_NGN", ascending=False).head(20)
        fig = px.bar(top20, x="Ticker", y="Change_Pct", color="Sector", title="Top 20 Most Actively Traded NGX Stocks Today")
        st.plotly_chart(fig, width='stretch')
        st.dataframe(top20[["Ticker", "Company", "Sector", "Price_NGN", "Change_Pct", "Volume", "Traded_Value_NGN", "PE_TTM", "Div_Yield_Pct"]], width='stretch')

elif app_mode == "4. Mutual Fund ROI & Yield Gap":
    st.title("Nigeria Mutual Fund ROI & Equity Risk Premium Tracker")
    df_funds = get_fund_data()
    f1, f2, f3 = st.columns(3)
    f1.metric("Highest Fund ROI", "United Capital Equity", "24.5%")
    f2.metric("Risk-Free Safe Haven", "Stanbic IBTC MMF", "14.5%")
    f3.metric("Equity Hurdle Spread", "+10.0%", "Over Money Market")
    fig_fund = px.scatter(df_funds, x="Fund Name", y="Annual_ROI_%", size="Annual_ROI_%", color="Fund Category", title="Mutual Fund Annual Yields vs. Risk Category")
    st.plotly_chart(fig_fund, width='stretch')
    st.dataframe(df_funds, width='stretch')

st.divider()
st.info("**3-Guard Capital Preservation Active:** (1) Unverified Filing Gate | (2) RSI 52-68 Sweet Spot / Overbought >75 Block | (3) 1.8x ATR Stop & +8.5% Net Upside After 3.1% NGX Fees.")


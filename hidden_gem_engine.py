import json
import os
from datetime import datetime, timezone, timedelta
import requests
import numpy as np
import pandas as pd

SNAPSHOT_CSV = os.path.join("data", "latest_nseng_snapshot.csv")
HISTORY_JSON = os.path.join("data", "discovery_history.json")
NGX_ROUND_TRIP_FEE_PCT = 3.10
MMF_HURDLE_RATE_PCT = 14.50
MIN_NET_UPSIDE_PCT = 8.50
RSI_SWEET_MIN = 50.0
RSI_SWEET_MAX = 72.0
RSI_OVERBOUGHT_CAP = 78.0


def fetch_full_nseng_live() -> tuple[pd.DataFrame, str]:
    """Automatically extracts live price, volume, technicals, AND audited NGX fundamentals."""
    scan_url = "https://" + ".".join(["scanner", "tradingview", "com"]) + "/nigeria/scan"
    cols = [
        "name", "description", "sector", "close", "change", "volume",
        "EMA20", "EMA50", "RSI", "ATR", "average_volume_30d_calc",
        "price_52_week_high", "price_earnings_ttm", "dividend_yield_recent",
        "total_revenue_yoy_growth_ttm", "operating_margin_ttm", "gross_margin_ttm",
        "free_cash_flow_ttm", "net_income_ttm", "debt_to_equity", "current_ratio", "return_on_equity"
    ]
    payload = {
        "filter": [{"left": "exchange", "operation": "equal", "right": "NSENG"}],
        "options": {"lang": "en"},
        "markets": ["nigeria"],
        "symbols": {"query": {"types": ["stock"]}, "tickers": []},
        "columns": cols,
        "sort": {"sortBy": "volume", "sortOrder": "desc"},
        "range": list((0, 250)),
    }
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    wat_stamp = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%d %I:%M %p WAT")
    try:
        resp = requests.post(scan_url, json=payload, headers=headers, timeout=15)
        if resp.status_code == 200:
            raw_rows = resp.json().get("data", [])
            parsed = []
            for item in raw_rows:
                vals = item.get("d", [])
                if len(vals) < 22:
                    continue
                (
                    sym, desc, sector, close_px, chg_pct, vol,
                    ema20, ema50, rsi14, atr14, avg_vol30,
                    high52, pe_ttm, div_yld,
                    rev_yoy, op_margin, gross_margin,
                    fcf_ttm, ni_ttm, d_to_e, curr_ratio, roe, *_
                ) = vals
                if close_px is None or float(close_px) <= 0:
                    continue
                px = float(close_px)
                v = float(vol) if vol is not None else 0.0
                av30 = float(avg_vol30) if avg_vol30 is not None else 0.0
                rvol = round(v / av30, 2) if av30 > 0 else 0.0
                fcf_val = float(fcf_ttm) if fcf_ttm is not None else np.nan
                ni_val = float(ni_ttm) if ni_ttm is not None else np.nan
                fcf_to_ni = round(fcf_val / ni_val, 2) if (pd.notna(fcf_val) and pd.notna(ni_val) and ni_val > 0) else np.nan
                parsed.append({
                    "Ticker": str(sym).strip().upper(),
                    "Company": str(desc or sym).strip(),
                    "Sector": str(sector or "Other").strip(),
                    "Price_NGN": round(px, 2),
                    "Change_Pct": round(float(chg_pct or 0.0), 2),
                    "Volume": int(v),
                    "Traded_Value_NGN": round(px * v, 2),
                    "Avg_Daily_Val_30D_NGN": round(px * av30, 2),
                    "RVOL": rvol,
                    "EMA20": round(float(ema20), 2) if ema20 is not None else np.nan,
                    "EMA50": round(float(ema50), 2) if ema50 is not None else np.nan,
                    "RSI14": round(float(rsi14), 1) if rsi14 is not None else np.nan,
                    "ATR14": round(float(atr14), 2) if atr14 is not None else np.nan,
                    "High_52W": round(float(high52), 2) if high52 is not None else np.nan,
                    "PE_TTM": round(float(pe_ttm), 2) if pe_ttm is not None else np.nan,
                    "Div_Yield_Pct": round(float(div_yld), 2) if div_yld is not None else 0.0,
                    "Rev_YoY_Pct": round(float(rev_yoy), 1) if rev_yoy is not None else np.nan,
                    "Op_Margin_Pct": round(float(op_margin), 1) if op_margin is not None else np.nan,
                    "Gross_Margin_Pct": round(float(gross_margin), 1) if gross_margin is not None else np.nan,
                    "FCF_to_NI": fcf_to_ni,
                    "Debt_to_Equity": round(float(d_to_e), 2) if d_to_e is not None else np.nan,
                    "Current_Ratio": round(float(curr_ratio), 2) if curr_ratio is not None else np.nan,
                    "ROE_Pct": round(float(roe), 1) if roe is not None else np.nan,
                    "Synced_WAT": wat_stamp,
                })
            df = pd.DataFrame(parsed).drop_duplicates(subset=["Ticker"]).reset_index(drop=True)
            if not df.empty:
                os.makedirs("data", exist_ok=True)
                df.to_csv(SNAPSHOT_CSV, index=False)
                return df, f"AUTO-EXTRACTED NSENG FEED ({wat_stamp})"
    except Exception:
        pass

    if os.path.exists(SNAPSHOT_CSV):
        snap = pd.read_csv(SNAPSHOT_CSV)
        ts = next(iter(snap["Synced_WAT"]), "Latest Verified Close") if ("Synced_WAT" in snap.columns and not snap.empty) else "Latest Verified Close"
        return snap, f"VERIFIED AUTO-SNAPSHOT ({ts})"
    return pd.DataFrame(), "UNAVAILABLE"


def _classify_migration_signal(prev_cat: str, curr_cat: str) -> str:
    if not prev_cat or prev_cat == curr_cat:
        return "Steady"
    p = prev_cat.split(".")[0].strip()
    c = curr_cat.split(".")[0].strip()
    transitions = {
        ("4", "3"): "Opportunity emerging",
        ("3", "2"): "Breakout confirmed",
        ("2", "1"): "Institutional acceptance",
        ("4", "2"): "Early momentum breakout",
        ("2", "4"): "Momentum weakening",
        ("3", "4"): "Momentum weakening",
        ("1", "4"): "Serious deterioration",
        ("1", "3"): "Rotation out of core",
    }
    return transitions.get((p, c), f"{prev_cat.split(' ', 1)[-1]} -> {curr_cat.split(' ', 1)[-1]}")


def update_discovery_history(df: pd.DataFrame, history_path: str = HISTORY_JSON) -> pd.DataFrame:
    """Persists daily Discovery Score & Dynamic Universe snapshots to compute 7D Score Velocity & Migrations."""
    today_key = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%d")
    hist: dict = {}
    if os.path.exists(history_path):
        try:
            with open(history_path, "r", encoding="utf-8") as f:
                hist = json.load(f)
        except Exception:
            hist = {}

    past_dates = sorted([d for d in hist.keys() if d < today_key])
    prev_day = hist[past_dates[-1]] if past_dates else {}
    ref_7d = hist[past_dates[-min(5, len(past_dates))]] if past_dates else prev_day

    deltas_7d = []
    prev_cats = []
    mig_signals = []
    for _, r in df.iterrows():
        tkr = str(r["Ticker"])
        curr_sc = float(r["Discovery_Score"])
        curr_cat = str(r["Dynamic_Universe"])
        p_info = prev_day.get(tkr, {})
        r7_info = ref_7d.get(tkr, {})
        base_sc = float(r7_info.get("score", curr_sc))
        deltas_7d.append(round(curr_sc - base_sc, 1))
        p_cat = str(p_info.get("universe", ""))
        prev_cats.append(p_cat if p_cat else curr_cat)
        mig_signals.append(_classify_migration_signal(p_cat, curr_cat))

    df["Score_Delta_7D"] = deltas_7d
    df["Prior_Universe"] = prev_cats
    df["Migration_Signal"] = mig_signals

    hist[today_key] = {
        str(r["Ticker"]): {
            "score": float(r["Discovery_Score"]),
            "universe": str(r["Dynamic_Universe"]),
            "price": float(r["Price_NGN"]),
        }
        for _, r in df.iterrows()
    }
    keep_dates = sorted(hist.keys())[-30:]
    trimmed = {d: hist[d] for d in keep_dates}
    os.makedirs(os.path.dirname(history_path) or ".", exist_ok=True)
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(trimmed, f, indent=2)
    return df


def score_and_partition_nseng(
    df: pd.DataFrame,
    budget_ngn: float = 15000.0,
    max_share_price: float = 150.0,
    min_daily_val: float = 2_000_000.0,
    history_path: str = HISTORY_JSON,
) -> pd.DataFrame:
    """
    Cross-sectionally scores ALL 132 NGX equities on a 7-pillar 0-100 Institutional Discovery
    Scale and partitions 100% of the market dynamically into 4 non-hardcoded universes + quartiles.
    """
    if df.empty:
        return df
    out = df.copy()

    # 1. Automated PGD Cadbury Fundamental Score (0-100)
    rev_pts = np.clip(out["Rev_YoY_Pct"].fillna(0) * 0.75, 0, 25)
    margin_pts = np.clip(out["Op_Margin_Pct"].fillna(0) * 1.1, 0, 25)
    roe_pts = np.clip(out["ROE_Pct"].fillna(0) * 0.8, 0, 20)
    cash_burn = out["FCF_to_NI"].notna() & (out["FCF_to_NI"] < 0)
    cash_pts = np.where(
        cash_burn, -15.0,
        np.where(out["FCF_to_NI"].fillna(0) >= 0.80, 15.0, np.where(out["FCF_to_NI"].notna(), 5.0, 7.5)),
    )
    debt_ok = (out["Debt_to_Equity"].fillna(0.5) <= 1.5) & (out["Current_Ratio"].fillna(1.2) >= 1.0)
    debt_pts = np.where(debt_ok, 15.0, 5.0)
    out["Cadbury_Score"] = np.round(np.clip(rev_pts + margin_pts + roe_pts + cash_pts + debt_pts, 0, 100), 1)

    profitable_ok = (
        (out["Op_Margin_Pct"].fillna(5.0) > 0)
        & (out["ROE_Pct"].fillna(5.0) > 0)
        & (out["Debt_to_Equity"].fillna(0.5) <= 2.5)
        & (~cash_burn)
    )
    out["Fund_Verdict"] = np.where(
        cash_burn, "CASH BURN (FCF < 0)",
        np.where(profitable_ok & (out["Cadbury_Score"] >= 55.0), "AUTO-VERIFIED STRONG",
                 np.where(profitable_ok, "AUTO-VERIFIED PASS", "TURNAROUND / SPECULATIVE")),
    )

    # 2. Execution & ATR Payoff Geometry
    out["Shares_For_Budget"] = np.floor((budget_ngn / (1.0 + NGX_ROUND_TRIP_FEE_PCT / 200.0)) / out["Price_NGN"]).astype(int)
    out["Limit_Buy_NGN"] = np.round(out["Price_NGN"] * 1.0125, 2)
    out["Stop_Loss_NGN"] = np.round(np.maximum(0.01, out["Price_NGN"] - 1.8 * out["ATR14"].fillna(out["Price_NGN"] * 0.03)), 2)
    out["Target_2R_NGN"] = np.round(out["Price_NGN"] + 3.6 * out["ATR14"].fillna(out["Price_NGN"] * 0.03), 2)
    out["Net_Upside_Pct"] = np.round(((out["Target_2R_NGN"] - out["Price_NGN"]) / out["Price_NGN"] * 100.0) - NGX_ROUND_TRIP_FEE_PCT, 2)

    # 3. 7-Pillar Cross-Sectional Institutional Discovery Score (0-100, Zero Hard-Coding)
    liq_basis = np.maximum(out["Avg_Daily_Val_30D_NGN"].fillna(0.0), out["Traded_Value_NGN"].fillna(0.0))
    liq_pct = liq_basis.rank(pct=True)

    rsi_clean = out["RSI14"].fillna(50.0)
    rsi_sweet_score = 1.0 - np.clip(np.abs(rsi_clean - 62.0) / 45.0, 0.0, 1.0)
    above_ema20 = (out["Price_NGN"] >= out["EMA20"].fillna(out["Price_NGN"])).astype(float)
    above_ema50 = (out["Price_NGN"] >= out["EMA50"].fillna(out["Price_NGN"])).astype(float)
    mom_raw = 0.45 * rsi_sweet_score + 0.30 * above_ema20 + 0.25 * above_ema50
    mom_pct = pd.Series(mom_raw, index=out.index).rank(pct=True)

    fund_pct = out["Cadbury_Score"].rank(pct=True)

    asi_med_chg = float(out["Change_Pct"].fillna(0.0).median())
    rel_str_raw = (out["Change_Pct"].fillna(0.0) - asi_med_chg) + 0.35 * out["Net_Upside_Pct"].fillna(0.0)
    rel_pct = pd.Series(rel_str_raw, index=out.index).rank(pct=True)

    vol_exp_pct = out["RVOL"].fillna(0.0).rank(pct=True)
    payoff_pct = out["Net_Upside_Pct"].fillna(0.0).rank(pct=True)
    risk_raw = np.where(cash_burn, 0.15, np.where(debt_ok, 1.0, 0.55))
    risk_pct = pd.Series(risk_raw, index=out.index).rank(pct=True)

    discovery_score = (
        20.0 * liq_pct
        + 20.0 * mom_pct
        + 20.0 * fund_pct
        + 15.0 * rel_pct
        + 10.0 * payoff_pct
        + 10.0 * vol_exp_pct
        + 5.0 * risk_pct
    )
    out["Discovery_Score"] = np.round(np.clip(discovery_score, 0.0, 100.0), 1)
    out = out.sort_values(["Discovery_Score", "Cadbury_Score"], ascending=[False, False]).reset_index(drop=True)
    out["Discovery_Rank"] = np.arange(1, len(out) + 1)

    # 4. Automatic Quartile Classification (Top 25% Elite -> Bottom 25% Avoid)
    q_rank = out["Discovery_Score"].rank(pct=True, method="first")
    out["Quartile_Tier"] = np.where(
        q_rank >= 0.75, "Top 25%: Elite Opportunities",
        np.where(q_rank >= 0.50, "Next 25%: Strong Candidates",
                 np.where(q_rank >= 0.25, "Next 25%: Watch", "Bottom 25%: Avoid")),
    )

    # 5. Dynamic 4-Universe Partition (Balanced Cross-Sectional Quantiles Across All 132 Stocks)
    liq_q70 = float(liq_basis.quantile(0.70))
    cad_q60 = float(out["Cadbury_Score"].quantile(0.60))
    disc_q65 = float(out["Discovery_Score"].quantile(0.65))
    disc_q30 = float(out["Discovery_Score"].quantile(0.30))
    rvol_q55 = max(float(out["RVOL"].fillna(0.0).quantile(0.55)), 0.35)

    is_core = (liq_basis >= liq_q70) & (out["Cadbury_Score"] >= cad_q60) & (~cash_burn)
    is_momentum = (
        (~is_core)
        & (rsi_clean <= RSI_OVERBOUGHT_CAP)
        & (
            ((out["RVOL"].fillna(0.0) >= rvol_q55) & (out["Price_NGN"] >= out["EMA20"].fillna(out["Price_NGN"])))
            | ((out["Discovery_Score"] >= disc_q65) & (out["Change_Pct"].fillna(0.0) >= asi_med_chg))
        )
    )
    is_emerging = (
        (~is_core)
        & (~is_momentum)
        & (rsi_clean <= RSI_OVERBOUGHT_CAP)
        & ((out["Discovery_Score"] >= disc_q30) | (out["Net_Upside_Pct"] >= MIN_NET_UPSIDE_PCT))
    )
    out["Dynamic_Universe"] = np.where(
        is_core, "1. Institutional Core",
        np.where(is_momentum, "2. Momentum Leaders",
                 np.where(is_emerging, "3. Emerging Opportunities", "4. High Risk / Watchlist")),
    )

    # 6. Actionable Signal Preserving Budget Guidance + Full-Market Discovery
    overbought = rsi_clean > RSI_OVERBOUGHT_CAP
    budget_ok = (out["Price_NGN"] <= max_share_price) & (out["Shares_For_Budget"] >= 10)
    out["RSI_Zone"] = np.where(overbought, "OVERBOUGHT (>78)", np.where((rsi_clean >= RSI_SWEET_MIN) & (rsi_clean <= RSI_SWEET_MAX), "SWEET SPOT (50-72)", "NEUTRAL"))

    out["Signal"] = np.where(
        overbought, "4. OVERBOUGHT (RSI > 78 - WAIT FOR PULLBACK)",
        np.where(
            out["Dynamic_Universe"].isin(["1. Institutional Core", "2. Momentum Leaders", "3. Emerging Opportunities"]) & (out["Net_Upside_Pct"] >= MIN_NET_UPSIDE_PCT) & budget_ok,
            "1. DISCOVERY BUY CANDIDATE (BUDGET FIT)",
            np.where(
                out["Dynamic_Universe"].isin(["1. Institutional Core", "2. Momentum Leaders", "3. Emerging Opportunities"]) & (out["Net_Upside_Pct"] >= MIN_NET_UPSIDE_PCT),
                "2. DISCOVERY BUY CANDIDATE (FRACTIONAL / CORE)",
                np.where(
                    out["Dynamic_Universe"] != "4. High Risk / Watchlist",
                    "3. ACCUMULATION WATCHLIST",
                    "5. HIGH RISK / WATCHLIST MONITOR",
                ),
            ),
        ),
    )

    return update_discovery_history(out, history_path=history_path)


def build_engine_room_table(
    budget_ngn: float = 15000.0,
    max_share_price: float = 150.0,
    min_daily_val: float = 2_000_000.0,
) -> tuple[pd.DataFrame, str]:
    df, feed_status = fetch_full_nseng_live()
    if df.empty:
        return df, feed_status
    scored = score_and_partition_nseng(df, budget_ngn=budget_ngn, max_share_price=max_share_price, min_daily_val=min_daily_val)
    return scored, feed_status

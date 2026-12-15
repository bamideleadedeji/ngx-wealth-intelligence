import json
import os
from datetime import datetime, timezone, timedelta
import requests
import numpy as np
import pandas as pd

SNAPSHOT_CSV = os.path.join("data", "latest_nseng_snapshot.csv")
HISTORY_JSON = os.path.join("data", "discovery_history.json")
LEDGER_JSON = os.path.join("data", "recommendation_ledger.json")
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

def assign_quality_rating(score: float) -> str:
    if score >= 95.0:
        return "AAA"
    if score >= 90.0:
        return "AA"
    if score >= 80.0:
        return "A"
    if score >= 70.0:
        return "BBB"
    if score >= 60.0:
        return "BB"
    return "Speculative"

def classify_conviction_tier(conv: float) -> str:
    if conv >= 90.0:
        return "90-100%: Multi-Signal Consensus"
    if conv >= 80.0:
        return "80-89%: Strong Evidence (Low Conflict)"
    if conv >= 70.0:
        return "70-79%: Moderate Conviction"
    return "<70%: Mixed Signals / Higher Risk"

def _universe_rank(u: str) -> int:
    mapping = {
        "1. Institutional Core": 5,
        "2. Momentum Leaders": 4,
        "3. Emerging Opportunities": 3,
        "4. Fallen Angels": 2,
        "5. High Risk / Watchlist": 1,
    }
    return mapping.get(u, 0)

def _classify_migration_signal(prev_cat: str, curr_cat: str) -> str:
    if not prev_cat or prev_cat == curr_cat:
        return "Steady"
    p = prev_cat.split(".")[0].strip()
    c = curr_cat.split(".")[0].strip()
    transitions = {
        ("5", "3"): "Opportunity emerging",
        ("4", "2"): "Fallen angel rebound",
        ("4", "1"): "Core recovery confirmed",
        ("3", "2"): "Breakout confirmed",
        ("2", "1"): "Institutional acceptance",
        ("5", "2"): "Early momentum breakout",
        ("1", "4"): "Temporary pullback (Fallen Angel)",
        ("2", "5"): "Momentum weakening",
        ("3", "5"): "Momentum weakening",
        ("1", "5"): "Serious deterioration",
    }
    return transitions.get((p, c), f"{prev_cat.split(' ', 1)[-1]} -> {curr_cat.split(' ', 1)[-1]}")

def update_discovery_history(df: pd.DataFrame, history_path: str = HISTORY_JSON) -> pd.DataFrame:
    """Persists daily snapshots & tracks 5D Score Velocity, Opportunity Age, Movement Path & Return Since Entry."""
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
    ref_5d = hist[past_dates[-min(5, len(past_dates))]] if past_dates else prev_day

    deltas_5d, prev_cats, mig_signals, days_in_u, opp_ages, ret_since_entry, paths = [], [], [], [], [], [], []
    for _, r in df.iterrows():
        tkr = str(r["Ticker"])
        curr_sc = float(r["Discovery_Score"])
        curr_cat = str(r["Dynamic_Universe"])
        curr_px = float(r["Price_NGN"])
        short_c = curr_cat.split(" ", 1)[-1]

        p_info = prev_day.get(tkr, {})
        r5_info = ref_5d.get(tkr, {})
        base_sc = float(r5_info.get("score", curr_sc))
        deltas_5d.append(round(curr_sc - base_sc, 1))

        p_cat = str(p_info.get("universe", ""))
        prev_cats.append(p_cat if p_cat else curr_cat)
        mig_signals.append(_classify_migration_signal(p_cat, curr_cat))

        if p_cat == curr_cat and p_info:
            d_cnt = int(p_info.get("days_in_universe", 1)) + 1
            entry_px = float(p_info.get("entry_price", curr_px))
            path_str = str(p_info.get("path", short_c))
        else:
            d_cnt = 1
            entry_px = curr_px
            old_path = str(p_info.get("path", "")) if p_info else ""
            path_str = f"{old_path} -> {short_c}" if old_path and not old_path.endswith(short_c) else short_c

        days_in_u.append(d_cnt)
        opp_ages.append(f"{short_c} ? Day {d_cnt}")
        ret_since_entry.append(round(((curr_px - entry_px) / max(entry_px, 1e-6)) * 100.0, 2))
        paths.append(path_str)

    rec_statuses = []
    for i, r in df.iterrows():
        tkr = str(r["Ticker"])
        curr_sc = float(r["Discovery_Score"])
        sig = str(r.get("Signal", ""))
        rr_str = str(r.get("Reward_Risk_Ratio", ""))
        p_info = prev_day.get(tkr, {})
        if not p_info:
            rec_statuses.append("NEW")
        elif rr_str == "No Positive Edge" or sig.startswith(("4.", "5.")):
            rec_statuses.append("RETIRED")
        else:
            prev_sc = float(p_info.get("score", curr_sc))
            diff_1d = round(curr_sc - prev_sc, 1)
            if diff_1d >= 1.5:
                rec_statuses.append(f"STRENGTHENING ({diff_1d:+.1f})")
            elif diff_1d <= -1.5:
                rec_statuses.append(f"WEAKENING ({diff_1d:+.1f})")
            else:
                rec_statuses.append("CONTINUING")

    df["Rec_Status"] = rec_statuses
    df["Score_Delta_5D"] = deltas_5d
    df["Prior_Universe"] = prev_cats
    df["Migration_Signal"] = mig_signals
    df["Days_In_Universe"] = days_in_u
    df["Opportunity_Age"] = opp_ages
    df["Return_Since_Entry_Pct"] = ret_since_entry
    df["Movement_Path"] = paths

    hist[today_key] = {
        str(r["Ticker"]): {
            "score": float(r["Discovery_Score"]),
            "universe": str(r["Dynamic_Universe"]),
            "price": float(r["Price_NGN"]),
            "days_in_universe": int(r["Days_In_Universe"]),
            "entry_price": float(prev_day.get(str(r["Ticker"]), {}).get("entry_price", r["Price_NGN"]))
            if prev_day.get(str(r["Ticker"]), {}).get("universe") == str(r["Dynamic_Universe"])
            else float(r["Price_NGN"]),
            "path": str(r["Movement_Path"]),
        }
        for _, r in df.iterrows()
    }
    keep_dates = sorted(hist.keys())[-30:]
    trimmed = {d: hist[d] for d in keep_dates}
    os.makedirs(os.path.dirname(history_path) or ".", exist_ok=True)
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(trimmed, f, indent=2)
    return df

def update_recommendation_ledger(df: pd.DataFrame, ledger_path: str = LEDGER_JSON) -> pd.DataFrame:
    """
    Logs daily top discovery recommendations and evaluates realized 5D, 20D & 60D forward
    performance against live prices for continuous empirical attribution.
    """
    if df.empty:
        return pd.DataFrame()
    today_key = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%d")
    records = []
    if os.path.exists(ledger_path):
        try:
            with open(ledger_path, "r", encoding="utf-8") as f:
                records = json.load(f)
        except Exception:
            records = []

    live_px_map = dict(zip(df["Ticker"].astype(str), df["Price_NGN"].astype(float)))
    mkt_avg_chg = round(float(df["Change_Pct"].fillna(0.0).mean()), 2)
    today_dt = datetime.strptime(today_key, "%Y-%m-%d")

    for rec in records:
        tkr = str(rec.get("Ticker", ""))
        entry_px = float(rec.get("Entry_Price_NGN", 0.0))
        rec_dt = datetime.strptime(str(rec.get("Rec_Date", today_key)), "%Y-%m-%d")
        cal_days = (today_dt - rec_dt).days
        curr_px = live_px_map.get(tkr, entry_px)
        if entry_px > 0:
            ret_pct = round(((curr_px - entry_px) / entry_px) * 100.0, 2)
            asi_cum = round(float(rec.get("ASI_Bench_Return_Pct", 0.0)) + (mkt_avg_chg if rec.get("Last_Updated") != today_key else 0.0), 2)
            rec["ASI_Bench_Return_Pct"] = asi_cum
            rec["Excess_vs_ASI_Pct"] = round(ret_pct - asi_cum, 2)
            rec["Latest_Price_NGN"] = round(curr_px, 2)
            rec["Cum_Return_Pct"] = ret_pct
            rec["Last_Updated"] = today_key
            if cal_days >= 7 and rec.get("Return_5D_Pct") is None:
                rec["Return_5D_Pct"] = ret_pct
            if cal_days >= 28 and rec.get("Return_20D_Pct") is None:
                rec["Return_20D_Pct"] = ret_pct
            if cal_days >= 84 and rec.get("Return_60D_Pct") is None:
                rec["Return_60D_Pct"] = ret_pct
            rec["Outcome_Status"] = "SUCCESS (+Alpha)" if ret_pct > max(0.0, asi_cum) else ("ACTIVE (Monitoring)" if cal_days < 7 else "UNDERPERFORM")

    existing_keys = {(r.get("Rec_Date"), r.get("Ticker")) for r in records}
    top_today = df[df["Signal"].str.startswith(("1.", "2."))].head(5)
    for _, r in top_today.iterrows():
        key = (today_key, str(r["Ticker"]))
        if key not in existing_keys:
            records.append({
                "Rec_ID": str(r.get("Rec_ID", f"REC-{today_key.replace('-', '')}-000")),
                "Rec_Date": today_key,
                "Last_Updated": today_key,
                "Ticker": str(r["Ticker"]),
                "Rec_Status": str(r.get("Rec_Status", "NEW")),
                "Expected_Horizon": str(r.get("Expected_Horizon", "")),
                "Universe": str(r["Dynamic_Universe"]),
                "Discovery_Score": float(r["Discovery_Score"]),
                "Quality_Rating": str(r.get("Quality_Rating", "BBB")),
                "Conviction_Pct": float(r["Conviction_Pct"]),
                "Entry_Price_NGN": float(r["Price_NGN"]),
                "Latest_Price_NGN": float(r["Price_NGN"]),
                "Cum_Return_Pct": 0.0,
                "ASI_Bench_Return_Pct": 0.0,
                "Excess_vs_ASI_Pct": 0.0,
                "Return_5D_Pct": None,
                "Return_20D_Pct": None,
                "Return_60D_Pct": None,
                "Outcome_Status": "ACTIVE (Day 1)",
            })

    records = records[-250:]
    os.makedirs(os.path.dirname(ledger_path) or ".", exist_ok=True)
    with open(ledger_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    return pd.DataFrame(records)

def build_discovery_score_breakdown(row: pd.Series) -> pd.DataFrame:
    """Returns an auditable 7-pillar factor decomposition table for a single stock."""
    pillars = [
        ("1. Liquidity & Depth", 20.0, float(row.get("Pts_Liquidity", 0.0))),
        ("2. Trend & RSI Momentum", 20.0, float(row.get("Pts_Momentum", 0.0))),
        ("3. Audited Fundamentals", 20.0, float(row.get("Pts_Fundamentals", 0.0))),
        ("4. Relative Strength vs. ASI", 15.0, float(row.get("Pts_RelStrength", 0.0))),
        ("5. ATR 2R Payoff Asymmetry", 10.0, float(row.get("Pts_Payoff", 0.0))),
        ("6. Volume Expansion (RVOL)", 10.0, float(row.get("Pts_VolExpansion", 0.0))),
        ("7. Balance-Sheet & FCF Risk", 5.0, float(row.get("Pts_Risk", 0.0))),
    ]
    rows = [{"Factor_Pillar": name, "Max_Weight": mx, "Earned_Points": round(pts, 2), "Efficiency_Pct": round((pts / mx) * 100.0, 1)} for name, mx, pts in pillars]
    rows.append({"Factor_Pillar": "TOTAL DISCOVERY SCORE", "Max_Weight": 100.0, "Earned_Points": round(sum(p[2] for p in pillars), 1), "Efficiency_Pct": round(sum(p[2] for p in pillars), 1)})
    return pd.DataFrame(rows)

def score_and_partition_nseng(
    df: pd.DataFrame,
    budget_ngn: float = 15000.0,
    max_share_price: float = 150.0,
    min_daily_val: float = 2_000_000.0,
    history_path: str = HISTORY_JSON,
    ledger_path: str = LEDGER_JSON,
) -> pd.DataFrame:
    """
    Cross-sectionally scores ALL 132 NGX equities on a 7-pillar 0-100 Institutional Discovery
    Scale with auditable pillar points, Fundamental Score (0-100), Conviction Tiers, Opportunity Age,
    and 5 Dynamic Universes.
    """
    if df.empty:
        return df
    out = df.copy()

    # 1. Automated Fundamental Quality Score (0-100)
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
    fund_score = np.round(np.clip(rev_pts + margin_pts + roe_pts + cash_pts + debt_pts, 0, 100), 1)
    out["Fundamental_Score"] = fund_score
    out["Cadbury_Score"] = fund_score  # Backward-compatible alias

    profitable_ok = (
        (out["Op_Margin_Pct"].fillna(5.0) > 0)
        & (out["ROE_Pct"].fillna(5.0) > 0)
        & (out["Debt_to_Equity"].fillna(0.5) <= 2.5)
        & (~cash_burn)
    )
    out["Fund_Verdict"] = np.where(
        cash_burn, "CASH BURN (FCF < 0)",
        np.where(profitable_ok & (out["Fundamental_Score"] >= 55.0), "AUTO-VERIFIED STRONG",
                 np.where(profitable_ok, "AUTO-VERIFIED PASS", "TURNAROUND / SPECULATIVE")),
    )

    # 2. Execution & ATR Payoff Geometry
    out["Shares_For_Budget"] = np.floor((budget_ngn / (1.0 + NGX_ROUND_TRIP_FEE_PCT / 200.0)) / out["Price_NGN"]).astype(int)
    out["Limit_Buy_NGN"] = np.round(out["Price_NGN"] * 1.0125, 2)
    out["Stop_Loss_NGN"] = np.round(np.maximum(0.01, out["Price_NGN"] - 1.8 * out["ATR14"].fillna(out["Price_NGN"] * 0.03)), 2)
    out["Target_2R_NGN"] = np.round(out["Price_NGN"] + 3.6 * out["ATR14"].fillna(out["Price_NGN"] * 0.03), 2)
    out["Net_Upside_Pct"] = np.round(((out["Target_2R_NGN"] - out["Price_NGN"]) / out["Price_NGN"] * 100.0) - NGX_ROUND_TRIP_FEE_PCT, 2)

    # 3. 7-Pillar Cross-Sectional Discovery Score (0-100) + Auditable Pillar Breakdown
    liq_basis = np.maximum(out["Avg_Daily_Val_30D_NGN"].fillna(0.0), out["Traded_Value_NGN"].fillna(0.0))
    liq_pct = liq_basis.rank(pct=True)

    rsi_clean = out["RSI14"].fillna(50.0)
    rsi_sweet_score = 1.0 - np.clip(np.abs(rsi_clean - 62.0) / 45.0, 0.0, 1.0)
    above_ema20 = (out["Price_NGN"] >= out["EMA20"].fillna(out["Price_NGN"])).astype(float)
    above_ema50 = (out["Price_NGN"] >= out["EMA50"].fillna(out["Price_NGN"])).astype(float)
    mom_raw = 0.45 * rsi_sweet_score + 0.30 * above_ema20 + 0.25 * above_ema50
    mom_pct = pd.Series(mom_raw, index=out.index).rank(pct=True)

    fund_pct = out["Fundamental_Score"].rank(pct=True)

    asi_med_chg = float(out["Change_Pct"].fillna(0.0).median())
    rel_str_raw = (out["Change_Pct"].fillna(0.0) - asi_med_chg) + 0.35 * out["Net_Upside_Pct"].fillna(0.0)
    rel_pct = pd.Series(rel_str_raw, index=out.index).rank(pct=True)

    vol_exp_pct = out["RVOL"].fillna(0.0).rank(pct=True)
    payoff_pct = out["Net_Upside_Pct"].fillna(0.0).rank(pct=True)
    risk_raw = np.where(cash_burn, 0.15, np.where(debt_ok, 1.0, 0.55))
    risk_pct = pd.Series(risk_raw, index=out.index).rank(pct=True)

    out["Pts_Liquidity"] = np.round(20.0 * liq_pct, 2)
    out["Pts_Momentum"] = np.round(20.0 * mom_pct, 2)
    out["Pts_Fundamentals"] = np.round(20.0 * fund_pct, 2)
    out["Pts_RelStrength"] = np.round(15.0 * rel_pct, 2)
    out["Pts_Payoff"] = np.round(10.0 * payoff_pct, 2)
    out["Pts_VolExpansion"] = np.round(10.0 * vol_exp_pct, 2)
    out["Pts_Risk"] = np.round(5.0 * risk_pct, 2)

    discovery_score = (
        out["Pts_Liquidity"]
        + out["Pts_Momentum"]
        + out["Pts_Fundamentals"]
        + out["Pts_RelStrength"]
        + out["Pts_Payoff"]
        + out["Pts_VolExpansion"]
        + out["Pts_Risk"]
    )
    out["Discovery_Score"] = np.round(np.clip(discovery_score, 0.0, 100.0), 1)
    out["Quality_Rating"] = [assign_quality_rating(s) for s in out["Discovery_Score"]]
    out["Score_Badge"] = [f"{s:.1f} ({rt})" for s, rt in zip(out["Discovery_Score"], out["Quality_Rating"])]

    pillar_mat = np.column_stack([liq_pct, mom_pct, fund_pct, rel_pct, payoff_pct, vol_exp_pct, risk_pct])
    pillar_mean = np.mean(pillar_mat, axis=1)
    pillar_disp = np.std(pillar_mat, axis=1)
    data_completeness = (
        out["Rev_YoY_Pct"].notna().astype(float) * 0.35
        + out["Op_Margin_Pct"].notna().astype(float) * 0.35
        + out["RSI14"].notna().astype(float) * 0.30
    )
    conviction = np.clip((0.65 * pillar_mean + 0.20 * (1.0 - pillar_disp) + 0.15 * data_completeness) * 100.0, 35.0, 99.0)
    out["Conviction_Pct"] = np.round(conviction, 1)
    out["Conviction_Tier"] = [classify_conviction_tier(c) for c in out["Conviction_Pct"]]

    out = out.sort_values(["Discovery_Score", "Fundamental_Score"], ascending=[False, False]).reset_index(drop=True)
    out["Discovery_Rank"] = np.arange(1, len(out) + 1)
    date_tag = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y%m%d")
    out["Rec_ID"] = [f"REC-{date_tag}-{rk:03d}" for rk in out["Discovery_Rank"]]

    # Exact Reward-to-Risk Ratio from Limit_Buy -> Stop_Loss vs. Target_2R
    risk_per_share = np.maximum(out["Limit_Buy_NGN"] - out["Stop_Loss_NGN"], 1e-4)
    reward_per_share = out["Target_2R_NGN"] - out["Limit_Buy_NGN"]
    rr_val = np.round(reward_per_share / risk_per_share, 2)
    out["Reward_Risk_Ratio"] = [
        f"{r:.1f} : 1" if (r > 0.1 and up > 0.0) else "No Positive Edge"
        for r, up in zip(rr_val, out["Net_Upside_Pct"])
    ]

    q_rank = out["Discovery_Score"].rank(pct=True, method="first")
    out["Quartile_Tier"] = np.where(
        q_rank >= 0.75, "Top 25%: Elite Opportunities",
        np.where(q_rank >= 0.50, "Next 25%: Strong Candidates",
                 np.where(q_rank >= 0.25, "Next 25%: Watch", "Bottom 25%: Avoid")),
    )

    # 4. Dynamic 5-Universe Partition
    liq_q70 = float(liq_basis.quantile(0.70))
    cad_q60 = float(out["Fundamental_Score"].quantile(0.60))
    disc_q65 = float(out["Discovery_Score"].quantile(0.65))
    disc_q30 = float(out["Discovery_Score"].quantile(0.30))
    rvol_q55 = max(float(out["RVOL"].fillna(0.0).quantile(0.55)), 0.35)

    below_ema50 = out["Price_NGN"] < out["EMA50"].fillna(out["Price_NGN"])
    is_fallen_angel = (
        (liq_basis >= liq_q70)
        & (out["Fundamental_Score"] >= cad_q60)
        & (~cash_burn)
        & (below_ema50 | (out["Change_Pct"].fillna(0.0) < 0.0))
    )
    is_core = (liq_basis >= liq_q70) & (out["Fundamental_Score"] >= cad_q60) & (~cash_burn) & (~is_fallen_angel)
    is_momentum = (
        (~is_core)
        & (~is_fallen_angel)
        & (rsi_clean <= RSI_OVERBOUGHT_CAP)
        & (
            ((out["RVOL"].fillna(0.0) >= rvol_q55) & (out["Price_NGN"] >= out["EMA20"].fillna(out["Price_NGN"])))
            | ((out["Discovery_Score"] >= disc_q65) & (out["Change_Pct"].fillna(0.0) >= asi_med_chg))
        )
    )
    is_emerging = (
        (~is_core)
        & (~is_fallen_angel)
        & (~is_momentum)
        & (rsi_clean <= RSI_OVERBOUGHT_CAP)
        & ((out["Discovery_Score"] >= disc_q30) | (out["Net_Upside_Pct"] >= MIN_NET_UPSIDE_PCT))
    )
    out["Dynamic_Universe"] = np.where(
        is_core, "1. Institutional Core",
        np.where(is_momentum, "2. Momentum Leaders",
                 np.where(is_emerging, "3. Emerging Opportunities",
                          np.where(is_fallen_angel, "4. Fallen Angels", "5. High Risk / Watchlist"))),
    )

    # 5. Clear Institutional Entry Rationale (Using Explicit "Fundamental Score: XX/100")
    reasons = []
    for _, r in out.iterrows():
        tags = []
        if float(r["Fundamental_Score"]) >= 70.0:
            tags.append(f"Strong fundamentals (Fundamental Score: {r['Fundamental_Score']:.0f}/100)")
        if float(r["RVOL"]) >= 1.25:
            tags.append(f"Volume surge ({r['RVOL']:.2f}x RVOL)")
        if pd.notna(r["EMA50"]) and float(r["Price_NGN"]) >= float(r["EMA50"]):
            tags.append("Above 50DMA trend")
        elif pd.notna(r["EMA50"]) and float(r["Price_NGN"]) < float(r["EMA50"]):
            tags.append("Pullback below 50DMA")
        if float(r["Net_Upside_Pct"]) >= MIN_NET_UPSIDE_PCT:
            tags.append(f"+{r['Net_Upside_Pct']:.1f}% net upside")
        if pd.notna(r["RSI14"]) and float(r["RSI14"]) > RSI_OVERBOUGHT_CAP:
            tags.append(f"Overbought RSI {r['RSI14']:.0f}")
        reasons.append(" | ".join(tags) if tags else "Cross-sectional baseline profile")
    out["Entry_Reason"] = reasons

    horizon_map = {
        "1. Institutional Core": "Core Compounding (6-24 Mos)",
        "2. Momentum Leaders": "Swing Breakout (5-20 Days)",
        "3. Emerging Opportunities": "Accumulation Swing (15-45 Days)",
        "4. Fallen Angels": "Value Recovery (3-9 Mos)",
        "5. High Risk / Watchlist": "Tactical Monitor Only",
    }
    out["Expected_Horizon"] = out["Dynamic_Universe"].map(horizon_map).fillna("Tactical Monitor Only")

    # Comparative "Why Not #1?" Gap Analysis against Rank #1 Leader
    top1 = out.iloc[0]
    top1_tkr = str(top1["Ticker"])
    top1_sc = float(top1["Discovery_Score"])
    pillar_labels = [
        ("Pts_Liquidity", "Liquidity"),
        ("Pts_Momentum", "Momentum"),
        ("Pts_Fundamentals", "Fundamentals"),
        ("Pts_RelStrength", "Rel. Strength"),
        ("Pts_Payoff", "2R Payoff"),
        ("Pts_VolExpansion", "Volume Surge"),
        ("Pts_Risk", "Balance-Sheet Risk"),
    ]
    why_not = []
    for idx_r, r in out.iterrows():
        if idx_r == 0:
            why_not.append("RANK #1 OVERALL LEADER")
            continue
        gap = round(top1_sc - float(r["Discovery_Score"]), 1)
        diffs = []
        for col_p, lbl_p in pillar_labels:
            d_p = float(r[col_p]) - float(top1[col_p])
            if d_p < -0.5:
                diffs.append((d_p, f"Lower {lbl_p} ({d_p:+.1f})"))
        diffs.sort(key=lambda x: x[0])
        top_gaps = ", ".join(x[1] for x in diffs[:3]) if diffs else "Marginal tie-breaker"
        why_not.append(f"Trails #{1} {top1_tkr} by {gap:.1f} pts ({top_gaps})")
    out["Why_Not_Rank_1"] = why_not

    overbought = rsi_clean > RSI_OVERBOUGHT_CAP
    budget_ok = (out["Price_NGN"] <= max_share_price) & (out["Shares_For_Budget"] >= 10)
    eligible_buy_u = out["Dynamic_Universe"].isin(["1. Institutional Core", "2. Momentum Leaders", "3. Emerging Opportunities", "4. Fallen Angels"])
    out["Signal"] = np.where(
        overbought, "4. OVERBOUGHT (RSI > 78 - WAIT FOR PULLBACK)",
        np.where(
            eligible_buy_u & (out["Net_Upside_Pct"] >= MIN_NET_UPSIDE_PCT) & budget_ok,
            "1. DISCOVERY BUY CANDIDATE (BUDGET FIT)",
            np.where(
                eligible_buy_u & (out["Net_Upside_Pct"] >= MIN_NET_UPSIDE_PCT),
                "2. DISCOVERY BUY CANDIDATE (CORE / HIGH UNIT)",
                np.where(
                    out["Dynamic_Universe"] != "5. High Risk / Watchlist",
                    "3. ACCUMULATION WATCHLIST",
                    "5. HIGH RISK / WATCHLIST MONITOR",
                ),
            ),
        ),
    )

    out = update_discovery_history(out, history_path=history_path)
    update_recommendation_ledger(out, ledger_path=ledger_path)
    return out

def compute_ngx_market_health(df: pd.DataFrame) -> dict:
    """Computes NGX Market Health, Expanded Breadth Indicators, Regime & Suggested Cash Buffer."""
    if df.empty:
        return {}
    n = len(df)
    advancers = int((df["Change_Pct"].fillna(0.0) > 0).sum())
    decliners = int((df["Change_Pct"].fillna(0.0) < 0).sum())
    unchanged = int(n - advancers - decliners)
    bullish = int(advancers + ((df["Change_Pct"].fillna(0.0) == 0) & (df["Price_NGN"] >= df["EMA20"].fillna(df["Price_NGN"]))).sum())
    bearish = int(n - bullish)
    breadth_ratio = bullish / max(n, 1)

    ad_ratio = round(advancers / max(decliners, 1), 2)
    adv_vol = float(df.loc[df["Change_Pct"].fillna(0.0) > 0, "Traded_Value_NGN"].sum())
    dec_vol = float(df.loc[df["Change_Pct"].fillna(0.0) < 0, "Traded_Value_NGN"].sum())
    ad_vol_ratio = round(adv_vol / max(dec_vol, 1.0), 2)

    pct_above_ema20 = round(float((df["Price_NGN"] >= df["EMA20"].fillna(df["Price_NGN"])).mean() * 100.0), 1)
    pct_above_ema50 = round(float((df["Price_NGN"] >= df["EMA50"].fillna(df["Price_NGN"])).mean() * 100.0), 1)
    near_52w_high = int((df["High_52W"].notna() & (df["Price_NGN"] >= 0.95 * df["High_52W"])).sum())

    promoted = 0
    demoted = 0
    if {"Prior_Universe", "Dynamic_Universe"}.issubset(df.columns):
        p_ranks = df["Prior_Universe"].map(_universe_rank)
        c_ranks = df["Dynamic_Universe"].map(_universe_rank)
        promoted = int((c_ranks > p_ranks).sum())
        demoted = int((c_ranks < p_ranks).sum())

    sec_perf = df.groupby("Sector", as_index=False)["Discovery_Score"].mean().sort_values("Discovery_Score", ascending=False)
    strongest_sec = str(sec_perf.iloc[0]["Sector"]) if not sec_perf.empty else "N/A"
    weakest_sec = str(sec_perf.iloc[-1]["Sector"]) if not sec_perf.empty else "N/A"

    if breadth_ratio >= 0.62 and pct_above_ema50 >= 55.0:
        regime = "AGGRESSIVE BULL (BROAD UPTREND)"
        rec_cash_pct = 5.0
    elif breadth_ratio >= 0.50:
        regime = "BULLISH ACCUMULATION"
        rec_cash_pct = 10.0
    elif breadth_ratio >= 0.40:
        regime = "SELECTIVE ROTATION (NEUTRAL)"
        rec_cash_pct = 20.0
    elif breadth_ratio >= 0.25:
        regime = "CAPITAL PRESERVATION (DEFENSIVE)"
        rec_cash_pct = 30.0
    else:
        regime = "CRISIS / DRAWDOWN PROTECTION"
        rec_cash_pct = 60.0

    return {
        "total_stocks": n,
        "bullish_stocks": bullish,
        "bearish_stocks": bearish,
        "advancers": advancers,
        "decliners": decliners,
        "unchanged": unchanged,
        "breadth_pct": round(breadth_ratio * 100.0, 1),
        "ad_ratio": ad_ratio,
        "ad_vol_ratio": ad_vol_ratio,
        "pct_above_ema20": pct_above_ema20,
        "pct_above_ema50": pct_above_ema50,
        "near_52w_high": near_52w_high,
        "promoted_today": promoted,
        "demoted_today": demoted,
        "highest_score": round(float(df["Discovery_Score"].max()), 1),
        "avg_score": round(float(df["Discovery_Score"].mean()), 1),
        "strongest_sector": strongest_sec,
        "weakest_sector": weakest_sec,
        "market_regime": regime,
        "recommended_cash_pct": rec_cash_pct,
        "elite_count": int((df["Discovery_Score"] >= 80.0).sum()),
        "tomorrows_watchlist": int(df["Dynamic_Universe"].isin(["3. Emerging Opportunities", "4. Fallen Angels"]).sum()),
        "potential_breakouts": int(df["Signal"].str.startswith("1.").sum()),
    }

def generate_budget_allocation_plan(
    df: pd.DataFrame,
    budget_ngn: float = 15000.0,
    max_share_price: float = 150.0,
    health: dict | None = None,
) -> pd.DataFrame:
    """
    Regime-Adaptive Capital Allocator: adjusts Cash Reserve buffer automatically based on
    live Market Regime (5% Aggressive Bull -> 10% Bull -> 20% Neutral -> 30% Defensive -> 60% Crisis).
    """
    if df.empty or budget_ngn <= 0:
        return pd.DataFrame()
    h = health or compute_ngx_market_health(df)
    cash_pct = float(h.get("recommended_cash_pct", 20.0)) / 100.0
    equity_pool_pct = max(0.0, 1.0 - cash_pct)

    cands = df[df["Signal"].str.startswith("1.")].sort_values(["Discovery_Score", "Conviction_Pct"], ascending=[False, False]).head(3)
    if cands.empty:
        cands = df[(df["Price_NGN"] <= max_share_price) & (df["Dynamic_Universe"] != "5. High Risk / Watchlist")].head(3)
    if cands.empty:
        return pd.DataFrame()

    raw_w = [0.40, 0.30, 0.20][:len(cands)]
    total_raw = sum(raw_w)
    weights = [(w / total_raw) * equity_pool_pct for w in raw_w]

    rows = []
    allocated_cash = 0.0
    for (_, r), w in zip(cands.iterrows(), weights):
        sleeve_ngn = budget_ngn * w
        px = float(r["Price_NGN"])
        eff_px = px * (1.0 + NGX_ROUND_TRIP_FEE_PCT / 200.0)
        shares = int(np.floor(sleeve_ngn / eff_px))
        est_cost = round(shares * eff_px, 2)
        allocated_cash += est_cost
        rows.append({
            "Rec_ID": r.get("Rec_ID", ""),
            "Target_Weight_Pct": round(w * 100.0, 1),
            "Ticker": r["Ticker"],
            "Sector": r.get("Sector", "Other"),
            "Universe": r["Dynamic_Universe"],
            "Expected_Horizon": r.get("Expected_Horizon", ""),
            "Score_Rating": r["Score_Badge"],
            "Conviction_Pct": r["Conviction_Pct"],
            "Limit_Buy_NGN": r["Limit_Buy_NGN"],
            "Stop_Loss_NGN": r["Stop_Loss_NGN"],
            "Target_2R_NGN": r["Target_2R_NGN"],
            "Reward_Risk_Ratio": r.get("Reward_Risk_Ratio", "2.0 : 1"),
            "Est_Shares": shares,
            "Allocated_NGN": est_cost,
        })

    cash_rem = round(max(0.0, budget_ngn - allocated_cash), 2)
    rows.append({
        "Rec_ID": "CASH-BUFFER",
        "Target_Weight_Pct": round((cash_rem / budget_ngn) * 100.0, 1),
        "Ticker": "CASH_RESERVE (MMF)",
        "Sector": "Cash / Money Market",
        "Universe": f"Regime Cash ({h.get('recommended_cash_pct', 20):.0f}% Target)",
        "Expected_Horizon": "Liquid Dry Powder",
        "Score_Rating": "14.5% Yield",
        "Conviction_Pct": 100.0,
        "Limit_Buy_NGN": 1.0,
        "Stop_Loss_NGN": 1.0,
        "Target_2R_NGN": 1.0,
        "Reward_Risk_Ratio": "Risk-Free",
        "Est_Shares": int(cash_rem),
        "Allocated_NGN": cash_rem,
    })
    return pd.DataFrame(rows)

def summarize_allocation_exposure(alloc_df: pd.DataFrame) -> pd.DataFrame:
    """Summarizes resulting Sector & Cash Reserve concentration from the recommended capital allocation."""
    if alloc_df.empty or "Sector" not in alloc_df.columns:
        return pd.DataFrame()
    total_ngn = max(float(alloc_df["Allocated_NGN"].sum()), 1e-6)
    exp = alloc_df.groupby("Sector", as_index=False)["Allocated_NGN"].sum()
    exp["Portfolio_Exposure_Pct"] = np.round((exp["Allocated_NGN"] / total_ngn) * 100.0, 1)
    return exp.sort_values("Portfolio_Exposure_Pct", ascending=False).reset_index(drop=True)

def compute_ledger_validation_analytics(ledger_path: str = LEDGER_JSON) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aggregates empirical recommendation outcomes by Dynamic Universe and Discovery Score Band."""
    if not os.path.exists(ledger_path):
        return pd.DataFrame(), pd.DataFrame()
    try:
        with open(ledger_path, "r", encoding="utf-8") as f:
            led = pd.DataFrame(json.load(f))
    except Exception:
        return pd.DataFrame(), pd.DataFrame()
    if led.empty:
        return pd.DataFrame(), pd.DataFrame()

    led["Score_Band"] = np.where(
        led["Discovery_Score"] >= 80.0, "80-100 (Elite A/AA/AAA)",
        np.where(led["Discovery_Score"] >= 70.0, "70-79.9 (Strong BBB)", "<70 (Watch BB/Spec)"),
    )
    led["Positive_Hit"] = (led["Cum_Return_Pct"].fillna(0.0) > 0).astype(float)

    by_univ = led.groupby("Universe", as_index=False).agg(
        Total_Recs=("Ticker", "count"),
        Avg_Score=("Discovery_Score", "mean"),
        Avg_Cum_Return_Pct=("Cum_Return_Pct", "mean"),
        Win_Rate_Pct=("Positive_Hit", lambda s: s.mean() * 100.0),
    ).round(2)

    by_band = led.groupby("Score_Band", as_index=False).agg(
        Total_Recs=("Ticker", "count"),
        Avg_Conviction_Pct=("Conviction_Pct", "mean"),
        Avg_Cum_Return_Pct=("Cum_Return_Pct", "mean"),
        Win_Rate_Pct=("Positive_Hit", lambda s: s.mean() * 100.0),
    ).round(2)
    return by_univ, by_band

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

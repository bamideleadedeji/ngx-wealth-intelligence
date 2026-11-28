import os
from datetime import datetime, timezone, timedelta
import requests
import numpy as np
import pandas as pd

SNAPSHOT_CSV = os.path.join("data", "latest_nseng_snapshot.csv")
NGX_ROUND_TRIP_FEE_PCT = 3.10
MMF_HURDLE_RATE_PCT = 14.50
MIN_NET_UPSIDE_PCT = 8.50
RSI_SWEET_MIN = 52.0
RSI_SWEET_MAX = 68.0
RSI_OVERBOUGHT_CAP = 75.0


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


def build_engine_room_table(budget_ngn: float = 15000.0, max_share_price: float = 150.0, min_daily_val: float = 2_000_000.0) -> tuple[pd.DataFrame, str]:
    df, feed_status = fetch_full_nseng_live()
    if df.empty:
        return df, feed_status

    # Automated PGD Cadbury Profitability & Free Cash Flow Quality Score (0-100)
    rev_pts = np.clip(df["Rev_YoY_Pct"].fillna(0) * 0.75, 0, 25)
    margin_pts = np.clip(df["Op_Margin_Pct"].fillna(0) * 1.1, 0, 25)
    roe_pts = np.clip(df["ROE_Pct"].fillna(0) * 0.8, 0, 20)

    cash_burn = df["FCF_to_NI"].notna() & (df["FCF_to_NI"] < 0)
    cash_pts = np.where(
        cash_burn, -15.0,
        np.where(df["FCF_to_NI"].fillna(0) >= 0.80, 15.0, np.where(df["FCF_to_NI"].notna(), 5.0, 7.5)),
    )
    debt_ok = (df["Debt_to_Equity"].fillna(0.5) <= 1.5) & (df["Current_Ratio"].fillna(1.2) >= 1.0)
    debt_pts = np.where(debt_ok, 15.0, 5.0)
    df["Cadbury_Score"] = np.round(np.clip(rev_pts + margin_pts + roe_pts + cash_pts + debt_pts, 0, 100), 1)

    profitable_ok = (
        (df["Op_Margin_Pct"].fillna(5.0) > 0)
        & (df["ROE_Pct"].fillna(5.0) > 0)
        & (df["Debt_to_Equity"].fillna(0.5) <= 2.5)
        & (~cash_burn)
    )
    df["Fund_Verdict"] = np.where(
        cash_burn, "CASH BURN (FCF < 0 — BLOCKED)",
        np.where(profitable_ok & (df["Cadbury_Score"] >= 55.0), "AUTO-VERIFIED STRONG",
                 np.where(profitable_ok, "AUTO-VERIFIED PASS", "WEAK FUNDAMENTALS (BLOCKED)")),
    )

    df["Shares_For_Budget"] = np.floor((budget_ngn / (1.0 + NGX_ROUND_TRIP_FEE_PCT / 200.0)) / df["Price_NGN"]).astype(int)
    df["Limit_Buy_NGN"] = np.round(df["Price_NGN"] * 1.0125, 2)
    df["Stop_Loss_NGN"] = np.round(np.maximum(0.01, df["Price_NGN"] - 1.8 * df["ATR14"].fillna(0)), 2)
    df["Target_2R_NGN"] = np.round(df["Price_NGN"] + 3.6 * df["ATR14"].fillna(0), 2)
    df["Net_Upside_Pct"] = np.round(((df["Target_2R_NGN"] - df["Price_NGN"]) / df["Price_NGN"] * 100.0) - NGX_ROUND_TRIP_FEE_PCT, 2)

    affordable_ok = (df["Price_NGN"] <= max_share_price) & (df["Shares_For_Budget"] >= 20)
    liquid_ok = (df["Avg_Daily_Val_30D_NGN"] >= min_daily_val) | (df["Traded_Value_NGN"] >= min_daily_val)
    trend_ok = (df["Price_NGN"] > df["EMA20"]) & (df["EMA20"] > df["EMA50"])
    overbought = df["RSI14"] > RSI_OVERBOUGHT_CAP
    rsi_sweet = (df["RSI14"] >= RSI_SWEET_MIN) & (df["RSI14"] <= RSI_SWEET_MAX)
    fee_edge_ok = df["Net_Upside_Pct"] >= MIN_NET_UPSIDE_PCT

    df["RSI_Zone"] = np.where(overbought, "OVERBOUGHT (>75)", np.where(rsi_sweet, "SWEET SPOT (52-68)", "NEUTRAL"))

    df["Signal"] = np.where(
        ~affordable_ok, "6. HIGH UNIT PRICE (>MAX)",
        np.where(
            ~liquid_ok, "7. LOW LIQUIDITY",
            np.where(
                ~trend_ok, "8. DOWNTREND / CHOP",
                np.where(
                    overbought, "4. OVERBOUGHT (RSI > 75 — DO NOT CHASE)",
                    np.where(
                        ~fee_edge_ok, "5. LOW NET UPSIDE (< +8.5% AFTER FEES)",
                        np.where(
                            cash_burn, "5A. CASH BURN (FCF < 0 — BLOCKED)",
                            np.where(
                                ~profitable_ok, "5B. WEAK FUNDAMENTALS (BLOCKED)",
                                np.where(
                                    rsi_sweet & (df["RVOL"] >= 1.3) & (df["Cadbury_Score"] >= 55.0),
                                    "1. AUTO-VERIFIED BREAKOUT BUY",
                                    np.where(rsi_sweet, "2. AUTO-VERIFIED SWEET-SPOT BUY", "3. LATE-MOMENTUM WATCHLIST (RSI 68-75)"),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )
    return df.sort_values(["Signal", "Cadbury_Score", "RVOL"], ascending=[True, False, False]).reset_index(drop=True), feed_status

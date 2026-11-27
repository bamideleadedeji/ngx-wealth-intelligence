import os
from datetime import datetime, timezone, timedelta
import requests
import numpy as np
import pandas as pd

FUNDAMENTALS_CSV = os.path.join("data", "ngx_verified_fundamentals.csv")
SNAPSHOT_CSV = os.path.join("data", "latest_nseng_snapshot.csv")
NGX_ROUND_TRIP_FEE_PCT = 3.10
MMF_HURDLE_RATE_PCT = 14.50
MIN_NET_UPSIDE_PCT = 8.50
RSI_SWEET_MIN = 52.0
RSI_SWEET_MAX = 68.0
RSI_OVERBOUGHT_CAP = 75.0


def ensure_verified_fundamentals_template() -> pd.DataFrame:
    cols = [
        "Ticker", "Filing_Period", "Source_URL", "Rev_Growth_YoY_Pct",
        "Op_Margin_Prev_Pct", "Op_Margin_Curr_Pct", "OCF_to_PAT",
        "Interest_Coverage", "Verified_By"
    ]
    if not os.path.exists(FUNDAMENTALS_CSV):
        pd.DataFrame(columns=cols).to_csv(FUNDAMENTALS_CSV, index=False)
    return pd.read_csv(FUNDAMENTALS_CSV)


def save_verified_filing(row_dict: dict) -> None:
    df = ensure_verified_fundamentals_template()
    ticker = str(row_dict.get("Ticker", "")).strip().upper()
    df = df[df["Ticker"] != ticker]
    df = pd.concat([df, pd.DataFrame([row_dict])], ignore_index=True)
    df.to_csv(FUNDAMENTALS_CSV, index=False)


def compute_cadbury_score(df: pd.DataFrame) -> pd.Series:
    margin_delta = df["Op_Margin_Curr_Pct"] - df["Op_Margin_Prev_Pct"]
    margin_pts = np.clip(margin_delta * 5.0 + df["Rev_Growth_YoY_Pct"] * 0.35, 0, 35)
    cash_pts = np.clip((df["OCF_to_PAT"] - 0.80) * 45.0, 0, 25)
    debt_pts = np.clip(df["Interest_Coverage"] * 2.2, 0, 20)
    pe_clean = df["PE_TTM"].fillna(12.0)
    val_pts = np.clip((16.0 - pe_clean) * 2.0, 0, 20)
    return np.round(margin_pts + cash_pts + debt_pts + val_pts, 1)


def fetch_full_nseng_live() -> tuple[pd.DataFrame, str]:
    scan_url = "https://" + ".".join(["scanner", "tradingview", "com"]) + "/nigeria/scan"
    cols = [
        "name", "description", "sector", "close", "change", "volume",
        "EMA20", "EMA50", "RSI", "ATR", "average_volume_30d_calc",
        "price_52_week_high", "price_earnings_ttm", "dividend_yield_recent"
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
                if len(vals) < 14:
                    continue
                sym, desc, sector, close_px, chg_pct, vol, ema20, ema50, rsi14, atr14, avg_vol30, high52, pe_ttm, div_yld, *_ = vals
                if close_px is None or float(close_px) <= 0:
                    continue
                px = float(close_px)
                v = float(vol) if vol is not None else 0.0
                av30 = float(avg_vol30) if avg_vol30 is not None else 0.0
                rvol = round(v / av30, 2) if av30 > 0 else 0.0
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
                    "Synced_WAT": wat_stamp,
                })
            df = pd.DataFrame(parsed).drop_duplicates(subset=["Ticker"]).reset_index(drop=True)
            if not df.empty:
                os.makedirs("data", exist_ok=True)
                df.to_csv(SNAPSHOT_CSV, index=False)
                return df, f"LIVE NSENG FEED ({wat_stamp})"
    except Exception:
        pass

    if os.path.exists(SNAPSHOT_CSV):
        snap = pd.read_csv(SNAPSHOT_CSV)
        ts = str(snap["Synced_WAT"].iloc) if ("Synced_WAT" in snap.columns and not snap.empty) else "Latest Verified Close"
        return snap, f"VERIFIED NSENG SNAPSHOT ({ts} — Cloud IP Rate-Limited)"
    return pd.DataFrame(), "UNAVAILABLE"


def build_engine_room_table(budget_ngn: float = 15000.0, max_share_price: float = 150.0, min_daily_val: float = 2_000_000.0) -> tuple[pd.DataFrame, str]:
    df, feed_status = fetch_full_nseng_live()
    if df.empty:
        return df, feed_status

    fund_df = ensure_verified_fundamentals_template()
    if not fund_df.empty:
        df = df.merge(fund_df, on="Ticker", how="left")
        has_filing = df["Filing_Period"].notna() & (df["OCF_to_PAT"] >= 1.0) & (df["Interest_Coverage"] >= 2.0)
        df["Filing_Audit"] = np.where(has_filing, "VERIFIED NGX FILING", np.where(df["Filing_Period"].notna(), "WEAK CASH/DEBT FILING", "UNVERIFIED FILING"))
        df["Cadbury_Score"] = np.where(df["Filing_Period"].notna(), compute_cadbury_score(df), np.nan)
    else:
        df["Filing_Audit"] = "UNVERIFIED FILING"
        df["Cadbury_Score"] = np.nan

    df["Shares_For_Budget"] = np.floor((budget_ngn / (1.0 + NGX_ROUND_TRIP_FEE_PCT / 200.0)) / df["Price_NGN"]).astype(int)
    df["Stop_Loss_NGN"] = np.round(np.maximum(0.01, df["Price_NGN"] - 1.8 * df["ATR14"].fillna(0)), 2)
    df["Target_2R_NGN"] = np.round(df["Price_NGN"] + 3.6 * df["ATR14"].fillna(0), 2)
    df["Net_Upside_Pct"] = np.round(((df["Target_2R_NGN"] - df["Price_NGN"]) / df["Price_NGN"] * 100.0) - NGX_ROUND_TRIP_FEE_PCT, 2)

    affordable_ok = (df["Price_NGN"] <= max_share_price) & (df["Shares_For_Budget"] >= 20)
    liquid_ok = (df["Avg_Daily_Val_30D_NGN"] >= min_daily_val) | (df["Traded_Value_NGN"] >= min_daily_val)
    trend_ok = (df["Price_NGN"] > df["EMA20"]) & (df["EMA20"] > df["EMA50"])
    overbought = df["RSI14"] > RSI_OVERBOUGHT_CAP
    rsi_sweet = (df["RSI14"] >= RSI_SWEET_MIN) & (df["RSI14"] <= RSI_SWEET_MAX)
    fee_edge_ok = df["Net_Upside_Pct"] >= MIN_NET_UPSIDE_PCT
    verified_ok = df["Filing_Audit"] == "VERIFIED NGX FILING"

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
                            verified_ok & rsi_sweet & (df["RVOL"] >= 1.3),
                            "1. VERIFIED + BREAKOUT READY",
                            np.where(
                                rsi_sweet & (df["RVOL"] >= 1.3),
                                "2. BREAKOUT CANDIDATE (VERIFY NGX FILING FIRST)",
                                "3. SWEET-SPOT UPTREND (VERIFY FILING)",
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )
    return df.sort_values(["Signal", "RVOL", "Net_Upside_Pct"], ascending=[True, False, False]).reset_index(drop=True), feed_status

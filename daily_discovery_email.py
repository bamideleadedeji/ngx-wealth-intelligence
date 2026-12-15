import os
import smtplib
from email.message import EmailMessage
from hidden_gem_engine import build_engine_room_table, compute_ngx_market_health, generate_budget_allocation_plan, summarize_allocation_exposure

def run_daily_discovery():
    budget = 15000.0
    df, status = build_engine_room_table(budget_ngn=budget, max_share_price=150.0, min_daily_val=2000000.0)
    if df.empty:
        print("NSENG feed unavailable; skipping email.")
        return

    health = compute_ngx_market_health(df)
    u_counts = df["Dynamic_Universe"].value_counts()
    top_disc = df.head(10)
    alloc_df = generate_budget_allocation_plan(df, budget_ngn=budget, max_share_price=150.0, health=health)

    lines = [
        "NGX WEALTH INTELLIGENCE ? INSTITUTIONAL MARKET DISCOVERY BRIEF",
        f"Feed Status: {status}",
        f"Market Regime: {health['market_regime']} (Target Cash Buffer: {health['recommended_cash_pct']:.0f}%)",
        f"Breadth: {health['bullish_stocks']} Bullish / {health['bearish_stocks']} Bearish ({health['breadth_pct']}%) | A/D Ratio: {health['ad_ratio']}x | A/D Vol: {health['ad_vol_ratio']}x | >50DMA: {health['pct_above_ema50']}%",
        f"Promoted Today: +{health['promoted_today']} | Demoted Today: -{health['demoted_today']} | Strongest Sector: {health['strongest_sector']}",
        f"5-Universe Coverage ({len(df)} Stocks): Core={int(u_counts.get('1. Institutional Core', 0))} | Momentum={int(u_counts.get('2. Momentum Leaders', 0))} | Emerging={int(u_counts.get('3. Emerging Opportunities', 0))} | Fallen Angels={int(u_counts.get('4. Fallen Angels', 0))} | Watchlist={int(u_counts.get('5. High Risk / Watchlist', 0))}",
        "-" * 86,
        "TOP 10 DISCOVERY RANKINGS (SCORE + RATING + CONVICTION + AGE + RATIONALE):",
    ]
    for _, r in top_disc.iterrows():
        lines.append(
            f"{r['Rec_ID']} [{r['Rec_Status']}] | #{int(r['Discovery_Rank']):<3} {r['Ticker']:<10} | {r['Score_Badge']:<14} | R/R: {r['Reward_Risk_Ratio']:<7} | "
            f"{r['Expected_Horizon']:<28} | {r['Why_Not_Rank_1']}"
        )

    lines += ["-" * 86, f"REGIME-ADAPTIVE CAPITAL ALLOCATION PLAN (BUDGET: NGN {budget:,.0f}):"]
    for _, a in alloc_df.iterrows():
        lines.append(
            f"  {a['Target_Weight_Pct']:>5.1f}% -> {a['Ticker']:<18} ({a['Rec_ID']}) | Shares: {int(a['Est_Shares']):<5} | NGN {a['Allocated_NGN']:>8,.2f} | R/R: {a['Reward_Risk_Ratio']}"
        )
    exp_df = summarize_allocation_exposure(alloc_df)
    if not exp_df.empty:
        lines.append("  Resulting Sector Exposure: " + " | ".join(f"{x['Sector']}: {x['Portfolio_Exposure_Pct']:.1f}%" for _, x in exp_df.iterrows()))

    body = "\n".join(lines)
    print(body)

    g_user = os.getenv("GMAIL_USER", "").strip()
    g_pass = os.getenv("GMAIL_APP_PASSWORD", "").strip()
    g_to = (os.getenv("GMAIL_TO") or g_user).strip()
    if not g_user or not g_pass:
        print("GMAIL secrets not set in repo; snapshot updated without email.")
        return

    msg = EmailMessage()
    msg["Subject"] = f"NGX Institutional Brief ({health['market_regime']} | Cash {health['recommended_cash_pct']:.0f}% | Top: {top_disc.iloc[0]['Ticker']} {top_disc.iloc[0]['Score_Badge']}) ? {status}"
    msg["From"] = g_user
    msg["To"] = g_to
    msg.set_content(body)
    host = "smtp." + "gmail.com"
    with smtplib.SMTP_SSL(host, 465, timeout=20) as smtp:
        smtp.login(g_user, g_pass)
        smtp.send_message(msg)
    print(f"Discovery email sent cleanly to {g_to}!")

if __name__ == "__main__":
    run_daily_discovery()

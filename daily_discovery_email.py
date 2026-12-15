import os
import smtplib
from email.message import EmailMessage
from hidden_gem_engine import build_engine_room_table


def run_daily_discovery():
    df, status = build_engine_room_table(budget_ngn=15000.0, max_share_price=150.0, min_daily_val=2000000.0)
    if df.empty:
        print("NSENG feed unavailable; skipping email.")
        return

    u_counts = df["Dynamic_Universe"].value_counts()
    top_disc = df.head(10)
    emerging_picks = df[df["Dynamic_Universe"].isin(["2. Momentum Leaders", "3. Emerging Opportunities"]) & df["Signal"].str.startswith("1.")].head(6)

    lines = [
        "NGX WEALTH INTELLIGENCE ? INSTITUTIONAL MARKET DISCOVERY BRIEF",
        f"Feed Status: {status}",
        f"Total NGX Equities Analysed: {len(df)} (100% Dynamic 4-Universe Coverage)",
        f"  1. Institutional Core     : {int(u_counts.get('1. Institutional Core', 0))}",
        f"  2. Momentum Leaders       : {int(u_counts.get('2. Momentum Leaders', 0))}",
        f"  3. Emerging Opportunities : {int(u_counts.get('3. Emerging Opportunities', 0))}",
        f"  4. High Risk / Watchlist  : {int(u_counts.get('4. High Risk / Watchlist', 0))}",
        "-" * 78,
        "TOP 10 OVERALL DISCOVERY RANKINGS (7-PILLAR SCORE 0-100):",
    ]
    for _, r in top_disc.iterrows():
        lines.append(
            f"#{int(r['Discovery_Rank']):<3} {r['Ticker']:<10} | Score: {r['Discovery_Score']:>5.1f} (7D: {r['Score_Delta_7D']:+5.1f}) | "
            f"{r['Dynamic_Universe']:<25} | Close: NGN {r['Price_NGN']:>7.2f} | Upside: +{r['Net_Upside_Pct']:>5.2f}%"
        )

    lines += ["-" * 78, "EARLY MOMENTUM & EMERGING BUDGET-FIT BUY CANDIDATES:"]
    if emerging_picks.empty:
        lines.append("No emerging budget-fit candidates cleared net-fee upside hurdle today.")
    else:
        for _, r in emerging_picks.iterrows():
            lines.append(
                f"{r['Ticker']:<10} | Close: NGN {r['Price_NGN']:>6.2f} -> Limit: NGN {r['Limit_Buy_NGN']:>6.2f} | "
                f"Upside: +{r['Net_Upside_Pct']:.2f}% | RVOL: {r['RVOL']:.2f}x | Score: {r['Discovery_Score']:.1f}/100 | {r['Migration_Signal']}"
            )

    body = "\n".join(lines)
    print(body)

    g_user = os.getenv("GMAIL_USER", "").strip()
    g_pass = os.getenv("GMAIL_APP_PASSWORD", "").strip()
    g_to = (os.getenv("GMAIL_TO") or g_user).strip()
    if not g_user or not g_pass:
        print("GMAIL secrets not set in repo; snapshot updated without email.")
        return

    msg = EmailMessage()
    msg["Subject"] = f"NGX Institutional Discovery ({len(df)} Stocks Ranked | Top: {top_disc.iloc[0]['Ticker']} {top_disc.iloc[0]['Discovery_Score']:.1f}) ? {status}"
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

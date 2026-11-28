import os
import smtplib
from email.message import EmailMessage
from hidden_gem_engine import build_engine_room_table


def run_daily_discovery():
    df, status = build_engine_room_table(budget_ngn=15000.0, max_share_price=150.0, min_daily_val=2000000.0)
    if df.empty:
        print("NSENG feed unavailable; skipping email.")
        return

    picks = df[df["Signal"].str.startswith(("1.", "2."))].head(8)
    lines = [
        "NIGERIA WEALTH INTELLIGENCE — DAILY NGX DISCOVERY BRIEF",
        f"Feed Status: {status}",
        f"Total NSENG Equities Scanned: {len(df)} | Auto-Verified Sweet-Spot Picks: {len(picks)}",
        "-" * 72,
    ]
    if picks.empty:
        lines.append("No stocks met all 3 capital-preservation guards today (Hold Cash).")
    else:
        for _, r in picks.iterrows():
            lines.append(
                f"{r['Ticker']:<10} | Close: NGN {r['Price_NGN']:>6.2f} -> Limit: NGN {r['Limit_Buy_NGN']:>6.2f} | "
                f"Net Upside: +{r['Net_Upside_Pct']:.2f}% | RVOL: {r['RVOL']:.2f}x | RSI: {r['RSI14']:.1f} | "
                f"Cadbury Score: {r['Cadbury_Score']:.1f}/100 | {r['Signal']}"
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
    msg["Subject"] = f"NGX Discovery Engine ({len(picks)} Auto-Verified Picks) — {status}"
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

# NGX Wealth Intelligence ? Institutional Market Discovery & Research Validation System

**Architect:** Bamidele Adedeji | **Coverage:** 100% of Live NSENG Listed Equities (132 Stocks) | **Automation:** Daily 4:30 PM WAT GitHub Actions + Gmail Brief

An end-to-end quantitative decision-support platform for the Nigerian Exchange (NGX) that replaces static watchlists with cross-sectional percentile scoring, dynamic 5-universe market partitioning, regime-adaptive Naira capital allocation, and forward recommendation performance validation.

---

## Architecture Workflow

```text
Live NSENG Data (132 Stocks)
        ?
        ?
Market Health & Breadth Engine (A/D Ratio, A/D Volume, % > 20DMA / 50DMA, Regime)
        ?
        ?
7-Pillar Cross-Sectional Discovery Score (0?100 + AAA..Speculative + Conviction %)
        ?
        ?
Dynamic 5-Universe Partition + Opportunity Age + Lifecycle Status (NEW -> CONTINUING)
        ?
        ?
Explainable Rationale & "Why Not #1?" Comparative Pillar-Gap Diagnostics
        ?
        ?
Regime-Adaptive Capital Allocation (5%?60% Cash Buffer + Sector Exposure Summary)
        ?
        ?
Recommendation Performance Database (REC-YYYYMMDD-NNN | 5D / 20D / 60D vs. ASI)

Four Integrated Institutional Engines (Zero Hard-Coded Watchlists)


1. Market Discovery & Explainability Engine (hidden_gem_engine.py)

? 7-Pillar Auditable Discovery Score (0?100): Cross-sectionally ranks all 132 NGX equities every trading day across Liquidity (20%), Trend & RSI Momentum (20%), Audited Fundamentals (20%), Relative Strength vs. ASI (15%), ATR 2R Payoff Asymmetry (10%), Volume Expansion / RVOL (10%), and Balance-Sheet & FCF Risk (5%).
? Credit-Style Quality Ratings & Conviction Tiers: Pairs each score with an institutional rating band (95?100 AAA, 90?94.9 AA, 80?89.9 A, 70?79.9 BBB, 60?69.9 BB, <60 Speculative) and multi-pillar Conviction % (90?100% Consensus, 80?89% Strong Evidence, 70?79% Moderate, <70% Mixed Signals).
? Dynamic 5-Universe Partition (100% Market Coverage):
    1. 1. Institutional Core ? Top-decile liquidity, scale, and audited fundamental strength (Core Compounding: 6?24 Mos).
    2. 2. Momentum Leaders ? Active capital inflows, RVOL expansion, and price strength above moving averages (Swing Breakout: 5?20 Days).
    3. 3. Emerging Opportunities ? Quietly accumulating small/mid-caps and early turnarounds (Accumulation Swing: 15?45 Days).
    4. 4. Fallen Angels ? Fundamentally strong large/mid-caps experiencing temporary pullbacks below 50DMA (Value Recovery: 3?9 Mos).
    5. 5. High Risk / Watchlist ? Illiquid, overbought (RSI > 78), or distressed equities monitored daily for graduation.
? Transparent Decision Audits: Every stock includes an explicit entry rationale, expected holding horizon, net Reward-to-Risk ratio (flagging No Positive Edge when target <= entry), and a "Why Not #1?" pillar-gap comparison against the top-ranked equity.

### 2. Market Breadth & Regime Engine (`compute_ngx_market_health`)
* Tracks live **Advancers vs. Decliners (`A/D Ratio`)**, **Advance/Decline Naira Volume Ratio**, **% Above 20DMA & 50DMA**, **Stocks Near 52-Week Highs**, daily universe promotions/demotions, and sector rotation to classify the NGX environment into **Aggressive Bull**, **Bullish Accumulation**, **Selective Rotation**, **Capital Preservation (Defensive)**, or **Crisis Protection**.

### 3. Regime-Adaptive Capital Allocation & Risk Engine (`generate_budget_allocation_plan`)
* Dynamically scales the **Money Market Cash Reserve Buffer (`5%` Aggressive Bull -> `10%` Bull -> `20%` Neutral -> `30%` Defensive -> `60%` Crisis)** to match market breadth.
* Sizes whole-share Naira (`?`) limit orders (`+1.25%` execution buffer), `1.8x ATR` stop-losses, and `2R` profit targets net of `3.10%` NGX round-trip statutory fees, followed by a **Portfolio Sector & Cash Concentration Summary**.

### 4. Portfolio Intelligence & Recommendation Performance Database (`data/recommendation_ledger.json`)
* **Lifecycle Tracking (`Rec_Status`):** Assigns permanent IDs (`REC-YYYYMMDD-001`..`132`) and tracks daily lifecycle states (`NEW`, `STRENGTHENING`, `CONTINUING`, `WEAKENING`, `RETIRED`), **Opportunity Age (`Day N`)**, and cross-universe migration paths (`Watch -> Emerging -> Momentum -> Core`).
* **Empirical Validation Ledger:** Automatically records top daily picks alongside NGX market benchmark returns and evaluates realized `5D`, `20D`, and `60D` performance and hit rates by **Dynamic Universe** and **Discovery Score Band**.

---

## Repository Structure

* `hidden_gem_engine.py` ? Live NSENG scanner, 7-pillar scoring model, 5-universe classifier, breadth engine, regime-adaptive allocator, and performance ledger.
* `app.py` ? Interactive 5-module Streamlit Institutional Desk dashboard.
* `daily_discovery_email.py` ? Automated Monday?Friday `4:30 PM WAT` executive brief dispatcher.
* `data/` ? Daily NSENG snapshots (`latest_nseng_snapshot.csv`), universe migration history (`discovery_history.json`), and forward performance attribution ledger (`recommendation_ledger.json`).
* `.github/workflows/` ? Scheduled CI/CD automation for daily market scans, ledger updates, and Gmail alerts.

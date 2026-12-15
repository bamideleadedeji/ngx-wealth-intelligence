# NGX Wealth Intelligence ? Institutional Market Discovery & Portfolio Engine

**Architect:** Bamidele Adedeji | **Coverage:** 100% of Live NSENG Listed Equities (132 Stocks) | **Automation:** Daily 4:30 PM WAT GitHub Actions + Gmail Brief

## Institutional Architecture (Zero Hard-Coded Watchlists)
1. **7-Pillar Cross-Sectional Discovery Score (`0?100`):** Ranks every NGX stock daily across **Liquidity (`20%`)**, **Momentum (`20%`)**, **Fundamentals (`20%`)**, **Relative Strength vs. ASI (`15%`)**, **Payoff & Volatility (`10%`)**, **Volume Expansion (`10%`)**, and **Balance-Sheet Risk (`5%`)**.
2. **Dynamic 4-Universe Partition:** Automatically classifies all 132 equities every day into **`1. Institutional Core`**, **`2. Momentum Leaders`**, **`3. Emerging Opportunities`**, and **`4. High Risk / Watchlist`**, plus quartile ratings (`Top 25% Elite` to `Bottom 25% Avoid`).
3. **Opportunity Migration Matrix & 7-Day Score Improvers:** Tracks cross-universe migrations (`Watch -> Emerging`, `Emerging -> Momentum`, `Momentum -> Core`) and 7-day discovery score velocity (`Score_Delta_7D`) to surface hidden small/mid-cap breakouts before they top the exchange gainers list.
4. **4-Question Executive Dashboard (`app.py`):** Answers *What is the entire NGX doing today?*, *What should I buy next?*, *Which overlooked stocks are quietly becoming tomorrow's leaders?*, and *What do I own?*.

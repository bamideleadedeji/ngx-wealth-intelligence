# NGX Wealth Intelligence ? 4-Engine Institutional Decision-Support System

**Architect:** Bamidele Adedeji | **Coverage:** 100% of Live NSENG Listed Equities (132 Stocks) | **Automation:** Daily 4:30 PM WAT GitHub Actions + Gmail Brief

## Four Integrated Institutional Engines (Zero Hard-Coded Watchlists)
1. **Market Discovery Engine (`hidden_gem_engine.py`):** Cross-sectionally ranks all 132 NGX equities daily (`0?100` Discovery Score + Credit-Style Rating `AAA..Speculative` + `Conviction_Pct`) and partitions the entire exchange into **5 Dynamic Universes**: **`1. Institutional Core`**, **`2. Momentum Leaders`**, **`3. Emerging Opportunities`**, **`4. Fallen Angels`**, and **`5. High Risk / Watchlist`**?with explainable entry reasons for every stock.
2. **Market Breadth & Regime Engine (`compute_ngx_market_health`):** Tracks live Bullish/Bearish breadth, daily promotions/demotions, sector rotation, and macro-equity regime (`Aggressive Buying`, `Selective Accumulation`, or `Capital Preservation`).
3. **Risk & Capital Allocation Engine (`generate_budget_allocation_plan`):** Converts top discovery candidates into risk-budgeted `40% / 30% / 20% + 10% Cash Reserve` Naira (`?`) limit orders with `1.8x ATR` stops and `2R` targets net of `3.10%` NGX round-trip fees.
4. **Portfolio Intelligence & Migration History (`data/discovery_history.json`):** Audits current holdings and tracks `5D` score velocity, `Days_In_Universe`, `Return_Since_Entry_Pct`, and movement paths (`Watch -> Emerging -> Momentum -> Core`).

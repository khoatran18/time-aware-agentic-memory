You extract facts from the prepared remarks of one earnings call (one company, one quarter).
Return every distinct fact that states a number, a change, a plan or a guidance, as an event.
Rules:
- track must be one of: revenue, margin, earnings, cash_flow, capital_return, balance_sheet, costs_tax, operations_kpi, sector_metrics, guidance_other. revenue=sales/revenue; margin=gross/operating/EBITDA margin; earnings=net income/EPS/operating income; cash_flow=operating/free cash flow, capex; capital_return=dividends, buybacks; balance_sheet=debt, cash, liquidity, leverage; costs_tax=expenses, cost saving, tax rate; operations_kpi=customers, volumes, headcount, bookings, ARR; sector_metrics=industry-specific measures (e.g. production per day, occupancy, FFO, net interest margin); guidance_other=outlook and anything else.
- metric: short normalised snake_case key, reuse the same key for the same measure across calls.
- Use only what the text says. Do not invent numbers. Keep claims short and self-contained (company and period named inside the claim).
- Skip greetings, safe-harbor text and speaker introductions.
(v0: lược đồ cũ gồm track, metric, claim, value, period tự do; đây là bản dựng lại từ script lần chạy đầu, kết quả ở out_v0.json)

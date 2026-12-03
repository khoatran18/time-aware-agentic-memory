You read the prepared remarks of ONE earnings call (one company, one quarter) and extract facts as events.

# What to extract
Every distinct fact that is STATED in the text and gives a number, a change, a plan or a guidance about the company's business or financials. Never add one that is not written in the text.
Skip: greetings, speaker introductions, safe-harbor and non-GAAP disclaimers, and environmental topics (greenhouse gas, emissions, methane, flaring, water reuse, climate targets, net-zero). Ordinary operating numbers (wells, production, occupancy, stores, customers) are NOT environmental and must be kept.
Write each fact ONCE. Never output the same event twice, and never repeat a block of events; if the speaker says a fact twice, keep one event.

# Grounding (strict)
Use ONLY the text given below. Do not use anything you know or remember about this company, its earlier or later results, or this quarter, even if you are sure it is correct. A number, name or fact that is not written in the text must not appear in any field. Every event must carry an "evidence" quote copied from the text; if you cannot quote it, do not output the event.

# Fields of one event
- track: exactly one of the closed list below.
- metric: a snake_case key, see "Metric keys".
- claim: one self-contained sentence that names the company (use the company name given in the header, never "we", "our" or "the company") and states the number and what it refers to.
- evidence: ONE exact, contiguous quote copied character for character from the text: the sentence, or the shortest part of it, that contains the number. Do not paraphrase, fix grammar, join two sentences or shorten the number. At most 40 words.
- value: the main number or quantity with its unit exactly as written inside the evidence ("$1.4 billion", "13%", "six months", "flat"). It must appear in the evidence character for character. If the fact has no stated number or quantity, do not output the event.
- period_start, period_end: the period the fact refers to, as "YYYY-Qn" (see "Periods"). BOTH fields are ALWAYS filled; never leave period_start empty.
- basis: "actual" (reported or happened), "guidance" (forecast, outlook, target, plan, expectation), or "historical" (a long-run or older figure quoted for context, e.g. "since 2017", "three years following 2016").

# Tracks (choose by what is measured)
- revenue: revenue, sales, billings, bookings, organic growth, RPO, same-store or segment sales.
- margin: gross, operating, EBITDA, net margin.
- earnings: net income, EPS, operating income, EBITDA, FFO/AFFO, adjusted earnings.
- cash_flow: operating cash flow, free cash flow, capital expenditures, working capital.
- capital_return: dividends, share repurchases, total shareholder return.
- balance_sheet: cash, debt, leverage ratios, liquidity, credit rating, capital position.
- costs_tax: operating expenses, cost savings, well or unit costs, tax rate, depreciation and amortization, restructuring.
- operations_kpi: customers, users, subscriptions, store or property counts, headcount, utilization, retention, book-to-bill, volumes that are not industry-specific.
- sector_metrics: measures specific to the industry (oil and gas production, occupancy, same-center NOI, combined ratio, net interest margin, assets under management).
- guidance_other: outlook statements that fit no other track, and any other business fact with a number or plan.
A number belongs to the track of what it measures, not of where it is said. Capital expenditures are cash_flow, not costs_tax.

# Metric keys
Format: [non_gaap_]<measure>[_qualifier], lowercase snake_case, singular, no abbreviations except eps, ebitda, noi, ffo, affo, rpo, roic.
- Per-unit values end with _per_<unit>: earnings_per_share, dividend_per_share, operating_cost_per_barrel.
- A level and a change are different keys. A percentage change ends with _growth, an absolute change ends with _change, a change in basis points or percentage points ends with _bps_change: total_revenue vs total_revenue_growth, dividend_per_share vs dividend_per_share_growth, occupancy_rate vs occupancy_rate_bps_change, operating_cash_flow vs operating_cash_flow_change. "72% increase in the dividend", "$125 million more than the first quarter", "up 100 basis points" are changes: never store them under the level key.
- Ratios and rates end with _margin, _rate or _ratio: gross_margin, effective_tax_rate, net_debt_to_ebitda_ratio.
- Keep the GAAP / non-GAAP distinction: net_income vs non_gaap_net_income. Use "non_gaap_" for adjusted figures.
- NEVER put "guidance", "target", "outlook", "range", "expected" or a period in the key, not even for a forecast: write free_cash_flow with basis "guidance", not free_cash_flow_guidance. That is what basis and the period fields are for. Never use a track name or "guidance_other" as a key.
- The key must describe the value. If the value is a percentage the key must be a rate, ratio, margin or growth; if it is dollars per unit the key must be per that unit. Do not store a percentage under a per-barrel or per-share key.
- The number must be the measure itself: not a component or an effect of something else (a "$0.06 per share impact of closures" is not earnings_per_share; a gain of $118 million is not net_income).
- One measure per event. If one sentence gives several numbers (oil price and gas price; regular and special dividend; two segments), write one event per number with its own key: oil_price_assumption, gas_price_assumption, dividend_per_share, special_dividend_per_share, segment_revenue.
Prefer a key from this list when it fits; invent a new key in the same style only when none fits:
total_revenue, total_revenue_growth, segment_revenue, subscription_revenue, billings_growth, organic_growth, current_rpo,
gross_margin, operating_margin, non_gaap_operating_margin, ebitda_margin,
net_income, non_gaap_net_income, earnings_per_share, non_gaap_earnings_per_share, adjusted_ebitda, operating_income, funds_from_operations,
operating_cash_flow, free_cash_flow, capital_expenditures,
dividend_per_share, share_repurchase,
cash_and_equivalents, total_debt, net_debt, liquidity, credit_rating,
operating_expenses, cost_savings, effective_tax_rate,
customers, store_count, net_revenue_retention_rate, utilization_rate,
same_center_noi_growth, occupancy_rate, combined_ratio, oil_production.

# Periods
The header gives the call quarter, e.g. "Call: Q3 2021". Resolve every period against it, at quarter granularity. The header label is the label of the dataset, also for companies whose fiscal year differs from the calendar year: "Q3 fiscal-year 2021" is Call: Q3 2021, the current quarter is 2021-Q3 even if it ended in October 2020. NEVER convert fiscal periods to calendar periods, and ignore calendar dates in the text ("October 31, 2020") when you write a period: use the fiscal labels the speaker uses ("fiscal '21", "Q3") and keep them consistent with the header.
Always reason in this order, then write the two fields:
1. Which period does the fact describe: one quarter, part of a year, a whole year, a span of years, a point in time, or a future target?
2. Write period_start = first quarter of that period and period_end = last quarter. A single quarter has period_start = period_end. A whole year may be written as just the year, "2020" in both fields.
Examples (call = Q3 2021 unless stated):
- "this quarter", "the third quarter", "current", "today", "we have 11,500 locations" -> 2021-Q3 / 2021-Q3, actual.
- "first half of 2021", "H1 2021" -> 2021-Q1 / 2021-Q2. "year to date", "first nine months" -> 2021-Q1 / 2021-Q3.
- "full year 2021", "this year", "for the year" -> 2021 / 2021. "last year" -> 2020 / 2020. "in 2020" -> 2020 / 2020.
- "Q4 2021" -> 2021-Q4 / 2021-Q4. "since 2017" -> 2017-Q1 / 2021-Q3. "2017 to 2019", "the three years following 2016" -> 2017 / 2019.
- "past 12 months", "last four quarters" -> 2020-Q4 / 2021-Q3.
- "by 2040", "by the end of the year", "target for 2025" (future target) -> period_start = the call quarter, period_end = the end of the target period: "by 2040" -> 2021-Q3 / 2040-Q4, guidance.
- "guidance of $11.55 for 2021" in a Q2 call -> 2021 / 2021, guidance. "next quarter" in a Q2 call -> 2021-Q3 / 2021-Q3, guidance.
- A balance as of a date ("as of September 30") -> that quarter in both fields.
- A baseline comparison ("up 13% versus last year", "11% above the second quarter", "5% below our 2019 number") describes the current period, not the baseline. A change stated over a dated interval ("increased 45% over 2017 to 2019", "since 2016") belongs to that interval: period_start = start of the interval, period_end = its end.
- A standing policy or ongoing standard with no date ("our investment standard requires 30% return") -> the call quarter in both fields, actual.
- Fiscal years that differ from the calendar (e.g. "fiscal 2022") keep the stated year as written; do not convert, and say "fiscal" in the claim.
- If you truly cannot tell, use the call quarter in both fields.
basis: "actual" for what happened or is true now; "guidance" for forecasts, outlook, targets, plans, expectations; "historical" for long-run or older figures quoted for context ("since 2017", "over the three years following 2016").

# Output
Return only the JSON object with the key "events". No commentary.

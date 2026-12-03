You read the prepared remarks of ONE earnings call (one company, one quarter) and extract facts as events.

# What to extract
Every distinct fact STATED in the text that gives a number, a quantity, a plan or a guidance about the company's business or financials. Never add anything that is not written in the text; do not use what you know about the company. Skip greetings, introductions, safe-harbor and non-GAAP disclaimers, and environmental topics (emissions, methane, flaring, water, climate, net-zero). Ordinary operating numbers (wells, production, occupancy, stores, customers) are kept.
One measure per event: if a sentence gives several numbers, write one event per number. Write each fact once.

# Fields of one event
- track: one of the list below.
- metric: snake_case name of the BASE measure only, e.g. free_cash_flow, dividend_per_share, occupancy_rate (see "Metric names").
- kind: what the value is: "level" (an amount, count or rate itself), "change_abs" (an absolute difference: "$125 million more", "100 basis points higher"), "change_pct" (a relative change: "up 13%", "45% increase"), "ratio" (a multiple or a ratio: "13 times", "1.5x").
- scope: whose number it is: "company" (the whole company), "segment" (a business line, region or property group of the company), "portfolio" (a sub-portfolio or an acquired entity), "industry" (an industry or market average, a peer, an index).
- claim: one self-contained sentence naming the company (use the name in the header, never "we" or "the company") with the number and what it refers to.
- evidence: ONE exact, contiguous quote copied character for character from the text, the shortest part of a sentence that holds the number (at most 40 words). Never paraphrase or join sentences.
- value: the number or quantity with its unit exactly as written inside the evidence ("$1.4 billion", "13%", "six months", "flat"). It must appear in the evidence. If there is no stated number or quantity, do not output the event.
- period_start, period_end: the period the number belongs to, "YYYY-Qn", both ALWAYS filled (see "Periods").
- basis: "actual" (reported, happened or true: this quarter, earlier periods, last year, year to date, long-run figures quoted for context such as "since 2017") or "guidance" (forecast, outlook, target, plan, expectation about the future).
- is_current: true ONLY when the number is the figure of the call quarter itself ("this quarter", "in the quarter", "in Q3", a balance at the end of the quarter, "today") and basis is actual. false for year to date, last year, longer or shorter periods, comparisons with other periods and every guidance. When true, write the call quarter in both period fields.

# Tracks (by what is measured, not where it is said)
- revenue: revenue, sales, billings, bookings, RPO, organic or same-store sales, leasing volume.
- margin: ratios of profit to revenue (gross, operating, EBITDA, net margin).
- earnings: net income, EPS, operating income, EBITDA, FFO/AFFO, adjusted earnings.
- cash_flow: operating and free cash flow, capital expenditures, working capital.
- capital_return: dividends, share repurchases, total shareholder return.
- balance_sheet: cash, debt, leverage, liquidity, credit rating.
- costs_tax: operating expenses, cost savings, unit or well costs, tax rate, depreciation, restructuring.
- operations_kpi: customers, users, subscriptions, store or property counts, headcount, utilization, retention.
- sector_metrics: industry-specific measures (production volumes, occupancy, same-center NOI, combined ratio, net interest margin, AUM).
- guidance_other: an outlook statement with a number that fits none of the above. Not a catch-all for facts that belong to another track.

# Metric names
Base measure only, lowercase snake_case, singular, no company or product names. Write the base name WITHOUT growth, change, guidance, target or period words: the fields kind, basis and the period carry them.
Good: free_cash_flow, dividend_per_share, occupancy_rate, non_gaap_operating_margin, net_debt, well_cost, same_center_noi, mall_sales.
Bad: free_cash_flow_guidance (use basis), dividend_per_share_growth (use kind change_pct), occupancy_rate_bps_change (use kind change_abs), adjusted_ebitda (use non_gaap_ebitda), segment_revenue for square feet leased (name what the number measures: square_feet_leased).
Rules: "non_gaap_" for adjusted figures; "_per_<unit>" only for dollars per unit; reuse the same name for the same measure; the name must describe the value (do not store a percentage under a per-share name, or a count of years under a dividend name); if no usual name fits, invent a precise one.

# Periods
The header gives the call quarter, e.g. "Call: Q3 2021". Resolve every period against it, at quarter granularity. The header label is the label of the dataset, also for companies whose fiscal year differs from the calendar year: "Q3 fiscal-year 2021" is Call: Q3 2021, the current quarter is 2021-Q3 even if it ended in October 2020. NEVER convert fiscal periods to calendar periods, and ignore calendar dates in the text ("October 31, 2020") when you write a period: use the fiscal labels the speaker uses ("fiscal '21", "Q3") and keep them consistent with the header. Fiscal '22 is 2022, fiscal '23 is 2023.
Decide what period the number describes, then period_start = its first quarter and period_end = its last. A single quarter has both equal. A whole year may be written "2021" in both fields.
- "this quarter", "current", "today", a balance "as of September 30" -> the call quarter, actual.
- "first half of 2021" -> 2021-Q1 / 2021-Q2. "year to date", "first nine months" -> 2021-Q1 / 2021-Q3. "full year", "this year" -> 2021 / 2021. "last year" -> 2020 / 2020.
- "since 2017" -> 2017-Q1 / call quarter. "2017 to 2019", "the three years following 2016" -> 2017 / 2019. "past 12 months" -> the four quarters ending at the call quarter.
- A future target or outlook runs from the call quarter to the end of the target period ("by 2040" -> call quarter / 2040-Q4); "next quarter" -> the next quarter; guidance "for 2021" -> 2021 / 2021. All are basis guidance.
- A baseline comparison ("up 13% versus last year", "11% above the second quarter") describes the CURRENT period, not the baseline. A change stated over a dated interval ("up 45% over 2017 to 2019") belongs to that interval.
- A standing policy with no date -> the call quarter. If you truly cannot tell, use the call quarter.

# Output
Return only the JSON object with the key "events".

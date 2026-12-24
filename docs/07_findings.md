# 07 · Findings

All figures come from `outputs/tables/` and are re-derived independently by `tests/test_pipeline.py`, by the
Excel verifier (69 checks) and by the Power BI reconciliation (30 checks). Historical results only; the causes
offered below are hypotheses the data is consistent with, flagged as such.

## 1. Operating spending ran over the adopted budget in 7 of 8 years
| FY | Budget | Actual | Variance |
|---|---|---|---|
| 2019 | $3,764.9M | $3,851.6M | +2.3% |
| 2020 | $4,036.2M | $4,195.1M | +3.9% |
| 2021 | $4,073.0M | $4,148.9M | +1.9% |
| 2022 | $4,284.8M | $4,412.7M | +3.0% |
| 2023 | $4,747.4M | $4,727.4M | −0.4% |
| 2024 | $4,831.1M | $4,865.1M | +0.7% |
| 2025 | $5,029.7M | $5,139.9M | +2.2% |
| 2026 | $5,265.8M | $5,344.5M | +1.5% |

The cumulative 8-year overrun is **$652.2M**. Because the budget here is the *original* adopted budget, part of
each overrun was probably funded by mid-year supplemental appropriations, which these datasets don't show.

## 2. Overtime ran over budget every year, and permanent salaries ran under every year
Overtime actual vs budget: +16.8% (FY2019), +23.9%, +67.3%, **+166.2% (FY2022)**, +86.3%, +74.2%, +70.8%,
+27.2% (FY2026: $217.4M vs $170.9M). Over 8 years overtime exceeded budget by **$501.7M**; permanent salaries
came in **$844.1M** under budget, under in every year (−$30.6M to −$191.5M).

**Police ($225.6M, 45.0%), Sheriff ($121.7M, 24.3%) and Fire ($99.6M, 19.9%)** account for about 89% of the
overtime overrun. The pattern is consistent with the vacancy hypothesis: unfilled positions save salary and the
shifts are covered with overtime. The data shows the two move together; it doesn't prove one causes the other.

## 3. A few departments overspend persistently
Departments with ≥ 6 budgeted years and an average budget above $10M (a07):
- **Over in all 8 years:** Fire (+$149.1M cumulative), Superior Court (+$131.3M, averaging +49.9% of its budget),
  City Attorney (+$47.3M).
- **Over in 6–7 of 8 years:** Public Health (+$339.6M, the largest), Human Services (+$135.5M), Police (+$107.3M),
  Public Works (+$66.1M).
- **Under in all 8 years:** Mayor (−$23.6M, −16.4% average), Juvenile Probation (−$29.1M), Treasurer-Tax Collector,
  Human Resources, Health Service System. City Planning was under in 7 of 8.

## 4. FY2026: five departments over, four under
Using the >5% and >$1M rule, 5 departments were over budget, 4 under and 33 within tolerance. The net $78.6M
overspend is mostly **Public Health (+$64.1M)**, offset by **Human Services (−$34.0M)**; Superior Court
(+$16.8M), Police (+$16.0M) and Fire (+$10.8M) follow. By spending category, **Non-Personnel Services ran
$141.3M (19.1%) over** its $739.8M budget, while salaries were within 0.6%.

## 5. Revenue forecasts are conservative, especially property tax
- Revenue beat budget in 5 of 8 years; FY2026 by **$863.3M (+13.2%)**.
- **Property tax** (37% of FY2026 revenue budget) was above budget in **all 8 years**, by +0.6% to +30.0%
  (mean +8.9%, cumulative **+$1.40B**). MAPE equals bias, so the error is systematic.
- State intergovernmental revenue: also above budget every year (mean +8.7%, +$584.2M cumulative).
- Federal intergovernmental is the least predictable large source (MAPE 47.2%): +117.8% in FY2021 (pandemic aid),
  −46.4% in FY2023.
- Interest income has a +64.6% mean bias, though on a small base ($151.9M budget in FY2026).

## 6. Cost structure
Personnel (salaries + fringe) is 56–58% of operating spending every year. Fringe benefits fell from 0.45× salaries
(FY2021) to 0.37× (FY2026). Salaries grew 5.2% a year from FY2019 to FY2026; aid payments 7.3% a year.

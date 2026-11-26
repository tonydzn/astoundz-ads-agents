# Advanced measurement

Owner: A16 `experiments-learnings`. Models inform decisions; humans approve. **When an MMM and a lift test disagree, the test wins.**

| Tool | Question it answers | Data needed | Use for |
|---|---|---|---|
| [CausalImpact](https://github.com/google/CausalImpact) (R; Python ports exist) | Did this change or campaign really increase results? | Daily series with several months before the change, plus control series (e.g. untreated geos) | All clients; geo holdout tests (M3) |
| [Google Meridian](https://github.com/google/meridian) | How should the budget split across Google, Meta and TikTok? (MMM) | 1–2 years of weekly spend and outcomes per channel | Larger, multi-channel clients, quarterly |
| [PyMC-Marketing](https://github.com/pymc-labs/pymc-marketing) | What is each customer worth over time (CLV)? Alternative MMM | Customer-level purchase history | E-commerce and repeat-purchase businesses |

> Note: Google's LightweightMMM is archived. Use Meridian instead.

## Setup (separate environment; heavy dependencies)
```bash
python3 -m venv .venv-measurement && source .venv-measurement/bin/activate
pip install -r measurement/requirements.txt
```

## Geo holdout with CausalImpact (M3)
1. Pick test and control geos with similar history (DMAs or states). Check the pre-period correlation.
2. Pause (or add) the channel only in the test geos for 2–6 weeks. **This needs approval.**
3. Feed daily conversions: test geo = response, control geos = covariates. Pre-period = the 8+ weeks before.
4. Report the absolute and relative effect with the 95% interval, and the incremental CPA = spend / incremental conversions.

## MMM with Meridian (quarterly)
1. Weekly table: date, spend per channel, impressions per channel, conversions/revenue, controls (seasonality, promos, price).
2. Use lift test results as priors/calibration where available.
3. Output: channel contribution, ROI curves, recommended split → A2 → manager and client approval.

## CLV with PyMC-Marketing
1. Transactions: customer_id, date, value.
2. Fit BG/NBD + Gamma-Gamma → predicted 12-month value per customer.
3. Send the predicted value as the conversion value (offline conversions) so platforms bid for valuable customers.

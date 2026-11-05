# Returns Leakage and Policy Simulator

An end-to-end returns analytics project on about 1 million real e-commerce transactions. It answers three questions a returns team cares about:

1. **Where is returned value coming from?** Trends, products, and countries.
2. **Is it concentrated?** What share of customers drives most of the returned value, and which customers show unusual return behavior?
3. **What would a policy change do?** If we charged a restocking fee to high-return customers, how much would we recover, and how many customers and how much revenue would it touch?

The project is structured with **DMAIC** (Define, Measure, Analyze, Improve, Control), the Lean Six Sigma method.

**Tools:** SQL (SQLite), Python (pandas, scikit-learn, matplotlib), Excel, Tableau Public.

---

## Dataset

[Online Retail II, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii): real transactions from a UK online retailer, December 2009 to December 2011. Invoices starting with `C` are cancellations/returns.

Download `online_retail_II.xlsx` and put it in a `data/` folder. The data also appears on Kaggle as a CSV; either format works.

> **Honest caveat to state in your README and interviews:** in this dataset a "C" invoice is a cancellation or return; the data doesn't separate the two. Value-based return rates are therefore an upper bound on true product returns.

---

## How to run

```bash
pip install -r requirements.txt
python load_data.py data/online_retail_II.xlsx   # Measure: clean + load into SQLite
python analyze.py                                # Analyze + Improve: everything in output/
```

To test the code before downloading the real data, run `python make_sample_data.py`, then `python load_data.py data/sample_online_retail.csv`. **That data is fake; never report its numbers.**

### What you get in `output/`

| File | What it is |
| --- | --- |
| `findings.md` | Every KPI and the policy table, computed from the data. Your resume numbers come from here. |
| `returns_kpis.xlsx` | Stakeholder workbook: KPI summary, monthly trend, top products, countries, flagged customers, policy simulation |
| `charts/*.png` | Monthly return rate, top returned products, Pareto curve, policy trade-off |
| `*.csv` | Raw query results; load these into Tableau |

---

## DMAIC structure (use these headings in your GitHub README)

- **Define:** Returns cost money and some of it is avoidable. Goal: find the biggest drivers and test a policy lever.
- **Measure:** `load_data.py` cleans the data (removes duplicates, fees/postage codes, zero prices) and `sql/01` to `sql/04` compute the baseline: monthly return rate, product and country rates, per-customer behavior.
- **Analyze:** Pareto analysis of returned value by customer; IsolationForest anomaly detection on return rate, returns per order, average return value, and breadth of products returned.
- **Improve:** Policy simulation across return-rate thresholds (20 to 50%) and fee levels (5 to 15%), weighing fee recovered against customers affected and sales at risk.
- **Control:** A Tableau Public dashboard that tracks return rate and flagged-customer share monthly, so a policy's effect can be monitored after launch.

---

## Build the dashboard (Tableau Public, free)

1. Create a free account at public.tableau.com and install Tableau Public Desktop.
2. Connect to `output/01_monthly_return_rate.csv`, `02_top_returned_products.csv`, `04_country_returns.csv`, and `policy_simulation.csv`.
3. Build four views: monthly return-rate line, top-10 products bar, country map or bar, and a policy trade-off chart (customers affected vs fee recovered).
4. Combine them into one dashboard titled "Returns Leakage and Policy Simulator" and publish it. Put the public link in this README and on your resume.

---

## Write your resume bullets (after running on the REAL data)

Fill the brackets with numbers from `output/findings.md`. Only use numbers you produced.

- Analyzed [~1M] e-commerce transactions with SQL and Python to identify return drivers, finding that [X]% of customers accounted for 80% of returned value.
- Built an IsolationForest model flagging [N] customers with anomalous return behavior who drove [Y]% of returned value.
- Simulated restocking-fee policies across thresholds and fee levels, estimating [GBP Z] in recovery while affecting [W]% of customers.
- Published a Tableau Public dashboard and Excel KPI workbook tracking monthly return rate, top returned products, and policy trade-offs.

## Be ready to explain in interviews

- Why value-based return rate rather than unit-based, and the cancellation-vs-return caveat.
- Why IsolationForest (no labels for "abuse") and why you exclude customers with fewer than 3 orders.
- The policy trade-off: a stricter threshold affects fewer good customers but recovers less. Which option you'd recommend and why.
- What you'd measure after launch (Control): return rate, flagged-customer share, and repeat-purchase rate of affected customers.

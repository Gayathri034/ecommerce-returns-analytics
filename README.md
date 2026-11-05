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
## Key findings
- Analyzed 1M+ transactions (£19.6M in sales) from a UK online retailer, 2009–2011; overall return rate was 3.65% (£716K returned)
- Returns are highly concentrated: 3.2% of customers drive 80% of returned value
- An IsolationForest model flagged 66 customers with anomalous return behavior; they account for 34.7% of returned value
- A 10% restocking fee for customers with a return rate of 20% or more would recover an estimated £19.2K while affecting only 1.1% of customers
- Caveat: a few very large single cancellations, likely order-entry errors, inflate concentration figures; separating these from true customer returns is a planned next step

## Charts
![Returned value concentration](output/charts/pareto_returners.png)
![Policy trade-off](output/charts/policy_tradeoff.png)
![Top returned products](output/charts/top_returned_products.png)
![Monthly return rate](output/charts/monthly_return_rate.png)

"""
Steps 2-4 (Measure, Analyze, Improve): run the SQL, find who and what drives
returns, flag unusual return behavior, and simulate a policy change.

Usage:
    python analyze.py

Reads returns.db (built by load_data.py) and writes everything to output/:
    *.csv               query results
    charts/*.png        figures for the README / dashboard
    returns_kpis.xlsx   Excel workbook for stakeholders
    findings.md         every number you can quote, generated from the data
"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).parent
DB = ROOT / "returns.db"
OUT = ROOT / "output"
CHARTS = OUT / "charts"

# Policy levers to test: flag customers whose return rate is at or above the
# threshold, then charge a restocking fee on their returns.
RATE_THRESHOLDS = [0.20, 0.30, 0.40, 0.50]
FEE_RATES = [0.05, 0.10, 0.15]
MIN_PURCHASE_INVOICES = 3  # don't judge customers with too little history


def run_sql(con: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    results = {}
    for f in sorted((ROOT / "sql").glob("*.sql")):
        df = pd.read_sql_query(f.read_text(), con)
        df.to_csv(OUT / f"{f.stem}.csv", index=False)
        results[f.stem] = df
    return results


def pareto(customers: pd.DataFrame) -> dict:
    """What share of customers accounts for 50% / 80% of returned value?"""
    r = customers[customers["returned_value"] > 0].sort_values("returned_value", ascending=False)
    cum = r["returned_value"].cumsum() / r["returned_value"].sum()
    n_all = len(customers)
    return {
        "customers": n_all,
        "customers_with_returns": len(r),
        "pct_customers_for_50pct": 100 * ((cum < 0.5).sum() + 1) / n_all,
        "pct_customers_for_80pct": 100 * ((cum < 0.8).sum() + 1) / n_all,
        "curve": cum.reset_index(drop=True),
    }


def flag_anomalies(customers: pd.DataFrame) -> pd.DataFrame:
    """Unsupervised flag for unusual return behavior (IsolationForest)."""
    c = customers.copy()
    c["return_rate"] = c["returned_value"] / c["gross_sales"]
    c["returns_per_order"] = c["return_invoices"] / c["purchase_invoices"].clip(lower=1)
    c["avg_return_value"] = c["returned_value"] / c["return_invoices"].clip(lower=1)
    features = ["return_rate", "returns_per_order", "avg_return_value", "distinct_products_returned"]

    eligible = c["purchase_invoices"] >= MIN_PURCHASE_INVOICES
    X = StandardScaler().fit_transform(np.log1p(c.loc[eligible, features].clip(lower=0)))
    model = IsolationForest(contamination=0.02, random_state=42).fit(X)
    c["anomaly_flag"] = 0
    c.loc[eligible, "anomaly_flag"] = (model.predict(X) == -1).astype(int)
    c["anomaly_score"] = np.nan
    c.loc[eligible, "anomaly_score"] = -model.score_samples(X)
    return c


def simulate_policy(c: pd.DataFrame) -> pd.DataFrame:
    """Trade-off of a restocking-fee policy: money recovered vs customers affected."""
    eligible = c[c["purchase_invoices"] >= MIN_PURCHASE_INVOICES]
    total_returns = c["returned_value"].sum()
    total_sales = c["gross_sales"].sum()
    rows = []
    for t in RATE_THRESHOLDS:
        hit = eligible[eligible["return_rate"] >= t]
        for fee in FEE_RATES:
            rows.append({
                "return_rate_threshold_pct": int(t * 100),
                "fee_pct": int(fee * 100),
                "customers_affected": len(hit),
                "pct_of_customers": round(100 * len(hit) / len(c), 2),
                "their_returned_value": round(hit["returned_value"].sum(), 2),
                "pct_of_all_returned_value": round(100 * hit["returned_value"].sum() / total_returns, 2),
                "est_fee_recovered": round(fee * hit["returned_value"].sum(), 2),
                "their_sales_at_risk": round(hit["gross_sales"].sum(), 2),
                "pct_of_sales_at_risk": round(100 * hit["gross_sales"].sum() / total_sales, 2),
            })
    return pd.DataFrame(rows)


def charts(res: dict, par: dict, policy: pd.DataFrame) -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})

    m = res["01_monthly_return_rate"]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(m["month"], m["return_rate_pct"], marker="o")
    ax.set_title("Monthly return rate (% of gross sales value)")
    ax.set_ylabel("Return rate (%)")
    ax.tick_params(axis="x", rotation=60, labelsize=7)
    fig.tight_layout(); fig.savefig(CHARTS / "monthly_return_rate.png"); plt.close(fig)

    p = res["02_top_returned_products"].head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.barh(p["description"].str[:35], p["returned_value"])
    ax.set_title("Top 10 products by returned value")
    ax.set_xlabel("Returned value (GBP)")
    fig.tight_layout(); fig.savefig(CHARTS / "top_returned_products.png"); plt.close(fig)

    curve = par["curve"]
    x = 100 * (np.arange(1, len(curve) + 1)) / par["customers"]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(x, 100 * curve)
    ax.axhline(80, ls="--", lw=1, color="grey")
    ax.set_title("Returned value concentration (Pareto)")
    ax.set_xlabel("% of customers (highest returners first)")
    ax.set_ylabel("Cumulative % of returned value")
    fig.tight_layout(); fig.savefig(CHARTS / "pareto_returners.png"); plt.close(fig)

    fee10 = policy[policy["fee_pct"] == 10]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(fee10["pct_of_customers"], fee10["est_fee_recovered"], marker="o")
    for _, r in fee10.iterrows():
        ax.annotate(f"≥{r['return_rate_threshold_pct']}%", (r["pct_of_customers"], r["est_fee_recovered"]),
                    textcoords="offset points", xytext=(5, 5), fontsize=8)
    ax.set_title("10% restocking fee: recovery vs customers affected")
    ax.set_xlabel("% of customers affected")
    ax.set_ylabel("Estimated fee recovered (GBP)")
    fig.tight_layout(); fig.savefig(CHARTS / "policy_tradeoff.png"); plt.close(fig)


def excel(res: dict, flagged: pd.DataFrame, policy: pd.DataFrame, kpis: pd.DataFrame) -> None:
    path = OUT / "returns_kpis.xlsx"
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        kpis.to_excel(xw, sheet_name="KPI Summary", index=False)
        res["01_monthly_return_rate"].to_excel(xw, sheet_name="Monthly Trend", index=False)
        res["02_top_returned_products"].to_excel(xw, sheet_name="Top Products", index=False)
        res["04_country_returns"].to_excel(xw, sheet_name="Countries", index=False)
        flagged.to_excel(xw, sheet_name="Flagged Customers", index=False)
        policy.to_excel(xw, sheet_name="Policy Simulation", index=False)
        for ws in xw.book.worksheets:
            ws.freeze_panes = "A2"
            for col in ws.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 45)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as con:
        res = run_sql(con)

    cust = flag_anomalies(res["03_customer_returns"])
    par = pareto(cust)
    policy = simulate_policy(cust)
    flagged = (cust[cust["anomaly_flag"] == 1]
               .sort_values("anomaly_score", ascending=False)
               [["customer_id", "country", "purchase_invoices", "return_invoices", "gross_sales",
                 "returned_value", "return_rate", "anomaly_score"]])
    flagged.to_csv(OUT / "flagged_customers.csv", index=False)
    policy.to_csv(OUT / "policy_simulation.csv", index=False)

    m = res["01_monthly_return_rate"]
    total_sales, total_ret = m["gross_sales"].sum(), m["returned_value"].sum()
    top10 = res["02_top_returned_products"].head(10)["returned_value"].sum()
    flagged_share = 100 * flagged["returned_value"].sum() / cust["returned_value"].sum()
    kpis = pd.DataFrame([
        ("Months analyzed", len(m)),
        ("Gross sales (GBP)", round(total_sales, 2)),
        ("Returned value (GBP)", round(total_ret, 2)),
        ("Overall return rate (%)", round(100 * total_ret / total_sales, 2)),
        ("Customers analyzed", par["customers"]),
        ("Customers with any return", par["customers_with_returns"]),
        ("% of customers driving 50% of returned value", round(par["pct_customers_for_50pct"], 2)),
        ("% of customers driving 80% of returned value", round(par["pct_customers_for_80pct"], 2)),
        ("Top 10 products' share of returned value (%)", round(100 * top10 / total_ret, 2)),
        ("Customers flagged as anomalous", len(flagged)),
        ("Flagged customers' share of returned value (%)", round(flagged_share, 2)),
    ], columns=["metric", "value"], dtype=object)
    kpis.to_csv(OUT / "kpis.csv", index=False)

    charts(res, par, policy)
    excel(res, flagged, policy, kpis)

    best = policy[(policy["fee_pct"] == 10)].sort_values("est_fee_recovered", ascending=False)
    lines = ["# Findings (generated from your data; quote only these numbers)\n", "## KPIs\n"]
    lines += [f"- {r.metric}: {r.value:,}" if isinstance(r.value, (int, float)) else f"- {r.metric}: {r.value}"
              for r in kpis.itertuples()]
    lines += ["\n## Policy simulation (10% restocking fee)\n",
              best[["return_rate_threshold_pct", "customers_affected", "pct_of_customers",
                    "est_fee_recovered", "pct_of_sales_at_risk"]].to_markdown(index=False)]
    (OUT / "findings.md").write_text("\n".join(lines))
    print((OUT / "findings.md").read_text())


if __name__ == "__main__":
    main()

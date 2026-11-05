"""
Step 1 (Measure): load the UCI Online Retail II data into a SQLite database.

Usage:
    python load_data.py data/online_retail_II.xlsx
    python load_data.py data/online_retail_II.csv

Creates returns.db with one cleaned table, `transactions`.
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent / "returns.db"

# Stock codes that are fees, postage or manual adjustments, not products.
NON_PRODUCT_CODES = {
    "POST", "DOT", "M", "D", "C2", "CRUK", "BANK CHARGES", "AMAZONFEE",
    "PADS", "S", "B", "ADJUST", "ADJUST2", "TEST001", "TEST002",
}


def read_raw(path: Path) -> pd.DataFrame:
    if path.suffix.lower() in {".xlsx", ".xls"}:
        # The UCI file has two sheets (2009-2010 and 2010-2011); stack them.
        sheets = pd.read_excel(path, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
        return pd.concat(sheets.values(), ignore_index=True)
    return pd.read_csv(path, dtype={"Invoice": str, "StockCode": str}, encoding="latin-1")


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={
        "Invoice": "invoice", "StockCode": "stock_code", "Description": "description",
        "Quantity": "quantity", "InvoiceDate": "invoice_date", "Price": "price",
        "Customer ID": "customer_id", "Country": "country",
    })
    start = len(df)

    df = df.drop_duplicates()
    df["stock_code"] = df["stock_code"].astype(str).str.strip().str.upper()
    df = df[~df["stock_code"].isin(NON_PRODUCT_CODES)]
    df = df[df["price"] > 0]

    df["invoice"] = df["invoice"].astype(str)
    # In this dataset a cancelled / returned line has an invoice starting with "C".
    df["is_return"] = df["invoice"].str.startswith("C").astype(int)
    df = df[((df["is_return"] == 1) & (df["quantity"] < 0)) | ((df["is_return"] == 0) & (df["quantity"] > 0))]

    df["invoice_date"] = pd.to_datetime(df["invoice_date"])
    df["month"] = df["invoice_date"].dt.strftime("%Y-%m")
    df["line_value"] = (df["quantity"] * df["price"]).round(2)  # negative for returns
    df["customer_id"] = df["customer_id"].astype("Int64").astype(str).replace("<NA>", None)
    df["description"] = df["description"].astype(str).str.strip().str.upper()

    print(f"Rows read: {start:,}  |  rows kept after cleaning: {len(df):,}")
    return df[["invoice", "stock_code", "description", "quantity", "invoice_date", "month",
               "price", "line_value", "customer_id", "country", "is_return"]]


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: python load_data.py <path to online_retail_II .xlsx or .csv>")
    df = clean(read_raw(Path(sys.argv[1])))
    with sqlite3.connect(DB_PATH) as con:
        df.to_sql("transactions", con, if_exists="replace", index=False)
        con.execute("CREATE INDEX IF NOT EXISTS ix_cust ON transactions(customer_id)")
        con.execute("CREATE INDEX IF NOT EXISTS ix_code ON transactions(stock_code)")
    print(f"Loaded into {DB_PATH.name}, table 'transactions'.")


if __name__ == "__main__":
    main()

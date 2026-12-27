"""Run reproducible EDA for the Olist BI capstone."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DEMO = ROOT / "data" / "demo"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
OUT.mkdir(exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

FILES = {
    "customers": ("olist_customers_dataset.csv", "customers.csv"),
    "orders": ("olist_orders_dataset.csv", "orders.csv"),
    "items": ("olist_order_items_dataset.csv", "order_items.csv"),
    "payments": ("olist_order_payments_dataset.csv", "order_payments.csv"),
}

def load_tables():
    use_full = all((RAW / pair[0]).exists() for pair in FILES.values())
    folder = RAW if use_full else DEMO
    tables = {}
    for key, (full_name, demo_name) in FILES.items():
        filename = full_name if use_full else demo_name
        tables[key] = pd.read_csv(folder / filename)
    print(f"Data mode: {'FULL OLIST' if use_full else 'SYNTHETIC DEMO'}")
    return tables, use_full

def main():
    t, is_full = load_tables()
    customers, orders, items = t["customers"], t["orders"], t["items"]
    orders["order_purchase_timestamp"] = pd.to_datetime(
        orders["order_purchase_timestamp"], errors="coerce"
    )
    # customer_unique_id is the stable person-level key in the Olist dataset.
    if "customer_unique_id" not in customers.columns:
        customers["customer_unique_id"] = customers["customer_id"]
    delivered = orders.loc[orders["order_status"].eq("delivered")].copy()
    delivered = delivered.dropna(subset=["order_purchase_timestamp"])
    order_gmv = (items.groupby("order_id", as_index=False)["price"]
                 .sum().rename(columns={"price": "gmv"}))
    fact = (delivered.merge(customers[["customer_id","customer_unique_id"]],
                            on="customer_id", how="left")
            .merge(order_gmv, on="order_id", how="left"))
    fact["order_month"] = fact["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    monthly = (fact.groupby("order_month", as_index=False)
               .agg(orders=("order_id","nunique"),
                    active_customers=("customer_unique_id","nunique"),
                    gmv=("gmv","sum")))
    monthly["avg_order_gmv"] = monthly["gmv"] / monthly["orders"]
    monthly.to_csv(OUT/"monthly_revenue.csv", index=False)

    # Customer-month activity and first-purchase cohort.
    cm = fact[["customer_unique_id","order_month"]].drop_duplicates()
    first = cm.groupby("customer_unique_id")["order_month"].min().rename("cohort_month")
    cm = cm.join(first, on="customer_unique_id")
    cm["month_number"] = ((cm["order_month"].dt.year-cm["cohort_month"].dt.year)*12
                          + cm["order_month"].dt.month-cm["cohort_month"].dt.month)
    cohort_sizes = first.groupby(first).size().rename("cohort_size")
    retention = (cm.groupby(["cohort_month","month_number"])["customer_unique_id"]
                 .nunique().rename("customers").reset_index()
                 .merge(cohort_sizes, on="cohort_month"))
    retention["retention_pct"] = 100*retention["customers"]/retention["cohort_size"]
    retention.to_csv(OUT/"cohort_retention.csv", index=False)

    # Churn proxy based on last observed purchase and 90-day inactivity.
    last = fact.groupby("customer_unique_id")["order_purchase_timestamp"].max()
    end = fact["order_purchase_timestamp"].max()
    churn = last.rename("last_purchase").reset_index()
    churn["days_inactive"] = (end-churn["last_purchase"]).dt.days
    churn["churn_proxy_90d"] = churn["days_inactive"] > 90
    churn.to_csv(OUT/"customer_inactivity.csv", index=False)

    # IQR anomaly screening at order level.
    q1, q3 = order_gmv["gmv"].quantile([.25,.75])
    upper = q3 + 1.5*(q3-q1)
    anomalies = order_gmv.loc[order_gmv["gmv"] > upper].copy()
    anomalies["upper_iqr_bound"] = upper
    anomalies.sort_values("gmv", ascending=False).to_csv(OUT/"revenue_anomalies.csv", index=False)

    # Visuals.
    plt.figure(figsize=(10,5))
    plt.plot(monthly["order_month"], monthly["gmv"], marker="o")
    plt.title("Monthly delivered-order GMV"); plt.xlabel("Month"); plt.ylabel("GMV (dataset currency)")
    plt.xticks(rotation=45); plt.tight_layout()
    plt.savefig(FIG/"monthly_gmv.png", dpi=150); plt.close()

    pivot = retention.pivot(index="cohort_month", columns="month_number", values="retention_pct")
    plt.figure(figsize=(10,5))
    plt.imshow(pivot, aspect="auto", interpolation="nearest")
    plt.colorbar(label="Retention (%)"); plt.title("Cohort retention heatmap")
    plt.xlabel("Months since first purchase"); plt.ylabel("Cohort month")
    plt.tight_layout(); plt.savefig(FIG/"cohort_retention.png", dpi=150); plt.close()

    plt.figure(figsize=(8,5))
    plt.hist(order_gmv["gmv"].dropna(), bins=30)
    plt.axvline(upper, linestyle="--", label=f"IQR upper bound: {upper:.2f}")
    plt.title("Order GMV distribution and anomaly threshold")
    plt.xlabel("Order GMV"); plt.ylabel("Number of orders"); plt.legend()
    plt.tight_layout(); plt.savefig(FIG/"order_gmv_distribution.png", dpi=150); plt.close()

    print(f"Delivered orders: {fact['order_id'].nunique():,}")
    print(f"Unique customers: {fact['customer_unique_id'].nunique():,}")
    print(f"Delivered GMV: {fact['gmv'].sum():,.2f}")
    print(f"90-day inactive customers: {int(churn['churn_proxy_90d'].sum()):,}")
    print(f"IQR anomaly candidates: {len(anomalies):,}")
    print("Outputs saved under outputs/")

if __name__ == "__main__":
    main()

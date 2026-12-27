# Olist E-commerce BI & SQL Analytics Pipeline

**Capstone:** End-to-end Business Intelligence & SQL Analytics Pipeline  
**Dataset:** Brazilian E-Commerce Public Dataset by Olist (2016–2018)  
**Stack:** PostgreSQL SQL, Python, pandas, Matplotlib

## Project summary
A reproducible analytics project that joins customer, order, item and payment tables to investigate revenue trends, repeat-purchase retention, cohort churn and unusual order values. It includes analytical SQL (CTEs, joins and window functions), a Python EDA pipeline, generated charts/CSV outputs and business recommendations.

> **Important data note:** `data/demo/` contains a tiny **synthetic demonstration dataset**, not Olist observations. It allows the pipeline to run immediately. For portfolio analysis, download the real dataset from [Kaggle – Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and place the extracted CSVs in `data/raw/`. Do not describe demo outputs as findings from Olist.

## Questions answered
1. How does monthly gross merchandise value (GMV) and order volume change?
2. What share of customers make another purchase in later months?
3. Which acquisition cohorts retain customers over time?
4. Which customers have not returned within the chosen inactivity window?
5. Which orders are unusually high-value compared with the distribution?

## Metrics & definitions
- **GMV:** Sum of item `price` for delivered orders. Freight and payments are excluded to avoid mixing merchandise value with shipping/payment accounting.
- **Orders:** Count of distinct delivered `order_id`.
- **Active customer:** Distinct `customer_unique_id` with at least one delivered order in a month.
- **Repeat customer:** Customer with more than one delivered order over the analysis period.
- **Cohort:** Calendar month of a customer's first delivered order.
- **Cohort retention:** Customers in a cohort who ordered in a later month / cohort size. Month 0 is 100%.
- **Churn proxy:** Customer is considered inactive if no purchase occurs in the final 90 days of the observed period. This is an operational proxy, not proof the customer permanently churned.
- **Revenue anomaly:** Order GMV above Q3 + 1.5 × IQR. This flags candidates for investigation; it does not imply fraud or error.

## Repository layout
```text
.
├── data/
│   ├── demo/                 # Tiny synthetic sample; safe to commit
│   └── raw/                  # Put full Olist CSV files here (gitignored)
├── outputs/figures/          # Generated charts
├── sql/
│   ├── 01_schema.sql
│   └── 02_analysis.sql
├── src/
│   └── run_eda.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Run locally (Windows PowerShell)
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/run_eda.py
```
The script automatically uses `data/raw/` when the four required full-data files exist; otherwise it uses `data/demo/`. It writes CSV summaries and PNG charts under `outputs/`.

### Full Olist data
Download and extract the Olist dataset. Copy these files into `data/raw/`:
- `olist_customers_dataset.csv`
- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_order_payments_dataset.csv`

The Python script accepts those filenames. It uses `customer_unique_id` for customer identity because Olist's `customer_id` identifies an order-level customer record. The full Olist dataset is licensed **CC BY-NC-SA 4.0**; follow attribution and non-commercial/share-alike terms on the dataset page.

## SQL workflow (PostgreSQL)
1. Create a database, e.g. `olist_bi`.
2. Import the four CSVs as tables named `customers`, `orders`, `order_items`, `order_payments` using the schema in `sql/01_schema.sql`.
3. Run `sql/02_analysis.sql` query-by-query in pgAdmin or psql.
4. For the demo dataset, use the Python pipeline; the SQL scripts are designed for the full Olist column names shown in the schema.

## Interpretation & action framework
- If retention falls sharply after month 0, test post-purchase email/loyalty nudges and measure incremental repeat orders against a holdout group.
- If revenue is concentrated in a small number of orders, validate large transactions and report median alongside mean.
- If monthly GMV drops, decompose the change into order count and average order value before changing marketing spend.
- Treat inactivity as a reactivation segment, not a definitive churn label; test a time-based win-back campaign.

## Limitations
- Olist is a historical marketplace dataset, not live company data.
- Repeat purchases may be undercounted if customers use different accounts.
- Revenue is item-price GMV, not recognized accounting revenue or profit.
- The IQR rule is a simple screening method and should be reviewed with domain context.
- The full raw dataset is intentionally excluded from Git history; users download it from the original source.

## Data source
Olist, *Brazilian E-Commerce Public Dataset*, published on Kaggle:  
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

## Suggested GitHub repository description
`End-to-end e-commerce BI capstone using PostgreSQL, SQL CTEs/window functions and Python EDA to analyze revenue, cohort retention, churn proxies and anomalies.`

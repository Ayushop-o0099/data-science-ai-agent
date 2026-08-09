import pandas as pd

from agent.memory import ConversationMemory
from services.csv_reader import CSVReader


SESSION_ID = "retail-demo"
DATASET = "storage/uploads/retail_demo_data.csv"
MARKER = "Why did sales decrease in the last month?"


def money(value):
    return f"£{value:,.2f}"


def main():
    memory = ConversationMemory()
    session = memory.load_session(SESSION_ID)
    if not session:
        raise ValueError("Retail demo session was not found.")
    if any(message.get("content") == MARKER for message in session.get("messages", [])):
        print("Business investigation messages already exist.")
        return

    df = CSVReader.read(DATASET)
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df["Revenue"] = pd.to_numeric(df["Quantity"], errors="coerce") * pd.to_numeric(df["UnitPrice"], errors="coerce")
    completed = (df["Quantity"] > 0) & (df["UnitPrice"] >= 0) & ~df["InvoiceNo"].astype(str).str.upper().str.startswith("C")
    sales = df.loc[completed].copy()
    monthly = sales.set_index("InvoiceDate").resample("ME").agg(
        revenue=("Revenue", "sum"), quantity=("Quantity", "sum"),
        rows=("Revenue", "size"), invoices=("InvoiceNo", "nunique"),
        customers=("CustomerID", "nunique"), avg_price=("UnitPrice", "mean"),
    )
    november = monthly.loc[pd.Timestamp("2011-11-30")]
    december = monthly.loc[pd.Timestamp("2011-12-31")]
    decline = (1 - december.revenue / november.revenue) * 100
    best_period = monthly[monthly.index < pd.Timestamp("2011-12-01")]["revenue"].idxmax()
    best = monthly.loc[best_period]
    returns = df["Quantity"].lt(0)
    return_value = abs(float(df.loc[returns, "Revenue"].sum()))
    country_revenue = sales.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
    uk_share = float(country_revenue.iloc[0] / country_revenue.sum() * 100)
    product_quantity = sales.groupby("Description")["Quantity"].sum().sort_values(ascending=False)
    top10_share = float(product_quantity.head(10).sum() / product_quantity.sum() * 100)
    known_revenue_share = float(sales.loc[sales["CustomerID"].notna(), "Revenue"].sum() / sales["Revenue"].sum() * 100)

    pairs = [
        (
            MARKER,
            f"""# Why the Last-Month Sales Figure Is Lower

Positive completed-sales revenue falls from **{money(november.revenue)} in November 2011** to **{money(december.revenue)} in December 2011**, an apparent decline of **{decline:.1f}%**.

The main measurable explanation is that December is **incomplete**: the dataset ends on **9 December 2011**, while November contains a full month. December therefore has only **{int(december.invoices):,} invoices** and **{int(december.customers):,} known customers**, compared with **{int(november.invoices):,} invoices** and **{int(november.customers):,} customers** in November.

This dataset does not prove that underlying demand declined. A fair comparison would use the first nine days of both months or compare average daily revenue. Promotions, stock availability, holidays, and marketing data would be needed to explain causal changes.""",
        ),
        (
            "Which month performed best, and is there evidence of seasonality?",
            f"""# Peak Month and Seasonality

The strongest complete month is **{best_period.strftime('%B %Y')}**, with **{money(best.revenue)} positive revenue**, **{int(best.quantity):,} units**, and **{int(best.invoices):,} invoices**.

Revenue rises from September through November, which is consistent with a year-end retail peak. However, the file covers only about one year, so it is not enough to establish a recurring seasonal pattern. Multiple years plus promotion and holiday calendars would be needed for strong seasonality claims.""",
        ),
        (
            "How dependent is the business on the United Kingdom?",
            f"""# Geographic Concentration

The United Kingdom contributes **{uk_share:.2f}% of positive completed-sales revenue**. That makes the business highly concentrated in one market.

This concentration can simplify operations, but it also increases exposure to UK-specific demand, regulation, currency conditions, logistics, and economic changes. International markets should be compared using both total revenue and growth rate because small markets can grow quickly from a low base.""",
        ),
        (
            "How much do returns and cancellations affect the analysis?",
            f"""# Returns and Cancellation Impact

The dataset contains **{int(returns.sum()):,} rows with negative Quantity**. Their combined signed transaction value is approximately **-{money(return_value)}**.

These records should not be silently deleted. They are essential for return-rate, product-quality, customer-service, and net-revenue analysis. For gross demand rankings they should be separated from positive sales; for financial analysis they should be incorporated according to confirmed accounting rules.""",
        ),
        (
            "How does missing CustomerID affect business conclusions?",
            f"""# Impact of Missing Customer Identifiers

Transactions linked to known customers account for approximately **{known_revenue_share:.2f}% of positive revenue**. The remainder cannot be reliably assigned to an individual customer.

Aggregate product and country analysis can still include those transactions. Customer lifetime value, repeat-purchase, churn, and segmentation analysis should exclude or separately label them. Imputing a made-up CustomerID would incorrectly merge unrelated customers and bias customer metrics.""",
        ),
        (
            "Are sales concentrated in only a few products?",
            f"""# Product Concentration

The top 10 product descriptions contribute approximately **{top10_share:.2f}% of positive unit quantity**. This indicates that volume is not entirely dependent on a tiny group of products, although the top products remain operationally important.

Management should compare quantity with revenue and margin. A high-volume product is not necessarily highly profitable, and this dataset does not contain product cost or gross-margin information.""",
        ),
        (
            "What business actions should management take based on these findings?",
            """# Recommended Business Actions

1. Compare equivalent date windows before declaring a monthly decline.
2. Separate gross sales, returns, cancellations, and net revenue in reporting.
3. Investigate the causes of missing CustomerID values before customer segmentation.
4. Monitor UK concentration and track international growth separately.
5. Combine revenue with product cost and margin before making assortment decisions.
6. Add promotion, inventory, stockout, and marketing data to explain demand changes.

These actions follow directly from measured patterns while avoiding unsupported causal conclusions.""",
        ),
    ]

    for question, answer in pairs:
        memory.add_message(SESSION_ID, "user", question)
        memory.add_message(SESSION_ID, "assistant", answer)
    print(f"Added {len(pairs)} business question-and-answer pairs.")


if __name__ == "__main__":
    main()

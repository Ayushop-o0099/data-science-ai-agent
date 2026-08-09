import pandas as pd

from services.csv_reader import CSVReader


class BusinessAnalysisTool:
    """Compute common retail KPIs without asking the LLM to estimate them."""

    REQUIRED = ["InvoiceNo", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]

    def analyze(self, file_path: str, query: str = ""):
        df = CSVReader.read(file_path)
        lookup = {str(column).lower(): column for column in df.columns}
        missing = [name for name in self.REQUIRED if name.lower() not in lookup]
        if missing:
            raise ValueError("Retail business analysis requires columns: " + ", ".join(self.REQUIRED) + ". Missing: " + ", ".join(missing))

        invoice = lookup["invoiceno"]
        quantity_col = lookup["quantity"]
        date_col = lookup["invoicedate"]
        price_col = lookup["unitprice"]
        customer = lookup["customerid"]
        country = lookup["country"]
        product = lookup.get("description") or lookup.get("stockcode")
        if product is None:
            raise ValueError("Retail product analysis requires Description or StockCode.")

        quantity = pd.to_numeric(df[quantity_col], errors="coerce")
        price = pd.to_numeric(df[price_col], errors="coerce")
        invoices = df[invoice].astype(str)
        dates = pd.to_datetime(df[date_col], errors="coerce")
        completed = quantity.gt(0) & price.ge(0) & ~invoices.str.upper().str.startswith("C", na=False)

        sales = df.loc[completed].copy()
        sales["_quantity"] = quantity.loc[completed]
        sales["_revenue"] = quantity.loc[completed] * price.loc[completed]
        sales["_date"] = dates.loc[completed]

        def ranked(series, key, currency=False):
            return [
                {"name": "Missing" if pd.isna(label) else str(label), key: round(float(value), 2) if currency else int(value)}
                for label, value in series.head(10).items()
            ]

        by_quantity = sales.groupby(product, dropna=False)["_quantity"].sum().sort_values(ascending=False)
        by_product_revenue = sales.groupby(product, dropna=False)["_revenue"].sum().sort_values(ascending=False)
        by_country = sales.groupby(country, dropna=False)["_revenue"].sum().sort_values(ascending=False)
        by_customer = sales.dropna(subset=[customer]).groupby(customer)["_revenue"].sum().sort_values(ascending=False)
        by_month = sales.dropna(subset=["_date"]).set_index("_date")["_revenue"].resample("ME").sum().sort_values(ascending=False)

        return {
            "source_rows": int(len(df)),
            "completed_positive_rows": int(completed.sum()),
            "excluded_rows": int((~completed).sum()),
            "positive_revenue": round(float(sales["_revenue"].sum()), 2),
            "top_products_by_quantity": ranked(by_quantity, "quantity"),
            "top_products_by_revenue": ranked(by_product_revenue, "revenue", True),
            "top_countries_by_revenue": ranked(by_country, "revenue", True),
            "top_customers_by_revenue": ranked(by_customer, "revenue", True),
            "busiest_months_by_revenue": [
                {"period": str(period.date()), "revenue": round(float(value), 2)}
                for period, value in by_month.head(10).items()
            ],
            "filters": ["Quantity > 0", "UnitPrice >= 0", "InvoiceNo does not start with C", "Missing CustomerID excluded only from customer ranking"],
        }

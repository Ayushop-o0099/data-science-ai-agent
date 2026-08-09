from datetime import datetime
from pathlib import Path
import shutil

import matplotlib.pyplot as plt

from agent.memory import ConversationMemory
from services.dataset_cache import DatasetCache
from services.response_formatter import ResponseFormatter
from tools.profiler import DataProfiler
from tools.statistics_tool import StatisticsTool
from tools.missing_values_tool import MissingValuesTool
from tools.data_quality_tool import DataQualityTool
from tools.data_cleaning_tool import DataCleaningTool
from tools.correlation_tool import CorrelationTool
from tools.business_analysis_tool import BusinessAnalysisTool
from services.csv_reader import CSVReader


SOURCE = Path(r"C:\Users\ncdtg\Downloads\data.csv\data.csv")
SESSION_ID = "retail-demo"
UPLOAD = Path("storage/uploads/retail_demo_data.csv")
CHART = Path("storage/charts/retail_demo_top_products.png")


def add(memory, role, content, **artifacts):
    memory.add_message(SESSION_ID, role, content, **artifacts)


def main():
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)

    # Re-encode once so both CSVReader and the API dataset preview can read it.
    df = CSVReader.read(str(SOURCE))
    UPLOAD.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(UPLOAD, index=False, encoding="utf-8")

    profile = DataProfiler().profile(str(UPLOAD))
    statistics = StatisticsTool().analyze(str(UPLOAD))
    missing = MissingValuesTool().analyze(str(UPLOAD))
    quality = DataQualityTool().analyze(str(UPLOAD))
    correlation = CorrelationTool().analyze(str(UPLOAD))
    business = BusinessAnalysisTool().analyze(str(UPLOAD))
    cleaning = DataCleaningTool().clean(str(UPLOAD), session_id=SESSION_ID, query="clean the dataset conservatively")

    CHART.parent.mkdir(parents=True, exist_ok=True)
    top = business["top_products_by_quantity"][:10]
    labels = [item["name"][:34] for item in reversed(top)]
    values = [item["quantity"] for item in reversed(top)]
    plt.figure(figsize=(10, 6))
    plt.barh(labels, values, color="#a855f7")
    plt.xlabel("Total positive quantity")
    plt.title("Top 10 Products by Positive Sales Quantity", fontweight="bold")
    plt.grid(axis="x", alpha=0.2)
    plt.tight_layout()
    plt.savefig(CHART, dpi=150, bbox_inches="tight")
    plt.close()

    memory = ConversationMemory()
    existing = memory.load_session(SESSION_ID)
    if existing:
        memory.delete_session(SESSION_ID)
    memory.create_session(SESSION_ID)
    session = memory.load_session(SESSION_ID)
    session["title"] = "Retail Data Science Demo"
    session["created_at"] = str(datetime.now())
    memory._save(SESSION_ID, session)
    memory.set_dataset(SESSION_ID, str(UPLOAD.resolve()))

    cache = DatasetCache()
    for key, value in {
        "profile": profile,
        "statistics": statistics,
        "missing_values": missing,
        "quality": quality,
        "correlation": correlation,
        "business_analysis": business,
        "cleaning": cleaning,
        "chart": str(CHART),
        "chart_metadata": {
            "chart_type": "Horizontal Bar Chart",
            "title": "Top 10 Products by Positive Sales Quantity",
            "x_axis": "Total positive quantity",
            "y_axis": "Product description",
            "summary": "Products ranked after excluding non-positive quantities and cancelled invoices.",
        },
    }.items():
        cache.save(SESSION_ID, key, value)

    add(memory, "user", "Explain this retail dataset and its business purpose.")
    add(memory, "assistant", f"""# Dataset Understanding

This is an **online retail transaction dataset**. Each row represents one product line within an invoice; one invoice can contain several product rows.

- **InvoiceNo:** transaction identifier; values beginning with `C` commonly represent cancellations.
- **StockCode:** internal product identifier.
- **Description:** product name.
- **Quantity:** units sold; negative values can indicate returns.
- **InvoiceDate:** transaction date and time.
- **UnitPrice:** price per unit.
- **CustomerID:** customer identifier; it should be treated as an identifier, not a continuous measurement.
- **Country:** customer or delivery country.

The dataset contains **{profile['rows']:,} rows**, **{profile['columns']} columns**, and **{profile['duplicates']:,} duplicate rows**. It can support sales, product, customer, geographic, return, and demand analysis.""")

    add(memory, "user", "Assess the dataset quality and identify the most important risks.")
    add(memory, "assistant", f"""# Data Quality Assessment

- Total missing cells: **{missing['total_missing']:,}**
- Missing CustomerID: **{missing['columns_with_missing'].get('CustomerID', 0):,} ({missing['missing_percentage'].get('CustomerID', 0)}%)**
- Missing Description: **{missing['columns_with_missing'].get('Description', 0):,} ({missing['missing_percentage'].get('Description', 0)}%)**
- Duplicate rows: **{profile['duplicates']:,}**
- Negative Quantity records: **{statistics['negative_counts'].get('Quantity', 0):,}**
- Negative UnitPrice records: **{statistics['negative_counts'].get('UnitPrice', 0):,}**
- Zero UnitPrice records: **{statistics['zero_counts'].get('UnitPrice', 0):,}**

The main risks are unidentified customers, returns/cancellations being counted as sales, duplicate transactions, and extreme quantity or price values. Customer-level analysis should exclude missing IDs, but aggregate sales analysis should not automatically discard those transactions.""")

    add(memory, "user", "Clean the dataset conservatively and keep the original unchanged.")
    add(memory, "assistant", ResponseFormatter.data_cleaning(cleaning), cleaned_file=cleaning["output_path"])

    add(memory, "user", "Show the most important computed retail results.")
    add(memory, "assistant", ResponseFormatter.business_analysis(business))

    add(memory, "user", "Create a chart of the top products by positive quantity sold.")
    add(memory, "assistant", """# Product Performance Chart

The chart ranks products using **positive completed sales only**. Returns, non-positive quantities, and invoices beginning with `C` are excluded. This prevents cancellation activity from inflating or reversing the ranking.

The chart is a real saved analysis artifact generated from the attached dataset.""", chart=str(CHART))

    add(memory, "user", "Explain the strongest correlations and their limitations.")
    add(memory, "assistant", ResponseFormatter.correlation(correlation) + "\n\nCorrelation describes association, not causation. CustomerID is an identifier, so correlations involving it are not meaningful business relationships. Extreme quantities and prices can also distort Pearson correlation.")

    add(memory, "user", "Should we train a machine-learning model on this dataset?")
    add(memory, "assistant", """# Modeling Recommendation

The dataset has **no clearly defined business target**, so model training should not begin until the prediction objective is chosen.

Reasonable future projects include customer purchase propensity, product demand forecasting, return-risk prediction, and customer segmentation. `InvoiceNo`, `StockCode`, and `CustomerID` require identifier safeguards, while post-outcome fields must be checked for leakage.

Using `Country` as a target can demonstrate the AutoML pipeline, but it is highly imbalanced and has limited business value. Any resulting score should be presented as a technical experiment, not a production-ready solution.""")

    add(memory, "user", "Give me the final executive summary and next actions.")
    add(memory, "assistant", f"""# Executive Summary

1. The dataset provides a large transaction-level view of retail activity across **{profile['rows']:,} product lines**.
2. Data quality requires attention: missing customer identifiers, duplicates, returns, cancellations, and extreme values can materially change conclusions.
3. Positive completed-sales revenue is **£{business['positive_revenue']:,.2f}** across **{business['completed_positive_rows']:,} qualifying rows**.
4. The United Kingdom dominates positive revenue, so international comparisons should show both absolute values and market concentration.
5. The cleaned CSV and product chart are ready to download and reuse.

## Recommended next actions

- Confirm business rules for returns, cancellations, postage, and adjustments.
- Build validated invoice- and customer-level tables before customer segmentation.
- Choose a measurable business target before training a predictive model.
- Add promotions, costs, inventory, and product categories for stronger forecasting and profitability analysis.""")

    print(SESSION_ID)
    print(memory._get_file(SESSION_ID))
    print(cleaning["output_path"])
    print(CHART)


if __name__ == "__main__":
    main()

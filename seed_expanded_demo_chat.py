from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from agent.memory import ConversationMemory
from services.csv_reader import CSVReader
from services.dataset_cache import DatasetCache
from services.response_formatter import ResponseFormatter
from tools.correlation_tool import CorrelationTool
from tools.data_cleaning_tool import DataCleaningTool
from tools.data_quality_tool import DataQualityTool
from tools.missing_values_tool import MissingValuesTool
from tools.profiler import DataProfiler
from tools.statistics_tool import StatisticsTool


SOURCE = Path(r"C:\Users\ncdtg\Downloads\data.csv\Expanded_Dataset.csv")
UPLOAD = Path("storage/uploads/expanded_demo_data.csv")
SESSION_ID = "expanded-demo"
CHART_DIR = Path("storage/charts")


def currency(value):
    return f"${value:,.2f}"


def add(memory, role, content, **artifacts):
    memory.add_message(SESSION_ID, role, content, **artifacts)


def main():
    df = CSVReader.read(str(SOURCE))
    UPLOAD.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(UPLOAD, index=False, encoding="utf-8")

    clean_df = df.drop_duplicates().copy()
    profile = DataProfiler().profile(str(UPLOAD))
    statistics = StatisticsTool().analyze(str(UPLOAD))
    missing = MissingValuesTool().analyze(str(UPLOAD))
    quality = DataQualityTool().analyze(str(UPLOAD))
    correlation = CorrelationTool().analyze(str(UPLOAD))
    cleaning = DataCleaningTool().clean(str(UPLOAD), session_id=SESSION_ID, query="remove duplicates and clean dataset conservatively")

    annual = clean_df.groupby("Year").agg(units=("Units Sold", "sum"), revenue=("Revenue ($)", "sum"))
    annual["revenue_per_unit"] = annual["revenue"] / annual["units"]
    region = clean_df.groupby("Region").agg(units=("Units Sold", "sum"), revenue=("Revenue ($)", "sum")).sort_values("revenue", ascending=False)
    product = clean_df.groupby("Product Model").agg(units=("Units Sold", "sum"), revenue=("Revenue ($)", "sum")).sort_values("revenue", ascending=False)
    capability = clean_df.groupby("5G Capability").agg(rows=("Year", "size"), units=("Units Sold", "sum"), revenue=("Revenue ($)", "sum"), market_share=("Market Share (%)", "mean"))
    capability["avg_revenue_per_record"] = capability["revenue"] / capability["rows"]
    numeric_corr = clean_df.select_dtypes(include="number").corr()["Revenue ($)"].sort_values(ascending=False)

    CHART_DIR.mkdir(parents=True, exist_ok=True)
    annual_chart = CHART_DIR / "expanded_demo_annual_sales.png"
    region_chart = CHART_DIR / "expanded_demo_region_revenue.png"
    capability_chart = CHART_DIR / "expanded_demo_5g_comparison.png"

    fig, ax1 = plt.subplots(figsize=(9, 5.4))
    ax1.bar(annual.index.astype(str), annual.revenue / 1e9, color="#7c3aed", alpha=.88)
    ax1.set_ylabel("Revenue ($ billions)"); ax1.set_xlabel("Year")
    ax1.set_title("Deduplicated Annual Revenue", fontweight="bold"); ax1.grid(axis="y", alpha=.2)
    fig.tight_layout(); fig.savefig(annual_chart, dpi=150, bbox_inches="tight"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5.4))
    region.sort_values("revenue").revenue.div(1e9).plot(kind="barh", ax=ax, color="#a855f7")
    ax.set_xlabel("Revenue ($ billions)"); ax.set_ylabel(""); ax.set_title("Deduplicated Revenue by Region", fontweight="bold"); ax.grid(axis="x", alpha=.2)
    fig.tight_layout(); fig.savefig(region_chart, dpi=150, bbox_inches="tight"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    capability.revenue.div(1e9).plot(kind="bar", ax=ax, color=["#6d28d9", "#c084fc"])
    ax.set_ylabel("Revenue ($ billions)"); ax.set_xlabel("5G capability"); ax.set_title("Deduplicated Revenue: 5G vs Non-5G", fontweight="bold"); ax.tick_params(axis="x", rotation=0); ax.grid(axis="y", alpha=.2)
    fig.tight_layout(); fig.savefig(capability_chart, dpi=150, bbox_inches="tight"); plt.close(fig)

    memory = ConversationMemory()
    if memory.load_session(SESSION_ID):
        memory.delete_session(SESSION_ID)
    memory.create_session(SESSION_ID)
    session = memory.load_session(SESSION_ID)
    session["title"] = "Smartphone Sales & EDA Demo"
    session["created_at"] = str(datetime.now())
    memory._save(SESSION_ID, session)
    memory.set_dataset(SESSION_ID, str(UPLOAD.resolve()))

    cache = DatasetCache()
    for key, value in {"profile": profile, "statistics": statistics, "missing_values": missing, "quality": quality, "correlation": correlation, "cleaning": cleaning}.items():
        cache.save(SESSION_ID, key, value)

    add(memory, "user", "Explain this dataset, its columns, and the business questions it can answer.")
    add(memory, "assistant", f"""# Dataset and Business Purpose

This dataset describes smartphone sales and 5G-market conditions across **{profile['rows']:,} rows**, covering **{int(df.Year.min())}–{int(df.Year.max())}**, four quarters, multiple product models, and five regions.

- **Sales measures:** Units Sold and Revenue ($)
- **Product attributes:** Product Model and 5G Capability
- **Market measures:** Market Share, 5G Coverage, 5G Subscribers, 5G Speed, and Preference for 5G
- **Time and geography:** Year, Quarter, and Region

It can support product-performance, regional-sales, 5G adoption, annual trend, market concentration, and exploratory relationship analysis.""")

    add(memory, "user", "Perform an EDA and data-quality assessment before analyzing sales.")
    add(memory, "assistant", f"""# EDA and Data Quality

- Rows: **{len(df):,}**
- Columns: **{len(df.columns)}**
- Missing cells: **{int(df.isna().sum().sum()):,}**
- Exact duplicate rows: **{int(df.duplicated().sum()):,}**
- Rows after exact deduplication: **{len(clean_df):,}**
- Negative Market Share values: **{int((df['Market Share (%)'] < 0).sum()):,}**
- Negative 5G Subscriber values: **{int((df['5G Subscribers (millions)'] < 0).sum()):,}**

The major issue is duplication: **{df.duplicated().mean():.1%} of rows are exact duplicates**. Raw totals would therefore be greatly overstated. All following business totals use the deduplicated 360-row dataset. Negative market-share and subscriber values also require source validation rather than automatic imputation.""")

    add(memory, "user", "Clean the dataset and provide a downloadable file.")
    add(memory, "assistant", ResponseFormatter.data_cleaning(cleaning), cleaned_file=cleaning["output_path"])

    add(memory, "user", "What are the overall sales and revenue results after removing duplicates?")
    add(memory, "assistant", f"""# Overall Sales Results

After removing exact duplicates:

- Units sold: **{int(clean_df['Units Sold'].sum()):,}**
- Revenue: **{currency(clean_df['Revenue ($)'].sum())}**
- Average revenue per row: **{currency(clean_df['Revenue ($)'].mean())}**
- Average units per row: **{clean_df['Units Sold'].mean():,.1f}**

These are descriptive totals. Revenue is not profit because the dataset contains no product cost, discount, or operating-expense fields.""")

    add(memory, "user", "How did revenue change by year, and why did it decrease before 2024?")
    add(memory, "assistant", f"""# Annual Revenue Trend

Revenue moves from **{currency(annual.loc[2019, 'revenue'])} in 2019** to **{currency(annual.loc[2023, 'revenue'])} in 2023**, then recovers to **{currency(annual.loc[2024, 'revenue'])} in 2024**.

The data shows that revenue per unit declined from **{currency(annual.loc[2019, 'revenue_per_unit'])}** to **{currency(annual.loc[2023, 'revenue_per_unit'])}**, even though 2023 unit volume exceeded 2019. This suggests product or price mix contributed to the revenue decline.

The dataset cannot establish the underlying cause because it lacks list price, discount, cost, promotion, competitor, and inventory information.""", chart=str(annual_chart))

    add(memory, "user", "Why did revenue recover in 2024 even though unit sales were lower?")
    add(memory, "assistant", f"""# 2024 Revenue Recovery

Deduplicated units declined from **{int(annual.loc[2023, 'units']):,} in 2023** to **{int(annual.loc[2024, 'units']):,} in 2024**, but revenue increased from **{currency(annual.loc[2023, 'revenue'])}** to **{currency(annual.loc[2024, 'revenue'])}**.

The measurable driver is revenue per unit: it rose from **{currency(annual.loc[2023, 'revenue_per_unit'])}** to **{currency(annual.loc[2024, 'revenue_per_unit'])}**. That is consistent with a shift toward higher-value products or pricing, but product-level price and discount data would be needed to prove the cause.""")

    add(memory, "user", "Which regions generate the most revenue and unit sales?")
    region_lines = "\n".join(f"{i}. **{name}** — {currency(row.revenue)} revenue; {int(row.units):,} units" for i, (name, row) in enumerate(region.iterrows(), 1))
    add(memory, "assistant", "# Regional Sales Performance\n\n" + region_lines + "\n\nLatin America leads revenue, while revenue and unit rankings are not identical. This implies differences in product or value mix across regions.", chart=str(region_chart))

    add(memory, "user", "Which smartphone models are the strongest performers?")
    product_lines = "\n".join(f"{i}. **{name}** — {currency(row.revenue)} revenue; {int(row.units):,} units" for i, (name, row) in enumerate(product.head(10).iterrows(), 1))
    add(memory, "assistant", "# Top Smartphone Models\n\n" + product_lines + "\n\nGalaxy S22 5G leads deduplicated revenue. Product decisions should also consider margin, returns, customer acquisition cost, and lifecycle stage, none of which are included here.")

    add(memory, "user", "Do 5G-capable products perform better than non-5G products?")
    yes, no = capability.loc["Yes"], capability.loc["No"]
    add(memory, "assistant", f"""# 5G vs Non-5G Performance

- **5G products:** {int(yes.rows)} records, {int(yes.units):,} units, {currency(yes.revenue)} revenue
- **Non-5G products:** {int(no.rows)} records, {int(no.units):,} units, {currency(no.revenue)} revenue
- Average revenue per record: **{currency(yes.avg_revenue_per_record)} for 5G** vs **{currency(no.avg_revenue_per_record)} for non-5G**
- Average market share: **{yes.market_share:.2f}% for 5G** vs **{no.market_share:.2f}% for non-5G**

5G products perform better descriptively, but there are twice as many 5G rows. This is an association, not proof that 5G capability alone caused higher sales.""", chart=str(capability_chart))

    add(memory, "user", "Which factors have the strongest relationship with revenue?")
    corr_lines = "\n".join(f"- **{name}:** {value:.3f}" for name, value in numeric_corr.drop("Revenue ($)").head(6).items())
    add(memory, "assistant", "# Revenue Correlation Analysis\n\n" + corr_lines + "\n\nAll individual linear relationships are weak. Market Share and 5G Preference are the strongest among the available variables, but neither is strong enough to support a causal conclusion or single-variable prediction strategy.")

    add(memory, "user", "What unusual values or outliers should management investigate?")
    add(memory, "assistant", f"""# Values Requiring Investigation

- **{int((df['Market Share (%)'] < 0).sum())}** rows have negative market share.
- **{int((df['5G Subscribers (millions)'] < 0).sum())}** rows have negative 5G subscribers.
- Revenue and unit distributions should be checked by product, region, and period for extreme records.
- Exact duplicates must be removed before totals or modeling.

Negative market share and subscriber counts are not logically valid under normal definitions. They should be checked against the source system rather than replaced automatically without a business rule.""")

    add(memory, "user", "Give me the most important sales insights and recommended actions.")
    add(memory, "assistant", f"""# Executive Sales Insights

1. Exact duplicates inflate the raw dataset; reliable totals require deduplication from **1,000 to 360 rows**.
2. Deduplicated revenue is **{currency(clean_df['Revenue ($)'].sum())}** from **{int(clean_df['Units Sold'].sum()):,} units**.
3. Revenue declined through 2023 even as unit volume fluctuated, indicating an important value-mix effect.
4. The 2024 recovery is associated with a large increase in revenue per unit.
5. Latin America leads regional revenue, and Galaxy S22 5G leads product revenue.
6. 5G products outperform non-5G products descriptively, but row imbalance and confounding prevent a causal conclusion.

## Recommended Actions

- Validate and remove duplicate records in the source pipeline.
- Correct negative market-share and subscriber values with source owners.
- Investigate the product and price mix behind the 2024 revenue recovery.
- Track revenue, units, and revenue per unit together by product and region.
- Add price, discount, cost, margin, promotion, and inventory data for causal and profitability analysis.""")

    print(SESSION_ID)
    print(f"messages={len(memory.load_session(SESSION_ID)['messages'])}")


if __name__ == "__main__":
    main()

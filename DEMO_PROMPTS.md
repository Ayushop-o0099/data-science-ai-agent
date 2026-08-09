# Data Autopilot — Short Demo Prompts

Use this sequence for a focused 10–15 minute demonstration.

## Preparation

1. Open `http://127.0.0.1:8000`.
2. Create a new chat and name it **Retail Demo**.
3. Upload `C:\Users\ncdtg\Downloads\data.csv\data.csv`.
4. Show the automatic dataset card, preview, profile, and report link.

## 1. Understand the dataset

> Analyze the uploaded dataset. Explain what every column represents, identify its business purpose, and summarize the most important facts in simple language.

Show that the agent understands `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, and `Country`.

## 2. Find useful business insights

> Act as a retail analyst. Give me the five most important business insights from this dataset. Support every insight with computed evidence and recommend what management should investigate next.

## 3. Check data quality

> Perform a complete data-quality assessment. Check missing values, duplicates, invalid prices, negative quantities, cancelled invoices, identifier columns, high-cardinality fields, and suspicious records. Rank the problems by business risk.

Expected focus: missing customer IDs and descriptions, duplicate rows, returns, and cancelled transactions.

## 4. Create a cleaned file

> Clean the dataset conservatively and keep the original unchanged. Handle duplicates, missing descriptions, invalid values, returns, and cancellations appropriately. Explain every change with before-and-after counts and create a downloadable cleaned CSV.

Show the cleaning summary and download button.

## 5. Analyze relationships

> Show the strongest meaningful correlations among the numeric columns. Explain their direction and strength, separate facts from hypotheses, and remind me that correlation does not prove causation.

## 6. Generate a chart

> Create a bar chart of the top 10 product descriptions by total positive Quantity sold. Exclude missing descriptions, returns, cancellations, postage, and administrative adjustments. Use readable labels and explain the main takeaway.

Optional second chart:

> Create a monthly sales-quantity trend chart using InvoiceDate. Highlight peaks, declines, seasonality, and incomplete periods.

## 7. Train and compare models

The retail dataset has no ideal target, so use this mainly to demonstrate the technical workflow.

> Train and compare classification models using Country as the target. Exclude InvoiceNo, CustomerID, and other identifier or leakage-prone columns. Show the preprocessing, model leaderboard, evaluation metrics, limitations, and save the best complete pipeline.

Show the model leaderboard and `.pkl` pipeline download.

Explain that the metrics are holdout estimates, not production guarantees, and that `Country` may be imbalanced.

## 8. Test the saved model

1. Click **Test model with CSV** beside the saved pipeline.
2. Upload a compatible labeled CSV.
3. Show the evaluation metrics and predictions CSV download.

Follow-up prompt:

> Explain the external test results and why they may differ from the original holdout results.

## 9. Forecast future demand

> Use InvoiceDate as the time column and Quantity as the value column. Aggregate positive quantities by day, forecast the next 30 days, show the forecast chart and validation result, and provide the downloadable forecast CSV.

Explain that a forecast is an estimate affected by seasonality, returns, promotions, and limited historical coverage.

## 10. Generate the final report

> Create a professional dataset report covering the dataset purpose, profile, quality problems, cleaning changes, business insights, charts, modeling limitations, forecast considerations, and recommended next steps.

Show the report download.

## 11. Demonstrate autonomous agent behavior

Create a new chat without uploading a dataset.

> Predict a FIFA final between Brazil and France using verified public historical match data. Validate chronologically, return win probabilities, explain the limitations, and provide the historical data and trained model downloads.

This demonstrates automatic data acquisition, provenance, feature engineering, model training, validation, and downloadable artifacts from one request.

## Closing explanation

> ChatGPT and Claude are powerful general-purpose assistants. Data Autopilot is purpose-built for data-science workflows: it keeps dataset context, routes requests through specialized tools, computes results, and creates reusable outputs such as cleaned datasets, charts, forecasts, reports, predictions, and trained pipelines.

## Quick success checklist

- [ ] Dataset uploaded and automatically understood
- [ ] Business insights supported by data
- [ ] Quality problems identified
- [ ] Cleaned CSV downloaded
- [ ] Correlations explained
- [ ] Chart generated
- [ ] Models compared and pipeline saved
- [ ] Saved model tested
- [ ] Forecast created
- [ ] Report downloaded
- [ ] Autonomous football prediction demonstrated

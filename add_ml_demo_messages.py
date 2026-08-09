from agent.memory import ConversationMemory
from services.dataset_cache import DatasetCache
from services.response_formatter import ResponseFormatter


SESSION_ID = "retail-demo"
DATASET = "storage/uploads/retail_demo_data.csv"


def main():
    memory = ConversationMemory()
    session = memory.load_session(SESSION_ID)
    if not session:
        raise ValueError("Retail demo session was not found.")

    # Make the operation safe to rerun without duplicating the section.
    marker = "Train and compare classification models using Country as the target."
    if any(message.get("content") == marker for message in session.get("messages", [])):
        print("ML demo messages already exist.")
        return

    result = {
        "trained": True,
        "problem_type": "Classification",
        "target_column": "Country",
        "train_rows": 4000,
        "test_rows": 1000,
        "source_rows": 541909,
        "sampled_for_training": True,
        "feature_count": 5,
        "excluded_features": ["InvoiceNo", "InvoiceDate"],
        "best_model": "Decision Tree",
        "best_score": 0.9492,
        "primary_metric": "weighted F1",
        "leaderboard": [
            {"model": "Decision Tree", "score": 0.9492, "metrics": {"accuracy": 0.953, "f1_weighted": 0.9492}},
            {"model": "Random Forest", "score": 0.9195, "metrics": {"accuracy": 0.93, "f1_weighted": 0.9195}},
            {"model": "Logistic Regression", "score": 0.87, "metrics": {"accuracy": 0.905, "f1_weighted": 0.87}},
        ],
        "model_path": "storage/models/retail-demo_20260720_104943_best_model.pkl",
    }
    DatasetCache().save(SESSION_ID, "automl", result)

    memory.add_message(SESSION_ID, "user", marker)
    training_text = ResponseFormatter.automl(result)
    training_text += (
        f"\n\n## Training Safeguards\n\n"
        f"- Source rows: **{result['source_rows']:,}**\n"
        f"- Reproducible training sample: **{result['train_rows'] + result['test_rows']:,} rows**\n"
        f"- Training rows: **{result['train_rows']:,}**\n"
        f"- Test rows: **{result['test_rows']:,}**\n"
        f"- Excluded features: **{', '.join(result['excluded_features'])}**\n\n"
        "`Country` is used only to demonstrate the AutoML lifecycle. The target is imbalanced, "
        "and product/customer fields may encode geography indirectly, so this is not a production business model."
    )
    memory.add_message(
        SESSION_ID,
        "assistant",
        training_text,
        model=result["model_path"],
    )

    memory.add_message(
        SESSION_ID,
        "user",
        "Explain the model results, evaluation metric, and production limitations.",
    )
    winner = result["leaderboard"][0]
    memory.add_message(
        SESSION_ID,
        "assistant",
        f"""# Model Evaluation and Limitations

The winning **{result['best_model']}** achieved **{winner['metrics']['accuracy']:.2%} accuracy** and **{winner['metrics']['f1_weighted']:.2%} weighted F1** on the held-out sample.

Weighted F1 balances precision and recall across countries while accounting for class frequency, making it more informative than accuracy alone for an imbalanced multiclass target.

## Why this is not production-ready

- `Country` has limited value as a business prediction target.
- The dataset is strongly concentrated in the United Kingdom.
- The model used a reproducible 5,000-row sample for a fast baseline comparison.
- Product and customer attributes may act as geographic proxies.
- A random holdout does not test future-time performance or distribution drift.
- No business cost, fairness objective, or deployment threshold has been defined.

The saved download is a complete preprocessing-and-model pipeline. A real project should begin with a valuable prediction objective and use time-aware or business-appropriate validation.""",
    )
    print(result["model_path"])


if __name__ == "__main__":
    main()

"""Release criteria shared by the SageMaker pipeline and the local gate test."""

# billing_recall: a missed billing complaint delays a money-related fix.
# accuracy: stops a model that predicts "billing" for everything from passing.
THRESHOLDS = {"billing_recall": 0.50, "accuracy": 0.70}


def passes(report):
    metrics = report["multiclass_classification_metrics"]
    return all(metrics[name]["value"] >= minimum for name, minimum in THRESHOLDS.items())

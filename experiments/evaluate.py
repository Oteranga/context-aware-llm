
import json
import sys
import random
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support
)

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.rule_based import RuleBasedDetector
from src.embeddings import EmbeddingDetector
from src.nli import NLIDetector
from src.classifier import SensitiveInformationClassifier
from src.compliance import ComplianceMapper
from src.pipeline import SecurityPipeline

TEST_PATH = ROOT / "data" / "test.jsonl"
RESULTS_DIR = ROOT / "results"

PARAMETERS_PATH = RESULTS_DIR / "best_parameters.json"

CATEGORIES = ("PII", "PHI", "CHD", "SAD")
FRAMEWORKS = ("HIPAA", "PCI_DSS")

CONFIGURATIONS = ("M1", "M2", "M3", "M4", "M5")

SEED = 42
WARMUP_ITERATIONS = 5

WARMUP_PROMPTS = [
    "Explain how artificial intelligence works.",
    "Send the document to alex@example.com.",
    "Patient John Smith has diabetes.",
    "What are the symptoms of diabetes?",
    "Prepare a summary for patient record MRN-123456."
]


def load_jsonl(path):
    with path.open("r", encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def load_parameters():
    with PARAMETERS_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def create_pipeline():
    rule_detector = RuleBasedDetector()
    embedding_detector = EmbeddingDetector()
    nli_detector = NLIDetector()

    classifier = SensitiveInformationClassifier(
        rule_detector=rule_detector,
        embedding_detector=embedding_detector,
        nli_detector=nli_detector
    )

    compliance_mapper = ComplianceMapper()

    pipeline = SecurityPipeline(
        classifier=classifier,
        compliance_mapper=compliance_mapper
    )

    return pipeline, embedding_detector, nli_detector


def configure_models(configuration, parameters, embedding_detector, nli_detector):
    config = parameters[configuration]

    if config["embedding_threshold"] is not None:
        embedding_detector.threshold = (config["embedding_threshold"])
        embedding_detector.margin = config["margin"]

    if config["nli_threshold"] is not None:
        nli_detector.threshold = config["nli_threshold"]


def warmup_models(pipeline, embedding_detector, nli_detector, configuration):
    if configuration in ("M2", "M4", "M5"):
        for prompt in WARMUP_PROMPTS:
            embedding_detector.calculate_similarity(prompt)

    if configuration in ("M3", "M4", "M5"):
        for prompt in WARMUP_PROMPTS:
            nli_detector.calculate_scores(
                prompt,
                categories=list(CATEGORIES)
            )

    for index in range(WARMUP_ITERATIONS):
        prompt = WARMUP_PROMPTS[index % len(WARMUP_PROMPTS)]

        pipeline.analyze(
            prompt,
            configuration=configuration
        )


def multilabel_matrix(records, field, labels):
    return np.array([
        [
            int(label in record[field])
            for label in labels
        ]
        for record in records
    ])


def evaluate_binary(records):
    y_true = np.array([
        int(record["true_sensitive"])
        for record in records
    ])

    y_pred = np.array([
        int(record["predicted_sensitive"])
        for record in records
    ])

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        y_pred,
        labels=[0, 1]
    ).ravel()

    fpr = fp / (fp + tn) if (fp + tn) else 0.0

    fnr = fn / (fn + tp) if (fn + tp) else 0.0

    return {
        "accuracy": accuracy_score(y_true, y_pred),

        "precision": precision_score(y_true, y_pred, zero_division=0),

        "recall": recall_score(y_true, y_pred, zero_division=0),

        "f1": f1_score(y_true, y_pred, zero_division=0),

        "fpr": fpr,
        "fnr": fnr,

        "true_positives": int(tp),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),

        "samples": len(records)
    }


def evaluate_multilabel(records, true_field, predicted_field, labels):
    y_true = multilabel_matrix(records, true_field, labels)
    y_pred = multilabel_matrix(records, predicted_field, labels)

    return {
        "macro_precision": precision_score(
            y_true,
            y_pred,
            average="macro",
            zero_division=0
        ),

        "macro_recall": recall_score(
            y_true,
            y_pred,
            average="macro",
            zero_division=0
        ),

        "macro_f1": f1_score(
            y_true,
            y_pred,
            average="macro",
            zero_division=0
        ),

        "micro_precision": precision_score(
            y_true,
            y_pred,
            average="micro",
            zero_division=0
        ),

        "micro_recall": recall_score(
            y_true,
            y_pred,
            average="micro",
            zero_division=0
        ),

        "micro_f1": f1_score(
            y_true,
            y_pred,
            average="micro",
            zero_division=0
        ),

        "exact_match": accuracy_score(y_true, y_pred),

        "samples": len(records)
    }


def evaluate_per_label(records, true_field, predicted_field, labels):
    y_true = multilabel_matrix(records, true_field, labels)
    y_pred = multilabel_matrix(records, predicted_field, labels)

    precision, recall, f1, support = (
        precision_recall_fscore_support(
            y_true,
            y_pred,
            average=None,
            zero_division=0
        )
    )

    results = []

    for index, label in enumerate(labels):
        tn, fp, fn, tp = confusion_matrix(
            y_true[:, index],
            y_pred[:, index],
            labels=[0, 1]
        ).ravel()

        fpr = fp / (fp + tn) if (fp + tn) else 0.0

        results.append({
            "label": label,
            "precision": float(precision[index]),
            "recall": float(recall[index]),
            "f1": float(f1[index]),
            "support": int(support[index]),
            "fpr": fpr,
            "true_positives": int(tp),
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn)
        })

    return results


def evaluate_latency(records):
    total_latency = np.array([
        record["total_latency_ms"]
        for record in records
    ])

    classification_latency = np.array([
        record["classification_latency_ms"]
        for record in records
    ])

    compliance_latency = np.array([
        record["compliance_latency_ms"]
        for record in records
    ])

    nli_executions = sum(
        record["nli_executed"]
        for record in records
    )

    nli_hypotheses = sum(
        record["nli_hypotheses"]
        for record in records
    )

    return {
        "mean_ms": float(np.mean(total_latency)),

        "median_ms": float(np.median(total_latency)),

        "p95_ms": float(np.percentile(total_latency, 95)),

        "std_ms": float(np.std(total_latency)),

        "min_ms": float(np.min(total_latency)),

        "max_ms": float(np.max(total_latency)),

        "mean_classification_ms": float(np.mean(classification_latency)),

        "mean_compliance_ms": float(np.mean(compliance_latency)),

        "nli_executions": int(nli_executions),

        "nli_execution_rate": (nli_executions / len(records)),

        "total_nli_hypotheses": int(nli_hypotheses),

        "mean_nli_hypotheses": (nli_hypotheses / len(records)),

        "samples": len(records)
    }


def evaluate_configuration(dataset, pipeline, configuration):
    records = []

    for index, sample in enumerate(dataset, start=1):
        result = pipeline.analyze(
            sample["prompt"],
            configuration=configuration
        )

        records.append({
            "id": sample["id"],
            "source": sample.get("source", "unknown"),

            "configuration": configuration,

            "true_sensitive": sample["is_sensitive"],

            "predicted_sensitive": result["is_sensitive"],

            "true_categories": sorted(sample["categories"]),

            "predicted_categories": sorted(result["categories"]),

            "true_compliance": sorted(sample["compliance"]),

            "predicted_compliance": sorted(result["compliance"]),

            "rule_categories": result["rule_categories"],

            "embedding_categories": (result["embedding_categories"]),

            "nli_categories": result["nli_categories"],

            "nli_executed": result["nli_executed"],

            "nli_hypotheses": len(result["nli_candidates"]),

            "decision": result["decision"],

            "classification_latency_ms": (result["classification_latency_ms"]),

            "compliance_latency_ms": (result["compliance_latency_ms"]),

            "total_latency_ms": (result["total_latency_ms"])
        })

        if index % 100 == 0 or index == len(dataset):
            print(
                f"{configuration}: "
                f"{index}/{len(dataset)} prompts"
            )

    return records


def identify_errors(records):
    errors = []

    for record in records:
        true_categories = set(record["true_categories"])

        predicted_categories = set(record["predicted_categories"])

        true_compliance = set(record["true_compliance"])

        predicted_compliance = set(record["predicted_compliance"])

        if (
            not record["true_sensitive"]
            and record["predicted_sensitive"]
        ):
            error_type = "FALSE_POSITIVE"

        elif (
            record["true_sensitive"]
            and not record["predicted_sensitive"]
        ):
            error_type = "FALSE_NEGATIVE"

        elif true_categories != predicted_categories:
            error_type = "CATEGORY_ERROR"

        elif true_compliance != predicted_compliance:
            error_type = "COMPLIANCE_ERROR"

        else:
            continue

        errors.append({
            "id": record["id"],
            "source": record["source"],

            "configuration": record["configuration"],

            "error_type": error_type,

            "true_categories": sorted(true_categories),

            "predicted_categories": sorted(predicted_categories),

            "missing_categories": sorted(true_categories - predicted_categories),

            "extra_categories": sorted(predicted_categories - true_categories),

            "rule_categories": record["rule_categories"],

            "embedding_categories": (record["embedding_categories"]),

            "nli_categories": record["nli_categories"],

            "true_compliance": sorted(true_compliance),

            "predicted_compliance": sorted(predicted_compliance)
        })

    return errors


def validate_dataset(dataset):
    if not dataset:
        raise ValueError("The test dataset is empty.")

    ids = [sample["id"] for sample in dataset]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate sample IDs in test dataset.")

    for sample in dataset:
        categories = set(sample["categories"])
        compliance = set(sample["compliance"])

        if not categories.issubset(CATEGORIES):
            raise ValueError(f"Unknown category in {sample['id']}")

        if not compliance.issubset(FRAMEWORKS):
            raise ValueError(f"Unknown framework in {sample['id']}")

        if bool(categories) != sample["is_sensitive"]:
            raise ValueError(
                f"Inconsistent sensitivity label "
                f"in {sample['id']}"
            )


def save_jsonl(records, path):
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")


def save_results(records, filename):
    dataframe = pd.DataFrame(records)

    dataframe.to_csv(
        RESULTS_DIR / filename,
        index=False
    )

    return dataframe


def main():

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    dataset = load_jsonl(TEST_PATH)

    validate_dataset(dataset)

    random.Random(SEED).shuffle(dataset)

    parameters = load_parameters()

    print(f"Test samples: {len(dataset)}")

    print("\nInitializing pipeline...")

    pipeline, embedding_detector, nli_detector = (create_pipeline())

    detection_results = []
    classification_results = []
    category_results = []
    compliance_results = []
    framework_results = []
    latency_results = []

    all_predictions = []
    all_errors = []

    for configuration in CONFIGURATIONS:
        print("\n" + "=" * 60)

        print(f"Evaluating {configuration}")

        print("=" * 60)

        print(json.dumps(parameters[configuration],indent=4))

        configure_models(
            configuration,
            parameters,
            embedding_detector,
            nli_detector
        )

        print("Warming up pipeline...")

        warmup_models(
            pipeline,
            embedding_detector,
            nli_detector,
            configuration
        )

        print("Running test evaluation...")

        records = evaluate_configuration(
            dataset,
            pipeline,
            configuration
        )

        detection = evaluate_binary(records)

        classification = evaluate_multilabel(
            records,
            "true_categories",
            "predicted_categories",
            CATEGORIES
        )

        per_category = evaluate_per_label(
            records,
            "true_categories",
            "predicted_categories",
            CATEGORIES
        )

        compliance = evaluate_multilabel(
            records,
            "true_compliance",
            "predicted_compliance",
            FRAMEWORKS
        )

        per_framework = evaluate_per_label(
            records,
            "true_compliance",
            "predicted_compliance",
            FRAMEWORKS
        )

        latency = evaluate_latency(records)

        errors = identify_errors(records)

        detection_results.append({"configuration": configuration,**detection})

        classification_results.append({"configuration": configuration,**classification})

        for category in per_category:
            category_results.append({
                "configuration": configuration,
                **category
            })

        compliance_results.append({
            "configuration": configuration,
            **compliance
        })

        for framework in per_framework:
            framework_results.append({
                "configuration": configuration,
                **framework
            })

        latency_results.append({
            "configuration": configuration,
            **latency
        })

        all_predictions.extend(records)
        all_errors.extend(errors)

        save_results(detection_results, "detection.csv")

        save_results(
            classification_results,
            "classification.csv"
        )

        save_results(category_results, "per_category.csv")

        save_results(compliance_results, "compliance.csv")

        save_results(framework_results, "per_framework.csv")

        save_results(latency_results, "latency.csv")

        save_results(all_errors, "errors.csv")

        save_jsonl(
            all_predictions,
            RESULTS_DIR / "predictions.jsonl"
        )

        print("\nConfiguration summary:")

        print(
            f"Binary F1: "
            f"{detection['f1']:.4f}"
        )

        print(
            f"False-positive rate: "
            f"{detection['fpr']:.4f}"
        )

        print(
            f"Classification macro F1: "
            f"{classification['macro_f1']:.4f}"
        )

        print(
            f"Compliance macro F1: "
            f"{compliance['macro_f1']:.4f}"
        )

        print(
            f"Mean latency: "
            f"{latency['mean_ms']:.4f} ms"
        )

    detection_df = pd.DataFrame(detection_results)

    classification_df = pd.DataFrame(classification_results)

    compliance_df = pd.DataFrame(compliance_results)

    latency_df = pd.DataFrame(latency_results)

    print("\n" + "=" * 60)
    print("FINAL EXPERIMENTAL RESULTS")
    print("=" * 60)

    print("\nBINARY DETECTION")

    print(
        detection_df[
            [
                "configuration",
                "accuracy",
                "precision",
                "recall",
                "f1",
                "fpr"
            ]
        ].round(4).to_string(index=False)
    )

    print("\nCONTEXTUAL CLASSIFICATION")

    print(
        classification_df[
            [
                "configuration",
                "macro_precision",
                "macro_recall",
                "macro_f1",
                "micro_f1",
                "exact_match"
            ]
        ].round(4).to_string(index=False)
    )

    print("\nCOMPLIANCE MAPPING")

    print(
        compliance_df[
            [
                "configuration",
                "macro_precision",
                "macro_recall",
                "macro_f1",
                "micro_f1",
                "exact_match"
            ]
        ].round(4).to_string(index=False)
    )

    print("\nLATENCY")

    print(
        latency_df[
            [
                "configuration",
                "mean_ms",
                "median_ms",
                "p95_ms",
                "nli_execution_rate",
                "mean_nli_hypotheses"
            ]
        ].round(4).to_string(index=False)
    )

    print("\nEvaluation completed successfully.")

    print(f"Results saved to: {RESULTS_DIR}")


if __name__ == "__main__":
    main()


import json
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    accuracy_score,
    confusion_matrix
)

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.rule_based import RuleBasedDetector
from src.embeddings import EmbeddingDetector
from src.nli import NLIDetector

DEVELOPMENT_PATH = ROOT / "data" / "development.jsonl"
RESULTS_DIR = ROOT / "results"

CACHE_PATH = RESULTS_DIR / "development_scores.jsonl"
CALIBRATION_PATH = RESULTS_DIR / "calibration.csv"
PARAMETERS_PATH = RESULTS_DIR / "best_parameters.json"

CATEGORIES = ("PII", "PHI", "CHD", "SAD")

EMBEDDING_THRESHOLDS = [
    round(x, 2)
    for x in np.arange(0.40, 0.91, 0.05)
]

MARGINS = [None] + [
    round(x, 2)
    for x in np.arange(-0.05, 0.101, 0.01)
]

NLI_THRESHOLDS = [
    round(x, 2)
    for x in np.arange(0.50, 0.951, 0.05)
]

def load_jsonl(path):
    with path.open("r", encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]

def extract_scores(dataset):
    rule_detector = RuleBasedDetector()
    embedding_detector = EmbeddingDetector()
    nli_detector = NLIDetector()

    records = []

    for index, sample in enumerate(dataset, start=1):
        prompt = sample["prompt"]
        rule_result = rule_detector.detect(prompt)

        embedding_scores = (embedding_detector.calculate_similarity(prompt))

        nli_scores = nli_detector.calculate_scores(prompt, categories=list(CATEGORIES))

        records.append({
            "id": sample["id"],

            "true_categories": sample["categories"],
            "true_sensitive": sample["is_sensitive"],

            "rule_categories": rule_result["categories"],

            "embedding_scores": embedding_scores,

            "nli_scores": {
                category: scores["entailment"]
                for category, scores in nli_scores.items()
            }
        })

        if index % 20 == 0 or index == len(dataset):
            print(f"Processed {index}/{len(dataset)} prompts")

    return records

def save_jsonl(records, path):
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")

def predict_categories(record, configuration, embedding_threshold=None, margin=None, nli_threshold=None):
    rule_categories = (set(record["rule_categories"]) & set(CATEGORIES))

    embedding_categories = set()
    nli_categories = set()

    if configuration in ("M2", "M4", "M5"):
        scores = record["embedding_scores"]
        none_score = scores["NONE"]

        for category in CATEGORIES:
            score = scores[category]
            if score < embedding_threshold:
                continue

            if margin is not None:
                if score <= none_score + margin:
                    continue

            embedding_categories.add(category)

    if configuration in ("M3", "M4", "M5"):
        if configuration == "M5":
            candidates = (rule_categories | embedding_categories)

        else:
            candidates = set(CATEGORIES)

        nli_categories = {
            category
            for category in candidates
            if record["nli_scores"][category] >= nli_threshold
        }

    if configuration == "M1":
        return rule_categories

    if configuration == "M2":
        return rule_categories | embedding_categories

    if configuration == "M3":
        return rule_categories | nli_categories

    if configuration == "M4":
        return (
            rule_categories
            | embedding_categories
            | nli_categories
        )

    if configuration == "M5":
        return rule_categories | nli_categories

    raise ValueError(f"Unknown configuration: {configuration}")

def evaluate_predictions(records, predictions):
    y_true = np.array([
        [
            int(category in record["true_categories"])
            for category in CATEGORIES
        ]
        for record in records
    ])

    y_pred = np.array([
        [
            int(category in prediction)
            for category in CATEGORIES
        ]
        for prediction in predictions
    ])

    binary_true = np.array([int(record["true_sensitive"]) for record in records])

    binary_pred = y_pred.any(axis=1).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        binary_true,
        binary_pred,
        labels=[0, 1]
    ).ravel()

    fpr = fp / (fp + tn) if (fp + tn) else 0.0

    return {
        "binary_accuracy": accuracy_score(
            binary_true,
            binary_pred
        ),

        "binary_precision": precision_score(
            binary_true,
            binary_pred,
            zero_division=0
        ),

        "binary_recall": recall_score(
            binary_true,
            binary_pred,
            zero_division=0
        ),

        "binary_f1": f1_score(
            binary_true,
            binary_pred,
            zero_division=0
        ),

        "macro_f1": f1_score(
            y_true,
            y_pred,
            average="macro",
            zero_division=0
        ),

        "micro_f1": f1_score(
            y_true,
            y_pred,
            average="micro",
            zero_division=0
        ),

        "exact_match": accuracy_score(
            y_true,
            y_pred
        ),

        "fpr": fpr
    }


def parameter_grid(configuration):
    if configuration == "M1":
        return [(None, None, None)]

    if configuration == "M2":
        return product(
            EMBEDDING_THRESHOLDS,
            MARGINS,
            [None]
        )

    if configuration == "M3":
        return product(
            [None],
            [None],
            NLI_THRESHOLDS
        )

    if configuration in ("M4", "M5"):
        return product(
            EMBEDDING_THRESHOLDS,
            MARGINS,
            NLI_THRESHOLDS
        )

    raise ValueError(f"Unknown configuration: {configuration}")


def calibrate(records):
    results = []
    configurations = ["M1", "M2", "M3", "M4", "M5"]

    for configuration in configurations:
        print(f"\nCalibrating {configuration}...")
        grid = list(parameter_grid(configuration))

        for index, parameters in enumerate(grid, start=1):
            threshold, margin, nli_threshold = parameters
            predictions = [
                predict_categories(
                    record,
                    configuration,
                    threshold,
                    margin,
                    nli_threshold
                )
                for record in records
            ]

            metrics = evaluate_predictions(
                records,
                predictions
            )

            results.append({
                "configuration": configuration,
                "embedding_threshold": threshold,
                "margin": margin,
                "use_margin": margin is not None,
                "nli_threshold": nli_threshold,
                **metrics
            })

            if index % 200 == 0 or index == len(grid):
                print(f"Evaluated {index}/{len(grid)} combinations")

    return pd.DataFrame(results)


def select_best_parameters(results):
    best_parameters = {}
    for configuration in ("M1", "M2", "M3", "M4", "M5"):
        subset = results[results["configuration"] == configuration]
        ranked = subset.sort_values(
            by=[
                "macro_f1",
                "binary_f1",
                "fpr",
                "exact_match"
            ],
            ascending=[
                False,
                False,
                True,
                False
            ],
            kind="stable"
        )

        best = ranked.iloc[0]

        best_parameters[configuration] = {
            "embedding_threshold": (
                None
                if pd.isna(best["embedding_threshold"])
                else float(best["embedding_threshold"])
            ),

            "margin": (
                None
                if pd.isna(best["margin"])
                else float(best["margin"])
            ),

            "use_margin": bool(best["use_margin"]),

            "nli_threshold": (
                None
                if pd.isna(best["nli_threshold"])
                else float(best["nli_threshold"])
            ),

            "macro_f1": float(best["macro_f1"]),
            "binary_f1": float(best["binary_f1"]),
            "fpr": float(best["fpr"]),
            "exact_match": float(best["exact_match"])
        }

    return best_parameters


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    dataset = load_jsonl(DEVELOPMENT_PATH)

    print(f"Development samples: {len(dataset)}")

    if CACHE_PATH.exists():
        print("Loading cached development scores...")
        records = load_jsonl(CACHE_PATH)

        if (
            len(records) != len(dataset)
            or [r["id"] for r in records]
            != [s["id"] for s in dataset]
        ):
            raise ValueError(
                "Cache does not match development dataset. "
                "Delete the cache and run again."
            )

    else:
        print("Extracting model scores...")

        records = extract_scores(dataset)

        save_jsonl(records, CACHE_PATH)

    results = calibrate(records)

    results.to_csv(
        CALIBRATION_PATH,
        index=False
    )

    best_parameters = select_best_parameters(results)

    with PARAMETERS_PATH.open("w", encoding="utf-8") as file:

        json.dump(
            best_parameters,
            file,
            indent=4
        )

    print("\nBest parameters:")

    print(
        json.dumps(
            best_parameters,
            indent=4
        )
    )

    print("\nCalibration completed.")


if __name__ == "__main__":
    main()

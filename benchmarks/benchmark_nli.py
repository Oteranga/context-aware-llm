from datasets import load_dataset
from sentence_transformers import CrossEncoder
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report, confusion_matrix

import torch
import numpy as np
import pandas as pd
import time
import gc

MODELS = [
    "cross-encoder/nli-deberta-v3-xsmall",
    "cross-encoder/nli-deberta-v3-small",
    "cross-encoder/nli-MiniLM2-L6-H768",
    "cross-encoder/nli-distilroberta-base",
    "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
]

DEVICE = "cpu"
BATCH_SIZE = 32
WARMUP_ITERATIONS = 10
LATENCY_SAMPLES = 100
SAMPLES_PER_CLASS = 500
RANDOM_SEED = 13

def load_benchmark_dataset():
    dataset = load_dataset("nyu-mll/multi_nli", split = "validation_mismatched")

    rng = np.random.default_rng(RANDOM_SEED)

    labels = np.array(dataset["label"])
    selected_indices = []

    for label in [0, 1, 2]:
        indices = np.where(labels == label)[0]
        sampled_indices = rng.choice(
            indices,
            size = SAMPLES_PER_CLASS,
            replace = False
        )

        selected_indices.extend(sampled_indices.tolist())

    rng.shuffle(selected_indices)

    dataset = dataset.select(selected_indices)

    return dataset

def get_label_mapping(model, dataset):
    datasets_labels = dataset.features["label"].names

    model_labels = model.model.config.id2label

    mapping = {}

    for model_id, model_label in model_labels.items():
        label = model_label.lower().strip()
        mapping[int(model_id)] = datasets_labels.index(label)

    return mapping

def evaluate_classification(model, dataset):
    pairs = list(zip(dataset["premise"], dataset["hypothesis"]))

    true_labels = np.array(dataset["label"])

    scores = model.predict(
        pairs,
        batch_size = BATCH_SIZE,
        show_progress_bar = True,
        convert_to_numpy = True,
        apply_softmax = True
    )

    predicted_labels = np.argmax(scores, axis = 1)
    mapping = get_label_mapping(model, dataset)
    predicted_labels = np.array([mapping[label] for label in predicted_labels])

    accuracy = accuracy_score(true_labels, predicted_labels)

    precision, recall, f1, _ = (
        precision_recall_fscore_support(
            true_labels,
            predicted_labels,
            average = "macro",
            zero_division = 0
        )
    )

    return {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1)
    }

def evaluate_latency(model, dataset):
    rng = np.random.default_rng(RANDOM_SEED)

    indices = rng.choice(
        len(dataset),
        size = min(LATENCY_SAMPLES, len(dataset)),
        replace = False
    )

    samples = [(dataset[int(i)]["premise"], dataset[int(i)]["hypothesis"]) for i in indices]

    for _ in range(WARMUP_ITERATIONS):
        model.predict(
            [samples[0]],
            batch_size = 1,
            show_progress_bar = False,
            convert_to_numpy = True,
            apply_softmax = True 
        )

    latencies = []

    for pair in samples:
        start = time.perf_counter()
        model.predict(
            [pair],
            batch_size = 1,
            show_progress_bar = False,
            convert_to_numpy = True,
            apply_softmax = True
        )

        end = time.perf_counter()

        latencies.append((end - start) * 1000)

    return {
        "mean_latency": float(np.mean(latencies)),
        "median_latency": float(np.median(latencies)),
        "p95_latency": float(np.percentile(latencies, 95))
    }

def main():
    dataset = load_benchmark_dataset()

    for model_name in MODELS:
        print(f"Evaluating {model_name}")

        model = CrossEncoder(
            model_name,
            device = DEVICE,
            model_kwargs = {
                "dtype": torch.float32
            }
        )

        model.model.eval()

        # print("Labels", model.model.config.id2label)

        # results = evaluate_classification(model, dataset)

        # print(f"Accuracy: {results['accuracy']:.4f}")
        # print(f"Precision: {results['precision']:.4f}")
        # print(f"Recall: {results['recall']:.4f}")
        # print(f"F1-score: {results['f1']:.4f}")

        latency_results = evaluate_latency(model, dataset)

        print("Latency Results")

        print(f"Mean: {latency_results["mean_latency"]:.2f}")
        print(f"Median: {latency_results["median_latency"]:.2f}")
        print(f"P95: {latency_results["p95_latency"]:.2f}")
                
        del model
        gc.collect()

if __name__ == "__main__":
    main()


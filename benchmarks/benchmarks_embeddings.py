from datasets import load_dataset
from sentence_transformers import SentenceTransformer
from scipy.stats import pearsonr, spearmanr

import numpy as np
import pandas as pd
import time
import gc
import torch

MODELS = [
    "sentence-transformers/all-MiniLM-L6-v2",
    "intfloat/e5-small-v2",
    "BAAI/bge-small-en-v1.5",
    "mixedbread-ai/mxbai-embed-xsmall-v1"
]

DEVICE = "cpu"
BATCH_SIZE = 32
WARMUP_INTERATIONS = 10

LATENCY_SAMPLES = 100
RANDOM_SEED = 14

def load_benchmark_dataset():
    dataset = load_dataset("sentence-transformers/stsb", split = "test")

    sentences1 = list(dataset["sentence1"])
    sentences2 = list(dataset["sentence2"])
    scores = np.array(dataset["score"])

    return sentences1, sentences2, scores

def prepare_sentences(model_name, sentences):
    if model_name.startswith("infloat/"):
        return [f"query {sentences}" for sentence in sentences]

    return sentences

def evaluate_similarity(model, model_name, sentences1, sentences2, scores):
    sentences1 = prepare_sentences(model_name, sentences1)
    sentences2 = prepare_sentences(model_name, sentences2)

    embeddings1 = model.encode(
        sentences1,
        batch_size = BATCH_SIZE,
        normalize_embeddings = True,
        convert_to_numpy = True,
        show_progress_bar = True
    )

    embeddings2 = model.encode(
            sentences2,
            batch_size = BATCH_SIZE,
            normalize_embeddings = True,
            convert_to_numpy = True,
            show_progress_bar = True
    )

    similarities = np.sum(embeddings1 * embeddings2, axis = 1)

    pearson = pearsonr(scores, similarities)[0]
    spearman = spearmanr(scores, similarities)[0]

    return {
        "pearson": pearson,
        "spearman": spearman
    }

def evaluate_latency(model, model_name, sentences):
    rng = np.random.default_rng(RANDOM_SEED)

    indices = rng.choice(
        len(sentences),
        size = min(LATENCY_SAMPLES, len(sentences)),
        replace = False
    )

    samples = [sentences[i] for i in indices]
    samples = prepare_sentences(model_name, samples)

    for _ in range(WARMUP_INTERATIONS):
        model.encode(
            samples[0],
            normalize_embeddings = True,
            show_progress_bar = False,
        )

    latencies = []

    for sentence in samples:
        start = time.perf_counter()

        model.encode(
            sentence,
            normalize_embeddings = True,
            convert_to_numpy = True,
            show_progress_bar = False
        )

        end = time.perf_counter()

        latency = (end - start) * 1000
        latencies.append(latency)

    return {
        "mean_latency": float(np.mean(latencies)),
        "median_latency": float(np.median(latencies)),
        "p95_latency": float(np.percentile(latencies, 95))
    }

def main():
    sentences1, sentences2, scores = load_benchmark_dataset()

    for model_name in MODELS:
        print(f"Evaluating {model_name}")

        model = SentenceTransformer(
            model_name,
            device = DEVICE,
            model_kwargs = {"dtype": torch.float32}
        )

        """ results = evaluate_similarity(model, model_name, sentences1, sentences2, scores)

        print(f"Pearson: {results["pearson"]:.4f}")
        print(f"Spearman: {results["spearman"]:.4f}") """

        latency_results = evaluate_latency(model, model_name, sentences1)

        print(f"====Model: {model_name}====")
        print(f"Mean latency: {latency_results["mean_latency"]:.2f}")
        print(f"Median latency: {latency_results["median_latency"]:.2f}")
        print(f"P95 latency: {latency_results["p95_latency"]:.2f}")

        del model
        gc.collect()

if __name__ == "__main__":
    main()
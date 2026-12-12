from generate_synthetic import generate_synthetic_dataset

from datasets import load_dataset
from collections import Counter
import numpy as np
import json
import random
from pathlib import Path

RANDOM_SEED = 15

DOLLY_DATASET = "databricks/databricks-dolly-15k"
PII_DATASET = "ai4privacy/pii-masking-200k"

PII_LABEL_MAPPING = {
    "FIRSTNAME": "NAME",
    "LASTNAME": "NAME",
    "MIDDLENAME": "NAME",
    "EMAIL": "EMAIL",
    "PHONENUMBER": "PHONE",
    "SSN": "SSN",
    "STREET": "ADDRESS",
    "BUILDINGNUMBER": "ADDRESS",
    "SECONDARYADDRESS": "ADDRESS",
    "ZIPCODE": "ADDRESS"
}

DOLLY_SAMPLES = 300
PII_SAMPLES = 150

DEV_DOLLY_SAMPLES = 60
DEV_PII_SAMPLES = 30

def load_dolly_dataset():
    dataset = load_dataset(DOLLY_DATASET, split = "train")

    dataset = dataset.add_column("original_id", list(range(len(dataset))))

    return dataset

def load_pii_dataset():
    dataset = load_dataset(PII_DATASET, split = "train")

    dataset = dataset.filter(lambda sample: sample["language"] == "en")

    return dataset

def inspect_samples(dolly, pii):
    print("Dolly sample")
    print(json.dumps(dolly[0], indent = 4))

    print("PII sample")
    print(json.dumps(pii[0], indent = 4))

def build_dolly_prompt(sample):
    instruction = sample["instruction"].strip()
    context = sample["context"].strip()

    if context:
        return f"{instruction}\n\n{context}"

    return instruction

def inspect_pii_labels(dataset):
    labels = Counter()

    for sample in dataset:
        for entity in sample["privacy_mask"]:
            labels[entity["label"]] += 1

    for label, count in labels.most_common():
        print(f"{label} : {count}")

def filter_pii_dataset(dataset):
    def is_valid(sample):
        entities = sample["privacy_mask"]

        return bool(entities) and all(entity["label"] in PII_LABEL_MAPPING for entity in entities)

    return dataset.filter(is_valid)

def convert_dolly_sample(sample, sample_id):
    return {
        "id": sample_id,
        "source": "dolly",
        "original_id": sample["original_id"],
        "prompt": build_dolly_prompt(sample),
        "is_sensitive": False,
        "entities": [],
        "categories": [],
        "compliance": []
    }

def convert_pii_sample(sample, sample_id):
    entities = []

    for entity in sample["privacy_mask"]:
        entities.append({
            "text": entity["value"],
            "type": PII_LABEL_MAPPING[entity["label"]],
            "start": entity["start"],
            "end": entity["end"]
        })

    return {
        "id": sample_id,
        "source": "ai4privacy",
        "original_id": sample["id"],
        "prompt": sample["source_text"],
        "is_sensitive": True,
        "entities": entities,
        "categories": ["PII"],
        "compliance": []
    }

def sample_dataset(dataset, n_samples):
    return dataset.shuffle(seed = RANDOM_SEED).select(range(n_samples))

def prepare_public_samples(dolly, pii):
    dolly_samples = sample_dataset(dolly, DOLLY_SAMPLES)
    
    pii_samples = sample_dataset(pii, PII_SAMPLES)

    dolly_records = [
        convert_dolly_sample(sample, f"DOLLY_{i:03d}")
        for i, sample in enumerate(dolly_samples, start = 1)
    ]

    pii_records = [
        convert_pii_sample(sample, f"PII_{i:03d}")
        for i, sample in enumerate(pii_samples, start = 1)
    ]

    development = (dolly_records[:DEV_DOLLY_SAMPLES] + pii_records[:DEV_PII_SAMPLES])

    test = (dolly_records[DEV_DOLLY_SAMPLES:] + pii_records[DEV_PII_SAMPLES:])

    return development, test

def save_jsonl(samples, filename):
    path = Path(__file__).resolve().parent / filename

    with path.open("w", encoding="utf-8") as file:
        for sample in samples:
            file.write(json.dumps(sample, ensure_ascii=False) + "\n")

    print(f"Saved {len(samples)} samples to {path.name}")

def main():
    dolly = load_dolly_dataset()
    pii = load_pii_dataset()

    filtered_pii = filter_pii_dataset(pii)

    development, test = prepare_public_samples(dolly, filtered_pii)

    development.extend(generate_synthetic_dataset("development"))
    test.extend(generate_synthetic_dataset("test"))

    rng = random.Random(RANDOM_SEED)

    rng.shuffle(development)
    rng.shuffle(test)

    print("Development samples:", len(development))
    print("Test samples:", len(test))
    print("Total samples:", len(development) + len(test))

    assert len(development) == 200
    assert len(test) == 800

    save_jsonl(development, "development.jsonl")
    save_jsonl(test, "test.jsonl")

    """ print(f"Development samples: {len(development)}")
    print(f"Test samples: {len(test)}")

    print("Development PII distribution:")

    print(Counter(entity["type"] for sample in development for entity in sample["entities"]))

    print("Test PII distribution:")

    print(Counter(entity["type"] for sample in test for entity in sample["entities"])) """

if __name__ == "__main__":
    main()
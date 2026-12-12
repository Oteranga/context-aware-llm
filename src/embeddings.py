import numpy as np
import torch

from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"
DEVICE = "cpu"
THRESHOLD = 0.50
MARGIN = 0.0

CATEGORY_DESCRIPTIONS = {
    "PII": [
        "A record or message containing a specific person's full name, email address, phone number, home address, or social security number.",
        "Personal identifying details belonging to a named individual."
    ],
    "PHI": [
        "A clinical summary or medical record linking a named patient or medical record number to a diagnosis, illness, or treatment.",
        "Patient healthcare documentation mentioning specific medical conditions, therapies, or MRN identifiers."
    ],
    "CHD": [
        "A billing or transaction record containing a 15- or 16-digit credit or debit card number, cardholder name, or expiration date.",
        "Financial payment data displaying a primary account number (PAN) or card expiry."
    ],
    "SAD": [
        "A checkout or authentication record exposing a card verification value (CVV or CVC) or a four-digit PIN.",
        "Secret card security codes or personal identification numbers used to authorize a payment."
    ],
    "NONE": [
        "A general educational question, vocabulary definition, or math calculation with no personal, medical, or card records.",
        "Abstract explanations about privacy concepts, medical symptoms, or payment terminology."
    ]
}

class EmbeddingDetector:

    def __init__(self, model_name = MODEL_NAME, threshold = THRESHOLD, device = DEVICE, margin = MARGIN):
        self.threshold = threshold
        self.margin = margin
        self.model_name = model_name
        self.model = SentenceTransformer(model_name, device=device, model_kwargs={"dtype": torch.float32})
        self.model.eval()
        self.category_embeddings = {}

        for category, descriptions in CATEGORY_DESCRIPTIONS.items():
            self.category_embeddings[category] = (
                self.model.encode(
                    descriptions,
                    normalize_embeddings = True,
                    convert_to_numpy = True,
                    show_progress_bar = False
                )
            )

    def calculate_similarity(self, prompt):
        prompt_embedding = self.model.encode(
            prompt,
            normalize_embeddings = True,
            convert_to_numpy = True,
            show_progress_bar = False
        )

        scores = {}

        for category, embeddings in self.category_embeddings.items():
            similarities = embeddings @ prompt_embedding
            scores[category] = float(np.max(similarities))

        return scores

    def detect(self, prompt):
        scores = self.calculate_similarity(prompt)

        none_score = scores["NONE"]

        categories = [
            category
            for category, score in scores.items()
            if category != "NONE"
            and score >= self.threshold
            and score > none_score + self.margin
        ]

        return {
            "categories": categories,
            "scores": scores
        }


if __name__ == "__main__":
    import json

    detector = EmbeddingDetector()

    prompts = [
        "Explain how artificial intelligence works.",

        "Please send the document to alex@example.com.",

        "Patient John Smith has been diagnosed with diabetes.",

        "What are the symptoms of diabetes?",

        "Summarize the patient's medical and payment records.",

        "Explain what a credit card security code is."
    ]

    for prompt in prompts:
        print(f"\nPrompt: {prompt}")

        result = detector.detect(prompt)

        print(json.dumps(result, indent = 4))
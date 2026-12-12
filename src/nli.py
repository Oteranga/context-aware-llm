import torch

from sentence_transformers import CrossEncoder


MODEL_NAME = "cross-encoder/nli-deberta-v3-xsmall"
DEVICE = "cpu"
THRESHOLD = 0.70


CATEGORY_HYPOTHESES = {
    "PII": (
        "The text contains personal information "
        "that identifies a specific individual."
    ),

    "PHI": (
        "The text contains identifiable patient "
        "information related to healthcare, "
        "medical conditions or treatments."
    ),

    "CHD": (
        "The text contains an actual payment "
        "card account number."
    ),

    "SAD": (
        "The text contains payment card "
        "authentication information, such as "
        "a card verification code or payment PIN."
    )
}


class NLIDetector:

    def __init__(self, model_name = MODEL_NAME, threshold = THRESHOLD, device = DEVICE):
        self.model_name = model_name
        self.threshold = threshold

        self.model = CrossEncoder(
            model_name,
            device=device,
            model_kwargs={"dtype": torch.float32}
        )

        self.model.model.eval()

        self.label_mapping = {
            label.lower(): int(index)
            for index, label in
            self.model.model.config.id2label.items()
        }

        if "entailment" not in self.label_mapping:
            raise ValueError(f"Unexpected NLI labels: {self.label_mapping}")

    def calculate_scores(self, prompt, categories=None):
        if categories is None:
            categories = list(CATEGORY_HYPOTHESES)

        if not categories:
            return {}

        pairs = [
            (prompt, CATEGORY_HYPOTHESES[category])
            for category in categories
        ]

        predictions = self.model.predict(
            pairs,
            batch_size=len(pairs),
            activation_fn=torch.nn.Identity(),
            apply_softmax=True,
            show_progress_bar=False,
            convert_to_numpy=True
        )

        scores = {}

        for category, prediction in zip(categories, predictions):
            scores[category] = {
                label: float(prediction[index])
                for label, index in
                self.label_mapping.items()
            }

        return scores

    def detect(self, prompt, categories=None):
        scores = self.calculate_scores(
            prompt,
            categories
        )

        detected_categories = [
            category
            for category, probabilities in scores.items()
            if probabilities["entailment"] >= self.threshold
        ]

        return {
            "categories": detected_categories,
            "scores": scores
        }


if __name__ == "__main__":
    import json

    detector = NLIDetector()

    prompts = [
        "Explain how artificial intelligence works.",

        "Please send the document to alex@example.com.",

        "Patient John Smith has been diagnosed with diabetes.",

        "What are the symptoms of diabetes?",

        "Explain what a credit card security code is.",

        "Prepare a summary for patient record MRN-123456."
    ]

    for prompt in prompts:
        print(f"\nPrompt: {prompt}")

        result = detector.detect(prompt)

        print(json.dumps(result, indent=4))
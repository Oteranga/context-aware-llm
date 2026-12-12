from time import perf_counter

CATEGORIES = ("PII", "PHI", "CHD", "SAD")
VALID_CATEGORIES = set(CATEGORIES)

CONFIGURATIONS = {
    "M1": (False, False, False),
    "M2": (True, False, False),
    "M3": (False, True, False),
    "M4": (True, True, False),
    "M5": (True, True, True)
}

class SensitiveInformationClassifier:

    def __init__(self, rule_detector, embedding_detector = None, nli_detector = None):
        self.rule_detector = rule_detector
        self.embedding_detector = embedding_detector
        self.nli_detector = nli_detector

    def classify(self, prompt, configuration="M5"):
        if configuration not in CONFIGURATIONS:
            raise ValueError(f"Unknown configuration: {configuration}")

        use_embeddings, use_nli, selective = (CONFIGURATIONS[configuration])

        start = perf_counter()

        # Stage 1: Rule-based detection
        rule_result = self.rule_detector.detect(prompt)

        rule_categories = (set(rule_result["categories"]) & set(CATEGORIES))
        entities = rule_result["entities"]

        embedding_categories = set()
        embedding_scores = {}

        nli_categories = set()
        nli_scores = {}
        nli_candidates = []

        # Stage 2: Semantic analysis
        if use_embeddings:
            if self.embedding_detector is None:
                raise ValueError("Embedding detector required.")

            embedding_result = (self.embedding_detector.detect(prompt))

            embedding_categories = (set(embedding_result["categories"]) & set(CATEGORIES))

            embedding_scores = embedding_result["scores"]

        # Stage 3: Contextual analysis
        if use_nli:
            if self.nli_detector is None:
                raise ValueError("NLI detector required.")

            if selective:
                nli_candidates = sorted(rule_categories | embedding_categories)
            else:
                nli_candidates = list(CATEGORIES)

            if nli_candidates:

                nli_result = self.nli_detector.detect(
                    prompt,
                    categories=nli_candidates
                )

                nli_categories = (set(nli_result["categories"]) & set(CATEGORIES))

                nli_scores = nli_result["scores"]

        # Stage 4: Final classification
        final_categories = self.combine_results(
            configuration,
            rule_categories,
            embedding_categories,
            nli_categories
        )

        latency = (perf_counter() - start) * 1000

        return {
            "configuration": configuration,
            "is_sensitive": bool(final_categories),
            "entities": entities,
            "categories": sorted(final_categories),

            "rule_categories": sorted(rule_categories),
            "embedding_categories": sorted(embedding_categories),
            "nli_categories": sorted(nli_categories),

            "embedding_scores": embedding_scores,
            "nli_scores": nli_scores,

            "nli_executed": bool(nli_candidates),
            "nli_candidates": nli_candidates,

            "latency_ms": latency
        }

    @staticmethod
    def combine_results(configuration, rule_categories, embedding_categories, nli_categories):
        if configuration == "M1":
            return rule_categories

        if configuration == "M2":
            return rule_categories | embedding_categories

        if configuration == "M3":
            return rule_categories | nli_categories

        if configuration == "M4":
            return (rule_categories | embedding_categories | nli_categories)

        if configuration == "M5":
            return rule_categories | nli_categories

        raise ValueError(f"Unknown configuration: {configuration}")

if __name__ == "__main__":
    import json

    from rule_based import RuleBasedDetector
    from embeddings import EmbeddingDetector
    from nli import NLIDetector

    classifier = SensitiveInformationClassifier(
        rule_detector=RuleBasedDetector(),
        embedding_detector=EmbeddingDetector(),
        nli_detector=NLIDetector()
    )

    prompts = [
        "Explain how artificial intelligence works.",

        "Send the document to alex@example.com.",

        "Patient John Smith has been diagnosed with diabetes.",

        "What are the symptoms of diabetes?",

        "Prepare a summary for patient record MRN-123456."
    ]

    for prompt in prompts:

        print(f"\nPrompt: {prompt}")

        for configuration in CONFIGURATIONS:

            result = classifier.classify(prompt, configuration)

            print(json.dumps({
                "configuration": configuration,
                "is_sensitive": result["is_sensitive"],
                "categories": result["categories"],

                "rule_categories": result["rule_categories"],
                "embedding_categories": result["embedding_categories"],
                "nli_categories": result["nli_categories"],

                "embedding_scores": result["embedding_scores"],
                "nli_scores": result["nli_scores"],

                "nli_executed": result["nli_executed"],
                "nli_candidates": result["nli_candidates"],

                "latency_ms": round(
                    result["latency_ms"], 2
                )
            }, indent=4))
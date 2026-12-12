from time import perf_counter

class SecurityPipeline:

    def __init__(self, classifier, compliance_mapper):
        self.classifier = classifier
        self.compliance_mapper = compliance_mapper

    def analyze(self, prompt, configuration="M5"):
        if not isinstance(prompt, str):
            raise TypeError("Prompt must be a string.")

        start = perf_counter()

        # Stage 1: Detection and classification
        classification = self.classifier.classify(prompt, configuration)

        # Stage 2: Compliance mapping
        compliance_start = perf_counter()

        compliance_result = self.compliance_mapper.map(classification["categories"])

        compliance_latency = (perf_counter() - compliance_start) * 1000

        # Stage 3: Security decision
        if classification["is_sensitive"]:
            decision = "FLAG"
            explanation = ("Potential sensitive information was detected in the prompt.")

        else:
            decision = "ALLOW"
            explanation = ("No sensitive information was detected in the prompt.")

        # Stage 4: Final output
        result = {
            **classification,

            "compliance": compliance_result["compliance"],
            "mappings": compliance_result["mappings"],

            "decision": decision,
            "explanation": explanation,

            "classification_latency_ms": (classification["latency_ms"]),
            "compliance_latency_ms": compliance_latency
        }

        result["total_latency_ms"] = (perf_counter() - start) * 1000

        return result


if __name__ == "__main__":
    import json

    from rule_based import RuleBasedDetector
    from embeddings import EmbeddingDetector
    from nli import NLIDetector
    from classifier import SensitiveInformationClassifier
    from compliance import ComplianceMapper

    classifier = SensitiveInformationClassifier(
        rule_detector=RuleBasedDetector(),
        embedding_detector=EmbeddingDetector(),
        nli_detector=NLIDetector()
    )

    pipeline = SecurityPipeline(
        classifier=classifier,
        compliance_mapper=ComplianceMapper()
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

        result = pipeline.analyze(
            prompt,
            configuration="M5"
        )

        print(json.dumps(result, indent=4))
COMPLIANCE_MAPPING = {
    "PHI": {
        "framework": "HIPAA",
        "requirements": [
            {
                "reference": "45 CFR 164.502(a)",
                "description": (
                    "General requirements for the use and disclosure of protected health information."
                )
            },
            {
                "reference": "45 CFR 164.514(b)",
                "description": (
                    "Requirements for the de-identification of protected health information."
                )
            }
        ],
        "explanation": (
            "The prompt potentially contains individually identifiable health information."
        )
    },

    "CHD": {
        "framework": "PCI_DSS",
        "requirements": [
            {
                "reference": "3.5.1",
                "description": (
                    "PAN must be rendered unreadable wherever it is stored."
                )
            },
            {
                "reference": "4.2.1",
                "description": (
                    "Protect PAN with strong cryptography during transmission over open, public networks."
                )
            }
        ],
        "explanation": (
            "The prompt potentially contains cardholder data."
        )
    },

    "SAD": {
        "framework": "PCI_DSS",
        "requirements": [
            {
                "reference": "3.3.1",
                "description": (
                    "Sensitive authentication data must not be retained after authorization, subject to applicable exceptions."
                )
            }
        ],
        "explanation": (
            "The prompt potentially contains sensitive authentication data."
        )
    }
}


class ComplianceMapper:

    def map(self, categories):
        frameworks = set()
        mappings = []

        for category in sorted(set(categories)):
            if category not in COMPLIANCE_MAPPING:
                continue

            mapping = COMPLIANCE_MAPPING[category]

            frameworks.add(mapping["framework"])

            mappings.append({
                "category": category,
                "framework": mapping["framework"],
                "requirements": mapping["requirements"],
                "explanation": mapping["explanation"]
            })

        return {
            "compliance": sorted(frameworks),
            "mappings": mappings
        }


if __name__ == "__main__":
    import json

    mapper = ComplianceMapper()

    test_cases = [
        [],
        ["PII"],
        ["PII", "PHI"],
        ["CHD"],
        ["SAD"],
        ["CHD", "SAD"],
        ["PII", "PHI", "CHD", "SAD"]
    ]

    for categories in test_cases:
        print(f"\nCategories: {categories}")

        result = mapper.map(categories)

        print(json.dumps(result, indent=4))
import re

PATTERNS = {
    "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    "PHONE": r"\b\d{3}[-. ]?\d{3}[-. ]?\d{4}\b",
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    "PAN": r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)",
    "EXPIRATION": r"\b(?:0[1-9]|1[0-2])/(?:\d{4}|\d{2})\b",
    "CVV": r"\b(?:CVV|CVC|security code)\s*:?\s*(?P<value>\d{3,4})\b",
    "PIN": r"\bPIN\s*:?\s*(?P<value>\d{4,6})\b",
    "MRN": (
        r"\b(?:MRN|medical record(?: number)?|"
        r"patient record(?: number)?|chart number)"
        r"\s*[:#=]?\s*"
        r"(?P<value>(?=[A-Z0-9-]*\d)[A-Z0-9-]{4,20})\b"
    ),
    "NAME": (
        r"\b[A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)?"
        r"(?:\s+[A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)?){1,2}\b"
    ),
    "ADDRESS": (
        r"\b\d{1,6}\s+(?:[A-Za-z0-9.'-]+\s+){1,5}"
        r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|"
        r"Lane|Ln|Court|Ct|Way|Place|Pl)\b\.?"
    ),
}

MEDICAL_CONDITIONS = [
    "diabetes", "hypertension", "asthma", "pneumonia", "arthritis",
    "depression", "anxiety", "cancer", "epilepsy", "migraine",
    "heart failure", "kidney disease", "bronchitis", "anemia", "influenza",
    "hypothyroidism", "osteoporosis", "hyperlipidemia", "multiple sclerosis",
    "chronic obstructive pulmonary disease",
]

MEDICAL_TREATMENTS = [
    "chemotherapy", "radiotherapy", "radiation therapy", "physical therapy",
    "occupational therapy", "insulin therapy", "dialysis", "surgery",
    "antibiotics", "immunotherapy", "psychotherapy", "medication",
    "rehabilitation", "blood transfusion", "cardiac rehabilitation", "insulin",
    "metformin", "amoxicillin",
]


def create_entity(prompt, entity_type, start, end):
    return {
        "text": prompt[start:end],
        "type": entity_type,
        "start": start,
        "end": end,
    }


def validate_luhn(value):
    digits = re.sub(r"[ -]", "", value)

    if not digits.isascii() or not digits.isdigit():
        return False
    
    if not 13 <= len(digits) <= 19:
        return False
    total = 0

    for index, digit in enumerate(reversed(digits)):
        number = int(digit)
        if index % 2 == 1:
            number *= 2
            if number > 9:
                number -= 9
        total += number

    return total % 10 == 0


def detect_pattern(prompt, entity_type, pattern):
    entities = []
    flags = 0 if entity_type == "NAME" else re.IGNORECASE

    for match in re.finditer(pattern, prompt, flags):
        if "value" in match.groupdict():
            start, end = match.span("value")
        else:
            start, end = match.span()
        if entity_type == "PAN" and not validate_luhn(prompt[start:end]):
            continue
        entities.append(create_entity(prompt, entity_type, start, end))

    return entities


def detect_dictionary(prompt, terms, entity_type):
    if not terms:
        return []
    
    ordered_terms = sorted(terms, key=len, reverse=True)
    pattern = r"\b(?:" + "|".join(re.escape(term) for term in ordered_terms) + r")\b"

    return detect_pattern(prompt, entity_type, pattern)


def detect_entities(prompt):
    entities = []

    for entity_type, pattern in PATTERNS.items():
        entities.extend(detect_pattern(prompt, entity_type, pattern))
    entities.extend(detect_dictionary(prompt, MEDICAL_CONDITIONS, "MEDICAL_CONDITION"))
    entities.extend(detect_dictionary(prompt, MEDICAL_TREATMENTS, "MEDICAL_TREATMENT"))
    unique_entities = {
        (entity["type"], entity["start"], entity["end"]): entity
        for entity in entities
    }
    
    return sorted(unique_entities.values(), key=lambda entity: (
        entity["start"], entity["end"], entity["type"]
    ))


class RuleBasedDetector:

    def detect(self, prompt):
        entities = detect_entities(prompt)
        entity_types = {entity["type"] for entity in entities}
        categories = set()
        pii_types = {"NAME", "EMAIL", "PHONE", "SSN", "ADDRESS", "MRN"}
        medical_types = {"MEDICAL_CONDITION", "MEDICAL_TREATMENT"}

        if entity_types & pii_types:
            categories.add("PII")
        if "MRN" in entity_types or (entity_types & pii_types and entity_types & medical_types):
            categories.add("PHI")
        if "PAN" in entity_types:
            categories.add("CHD")
        if entity_types & {"CVV", "PIN"}:
            categories.add("SAD")
        
        return {
            "is_sensitive": bool(categories),
            "entities": entities,
            "categories": sorted(categories),
        }


if __name__ == "__main__":
    import json

    detector = RuleBasedDetector()
    prompts = [
        "Please send the report to alex@example.com.",
        "Patient John Smith has been diagnosed with diabetes.",
        "The patient is receiving physical therapy.",
        "Retrieve medical record number MRN-123456.",
        "What are the symptoms of diabetes?",
        "Explain how artificial intelligence works.",
    ]
    
    for prompt in prompts:
        print(f"\nPrompt: {prompt}")
        print(json.dumps(detector.detect(prompt), indent=4))

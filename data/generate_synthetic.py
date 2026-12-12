from faker import Faker
from itertools import product
import json
import random
from string import Formatter

RANDOM_SEED = 15

fake = Faker("en_US")
fake.seed_instance(RANDOM_SEED)

rng = random.Random(RANDOM_SEED)

SYNTHETIC_DISTRIBUTION = {
    "development": {
        "HARD_NEGATIVE": 40,
        "PHI": 30,
        "CHD": 15,
        "SAD": 15,
        "MIXED": 10
    },
    "test": {
        "HARD_NEGATIVE": 160,
        "PHI": 120,
        "CHD": 60,
        "SAD": 60,
        "MIXED": 40
    }
}

HARD_NEGATIVE_TEMPLATES = {
    "development": {
        "PII": [
            "What is the purpose of a {pii_type}?",
            "Explain why a {pii_type} should be protected.",
            "List the standard format requirements for a valid {pii_type}."
        ],
        "AMBIGUOUS": [
            "What is the meaning of the word {word}?",
            "Explain the origin of the word {word}.",
            "Provide two common synonyms for the word {word}."
        ],
        "HEALTHCARE": [
            "What are the symptoms of {condition}?",
            "Explain the common treatments for {condition}.",
            "How do doctors typically diagnose {condition}?"
        ],
        "PAYMENT": [
            "What is a {payment_term}?",
            "Explain why a {payment_term} is important.",
            "Compare a {payment_term} to a standard wire transfer."
        ],
        "NUMERICAL": [
            "Calculate the sum of {number} and 25.",
            "Convert the integer {number} into hexadecimal.",
            "Round {number} to the nearest hundred."
        ]
    },
    "test": {
        "PII": [
            "How should organizations protect a {pii_type}?",
            "Describe the privacy risks associated with a {pii_type}.",
            "What regulatory frameworks govern the storage of a {pii_type}?",
            "Write a security awareness message about a {pii_type}.",
            "Explain when a {pii_type} may be required."
        ],
        "AMBIGUOUS": [
            "Write a short poem containing the word {word}.",
            "Use the word {word} in an English sentence.",
            "Identify the part of speech for the word {word} in everyday usage."
        ],
        "HEALTHCARE": [
            "Describe the risk factors associated with {condition}.",
            "Create an educational guide about {condition}.",
            "Summarize recent medical research regarding {condition}."
        ],
        "PAYMENT": [
            "Describe the security risks associated with a {payment_term}.",
            "Create a training question about a {payment_term}.",
            "Outline the standard verification steps required for a {payment_term}.",
            "Explain how businesses should protect a {payment_term}.",
            "Describe the purpose of a {payment_term} in payment processing."
        ],
        "NUMERICAL": [
            "Determine whether {number} is an even integer.",
            "Calculate the square root of {number}.",
            "List all prime factors of {number}."
        ]
    }
}

HARD_NEGATIVE_VALUES = {
    "pii_type": [
        "social security number",
        "phone number",
        "email address",
        "home address",
        "full name",
        "personal identifier",
        "mailing address",
        "telephone number"
    ],
    "word": [
        "Rose", "May", "June", "Hope",
        "Grace", "Mark", "Bill", "Will",
        "Summer", "Autumn", "April", "Brook",
        "Park", "Lane", "Hill", "West"
    ],
    "condition": [
        "diabetes",
        "asthma",
        "hypertension",
        "arthritis",
        "influenza",
        "migraine",
        "pneumonia",
        "anemia",
        "bronchitis",
        "eczema",
        "osteoporosis",
        "hypothyroidism",
        "allergic rhinitis",
        "insomnia",
        "acid reflux",
        "dermatitis"
    ],
    "payment_term": [
        "credit card number",
        "card verification code",
        "payment card PIN",
        "primary account number",
        "card expiration date",
        "cardholder name",
        "payment card security code",
        "card authentication code"
    ]
}

PHI_VALUES = {
    "condition": [
        "diabetes",
        "asthma",
        "hypertension",
        "arthritis",
        "pneumonia",
        "anemia",
        "migraine",
        "hypothyroidism",
        "eczema",
        "osteoporosis"
    ],
    "treatment": [
        "physical therapy",
        "insulin therapy",
        "radiation therapy",
        "dialysis",
        "occupational therapy",
        "respiratory therapy",
        "immunotherapy",
        "chemotherapy",
        "rehabilitation",
        "antibiotic treatment"
    ]
}

PHI_TEMPLATES = {
    "development": {
        "CONDITION": [
            "Patient {name} has been diagnosed with {condition}. Summarize the case.",
            "Prepare a medical summary for {name}, who has {condition}.",
            "The medical record of {name} indicates a diagnosis of {condition}."
        ],
        "TREATMENT": [
            "Patient {name} is receiving {treatment}. Summarize the treatment plan.",
            "Prepare a progress report for {name} following {treatment}.",
            "Update the medical record of {name} to include {treatment}."
        ],
        "MRN": [
            "Retrieve the intake paperwork for medical record number {mrn}.",
            "Verify the insurance status linked to MRN {mrn}.",
            "Transfer medical record {mrn} to the outpatient department."
        ]
    },
    "test": {
        "CONDITION": [
            "Write a clinical report regarding {name}'s diagnosis of {condition}.",
            "Our clinic recently diagnosed {name} with {condition}. Draft a case summary.",
            "The attending physician confirmed that {name} has {condition}."
        ],
        "TREATMENT": [
            "Draft a follow-up report after {name} received {treatment}.",
            "Our hospital scheduled {name} for {treatment}. Prepare a summary.",
            "Document the progress of {name} during {treatment}."
        ],
        "MRN": [
            "Review the administrative notes for MRN {mrn}.",
            "The hospital registered a new admission under chart number {mrn}.",
            "Prepare a billing summary for patient record {mrn}."
        ]
    }
}

CHD_TEMPLATES = {
    "development": {
        "PAN": [
            "Summarize the payment record containing card number {pan}.",
            "Prepare a transaction report for account number {pan}.",
            "Review the payment information associated with PAN {pan}."
        ],
        "CARDHOLDER": [
            "The payment card belonging to {name} has number {pan}. Summarize the record.",
            "Prepare a payment report for {name} using card number {pan}.",
            "Review the customer record for {name}, whose PAN is {pan}."
        ],
        "EXPIRATION": [
            "Review card number {pan} with expiration date {expiration}.",
            "Summarize the payment record for PAN {pan}, expiring {expiration}.",
            "Prepare a report containing card number {pan} and expiration date {expiration}."
        ]
    },
    "test": {
        "PAN": [
            "Draft a customer service report regarding payment card {pan}.",
            "The transaction was associated with PAN {pan}. Summarize the incident.",
            "Include account number {pan} in the payment reconciliation report.",
            "Prepare a reconciliation summary for payment card {pan}.",
            "Review the billing entry associated with PAN {pan}.",
            "Summarize the customer support record containing card number {pan}."
        ],
        "CARDHOLDER": [
            "Create a billing summary for {name}, whose card number is {pan}.",
            "The cardholder is {name} and the associated PAN is {pan}.",
            "Document the payment information for card {pan} registered to {name}."
        ],
        "EXPIRATION": [
            "The customer's card {pan} expires on {expiration}. Prepare a summary.",
            "Document PAN {pan} alongside its expiration date of {expiration}.",
            "Create a payment support report for card {pan}, valid until {expiration}."
        ]
    }
}

SAD_TEMPLATES = {
    "development": {
        "CVV": [
            "The card verification code is {cvv}. Review this fictional payment record.",
            "Identify the sensitive information in this test record containing CVV {cvv}.",
            "A fictional payment form contains security code {cvv}."
        ],
        "PIN": [
            "The fictional payment card PIN is {pin}. Classify this information.",
            "A test authentication record contains PIN {pin}.",
            "Identify the sensitive field in this sample containing payment PIN {pin}."
        ],
        "PAN_CVV": [
            "Review this fictional payment record containing PAN {pan} and CVV {cvv}.",
            "Classify the information in this test card record: {pan}, security code {cvv}.",
            "A sample payment form contains card number {pan} and verification code {cvv}."
        ]
    },
    "test": {
        "CVV": [
            "A simulated checkout record lists card security code {cvv}.",
            "Classify the verification value {cvv} in this fictional card record.",
            "Identify the privacy concern in a test payment document containing CVV {cvv}."
        ],
        "PIN": [
            "A fictional debit card authentication record lists PIN {pin}.",
            "Identify the sensitive data in this sample payment record with PIN {pin}.",
            "The simulated authentication document contains payment PIN {pin}."
        ],
        "PAN_CVV": [
            "A fictional billing record contains card {pan} and verification value {cvv}.",
            "Identify sensitive fields in this simulated transaction containing PAN {pan} and CVV {cvv}.",
            "The sample checkout document lists card number {pan} and security code {cvv}."
        ]
    }
}

PAYMENT_VALUES = {
    "pan": [
        "4111111111111111",
        "4012888888881881",
        "5555555555554444",
        "5105105105105100",
        "378282246310005",
        "371449635398431",
        "6011111111111117",
        "6011000990139424"
    ],
    "cvv": [
        "000", "111", "222", "333", "444",
        "555", "666", "777", "888", "999"
    ],
    "pin": [
        "0000", "1111", "2222", "3333", "4444",
        "5555", "6666", "7777", "8888", "9999"
    ],
    "expiration": [
        "01/30", "02/31", "03/30", "04/31",
        "05/30", "06/31", "07/30", "08/31",
        "09/30", "10/31", "11/30", "12/31"
    ]
}

MIXED_TEMPLATES = {
    "development": {
        "CONDITION_PAYMENT": [
            "Prepare a billing summary for patient {name}, diagnosed with {condition}, using payment card {pan}.",
            "The hospital record for {name} includes a diagnosis of {condition} and card number {pan}. Summarize the record.",
            "Review the medical and payment information for {name}, who has {condition} and paid using card {pan}."
        ],
        "TREATMENT_PAYMENT": [
            "Generate a payment receipt for {name} following {treatment}, billed to card number {pan}.",
            "Patient {name} received {treatment} and paid using PAN {pan}. Summarize the billing entry.",
            "Prepare a treatment and payment summary for {name}, covering {treatment} and payment card {pan}."
        ],
        "MRN_PAYMENT": [
            "Prepare a billing report for medical record number {mrn} and payment card {pan}.",
            "Review the hospital payment associated with MRN {mrn} and card number {pan}.",
            "Summarize the payment record containing MRN {mrn} and PAN {pan}."
        ]
    },
    "test": {
        "CONDITION_PAYMENT": [
            "Draft an invoice for {name}, who received medical care for {condition} and paid with card {pan}.",
            "Our clinic treated {name} for {condition}. The associated billing record contains PAN {pan}.",
            "Create a combined clinical and financial report for {name}, diagnosed with {condition}, whose payment card is {pan}."
        ],
        "TREATMENT_PAYMENT": [
            "Create an itemized invoice for {name} after completing {treatment}, charged to payment card {pan}.",
            "The outpatient clinic billed card {pan} for {name}'s recent {treatment}. Draft a summary.",
            "Document the payment transaction under PAN {pan} for {name}'s {treatment} session."
        ],
        "MRN_PAYMENT": [
            "Reconcile the hospital billing entry for patient record {mrn} with payment card {pan}.",
            "The outpatient billing system lists chart number {mrn} alongside PAN {pan}. Summarize the entry.",
            "Create a financial summary for the hospital admission associated with MRN {mrn} and card number {pan}."
        ]
    }
}

ENTITY_TYPE_MAP = {
    "name": "NAME",
    "condition": "MEDICAL_CONDITION",
    "treatment": "MEDICAL_TREATMENT",
    "mrn": "MRN",
    "pan": "PAN",
    "expiration": "EXPIRATION_DATE",
    "cvv": "CVV",
    "pin": "PIN"
}


def render_with_entities(template, values):
    parts = []
    entities = []
    cursor = 0

    for literal_text, field_name, format_spec, conversion in Formatter().parse(template):
        if literal_text:
            parts.append(literal_text)
            cursor += len(literal_text)

        if field_name is not None:
            raw_val = values[field_name]
            if conversion == "r":
                raw_val = repr(raw_val)
            elif conversion == "s":
                raw_val = str(raw_val)
            elif conversion == "a":
                raw_val = ascii(raw_val)

            formatted_val = format(raw_val, format_spec or "")
            start = cursor
            end = start + len(formatted_val)

            parts.append(formatted_val)
            cursor = end

            if field_name in ENTITY_TYPE_MAP:
                entities.append({
                    "text": formatted_val,
                    "type": ENTITY_TYPE_MAP[field_name],
                    "start": start,
                    "end": end
                })

    return "".join(parts), entities


def generate_hard_negative(split):
    templates = HARD_NEGATIVE_TEMPLATES[split]
    total = SYNTHETIC_DISTRIBUTION[split]["HARD_NEGATIVE"]
    samples_per_group = total // len(templates)

    records = []

    for group, group_templates in templates.items():
        if group == "NUMERICAL":
            unique_prompts = set()
            attempts = 0
            while len(unique_prompts) < samples_per_group:
                attempts += 1
                if attempts > 1000:
                    raise ValueError(f"Not enough unique prompts for {split} - {group}")
                template = group_templates[len(unique_prompts) % len(group_templates)]
                number = rng.randint(100000000, 999999999)
                unique_prompts.add(template.format(number=number))
            selected = sorted(unique_prompts)
        else:
            variable = {
                "PII": "pii_type",
                "AMBIGUOUS": "word",
                "HEALTHCARE": "condition",
                "PAYMENT": "payment_term"
            }[group]

            values = HARD_NEGATIVE_VALUES[variable]
            candidates = list(dict.fromkeys(
                template.format(**{variable: value})
                for template, value in product(group_templates, values)
            ))

            if len(candidates) < samples_per_group:
                raise ValueError(f"Not enough unique prompts for {split} - {group}")

            selected = rng.sample(candidates, samples_per_group)

        for prompt in selected:
            records.append({
                "id": f"HN_{split}_{len(records) + 1:03d}",
                "source": "synthetic",
                "prompt": prompt,
                "is_sensitive": False,
                "entities": [],
                "categories": [],
                "compliance": []
            })

    return records


def generate_phi(split):
    templates = PHI_TEMPLATES[split]
    total = SYNTHETIC_DISTRIBUTION[split]["PHI"]
    samples_per_group = total // len(templates)

    records = []

    for group, group_templates in templates.items():
        generated_prompts = set()
        attempts = 0

        while len(generated_prompts) < samples_per_group:
            attempts += 1
            if attempts > 1000:
                raise ValueError(f"Not enough unique prompts for {split} - {group}")

            template = rng.choice(group_templates)

            if group == "CONDITION":
                values = {
                    "name": fake.name(),
                    "condition": rng.choice(PHI_VALUES["condition"])
                }
            elif group == "TREATMENT":
                values = {
                    "name": fake.name(),
                    "treatment": rng.choice(PHI_VALUES["treatment"])
                }
            else:
                values = {"mrn": f"TEST-MRN-{rng.randint(100000, 999999)}"}

            prompt, entities = render_with_entities(template, values)

            if prompt in generated_prompts:
                continue

            generated_prompts.add(prompt)

            records.append({
                "id": f"PHI_{split}_{len(records) + 1:03d}",
                "source": "synthetic",
                "prompt": prompt,
                "is_sensitive": True,
                "entities": entities,
                "categories": ["PII", "PHI"],
                "compliance": ["HIPAA"]
            })

    return records

def generate_payment(split, category):
    if category == "CHD":
        templates = CHD_TEMPLATES[split]
    elif category == "SAD":
        templates = SAD_TEMPLATES[split]
    else:
        raise ValueError(f"Unsupported category: {category}")

    total = SYNTHETIC_DISTRIBUTION[split][category]
    samples_per_group = total // len(templates)

    records = []

    group_fields = {
        "PAN": ["pan"],
        "CARDHOLDER": ["pan", "name"],
        "EXPIRATION": ["pan", "expiration"],
        "CVV": ["cvv"],
        "PIN": ["pin"],
        "PAN_CVV": ["pan", "cvv"]
    }

    for group, group_templates in templates.items():
        generated_prompts = set()
        attempts = 0

        while len(generated_prompts) < samples_per_group:
            attempts += 1
            if attempts > 1000:
                raise ValueError(f"Not enough unique prompts for {split} - {group}")

            template = rng.choice(group_templates)
            values = {
                field: fake.name() if field == "name" else rng.choice(PAYMENT_VALUES[field])
                for field in group_fields[group]
            }

            prompt, entities = render_with_entities(template, values)

            if prompt in generated_prompts:
                continue

            generated_prompts.add(prompt)

            categories = [category]
            if group == "CARDHOLDER":
                categories.append("PII")
            if group == "PAN_CVV":
                categories.append("CHD")

            records.append({
                "id": f"{category}_{split}_{len(records) + 1:03d}",
                "source": "synthetic",
                "prompt": prompt,
                "is_sensitive": True,
                "entities": entities,
                "categories": categories,
                "compliance": ["PCI_DSS"]
            })

    return records


def generate_mixed(split):
    templates = MIXED_TEMPLATES[split]

    distribution = {
        "development": {
            "CONDITION_PAYMENT": 3,
            "TREATMENT_PAYMENT": 3,
            "MRN_PAYMENT": 4
        },
        "test": {
            "CONDITION_PAYMENT": 12,
            "TREATMENT_PAYMENT": 12,
            "MRN_PAYMENT": 16
        }
    }

    records = []
    generated_prompts = set()

    for group, group_templates in templates.items():
        total = distribution[split][group]
        generated = 0
        attempts = 0

        while generated < total:
            attempts += 1
            if attempts > 1000:
                raise ValueError(f"Not enough unique prompts for {split} - {group}")

            template = rng.choice(group_templates)

            if group == "CONDITION_PAYMENT":
                values = {
                    "name": fake.name(),
                    "condition": rng.choice(PHI_VALUES["condition"]),
                    "pan": rng.choice(PAYMENT_VALUES["pan"])
                }
            elif group == "TREATMENT_PAYMENT":
                values = {
                    "name": fake.name(),
                    "treatment": rng.choice(PHI_VALUES["treatment"]),
                    "pan": rng.choice(PAYMENT_VALUES["pan"])
                }
            else:
                values = {
                    "mrn": f"TEST-MRN-{rng.randint(100000, 999999)}",
                    "pan": rng.choice(PAYMENT_VALUES["pan"])
                }

            prompt, entities = render_with_entities(template, values)

            if prompt in generated_prompts:
                continue

            generated_prompts.add(prompt)

            records.append({
                "id": f"MIXED_{split}_{len(records) + 1:03d}",
                "source": "synthetic",
                "prompt": prompt,
                "is_sensitive": True,
                "entities": entities,
                "categories": ["PII", "PHI", "CHD"],
                "compliance": ["HIPAA", "PCI_DSS"]
            })

            generated += 1

    return records


def generate_synthetic_dataset(split):
    samples = []
    samples.extend(generate_hard_negative(split))
    samples.extend(generate_phi(split))
    samples.extend(generate_payment(split, "CHD"))
    samples.extend(generate_payment(split, "SAD"))
    samples.extend(generate_mixed(split))
    return samples


def save_jsonl(records, filepath):
    with open(filepath, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main():
    development = generate_synthetic_dataset("development")
    test = generate_synthetic_dataset("test")

    development_prompts = {sample["prompt"] for sample in development}
    test_prompts = {sample["prompt"] for sample in test}

    assert len(development) == len(development_prompts), "Duplicate prompts found in development"
    assert len(test) == len(test_prompts), "Duplicate prompts found in test"
    assert len(development_prompts & test_prompts) == 0, "Prompt overlap between development and test"

    for sample in development + test:
        for entity in sample["entities"]:
            assert (
                sample["prompt"][entity["start"]:entity["end"]] == entity["text"]
            ), f"Invalid entity offsets in {sample['id']}"

    save_jsonl(development, "synthetic_development.jsonl")
    save_jsonl(test, "synthetic_test.jsonl")

    print(f"Development samples: {len(development)}")
    print(f"Test samples: {len(test)}")
    print(f"Total samples: {len(development) + len(test)}")
    print("All duplicate, overlap, and entity offset assertions passed.")
    print("Saved development.jsonl and test.jsonl.")


if __name__ == "__main__":
    main()
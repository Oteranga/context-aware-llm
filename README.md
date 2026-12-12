# Context-Aware Detection and Compliance Mapping of Sensitive Information in LLM Prompts

## Overview

The increasing adoption of Large Language Models (LLMs) introduces privacy and security risks associated with the disclosure of sensitive information through user prompts.

This project proposes a context-aware security mechanism that analyzes user prompts before their submission to external LLM services. The system integrates rule-based detection, sentence embeddings, and Natural Language Inference (NLI) to identify and classify potentially sensitive information and associate it with relevant compliance frameworks.

The project was developed as part of the Security Data Analytics course at Carnegie Mellon University, Heinz College.

## Research Objectives

The project investigates the following research questions:

- **RQ1:** To what extent does contextual analysis improve sensitive-information detection compared with conventional rule-based approaches?
- **RQ2:** What are the individual and combined contributions of sentence embeddings and NLI to sensitive-information classification?
- **RQ3:** How accurately can detected sensitive information be mapped to potentially applicable compliance frameworks?
- **RQ4:** What is the trade-off between detection performance and computational overhead?

## System Architecture

The proposed system consists of five main components:

1. **Rule-Based Detection:** Extracts sensitive entities using regular expressions, dictionary-based matching, and Luhn checksum validation.
2. **Sentence Embeddings:** Evaluates semantic similarity between user prompts and predefined sensitive-information category descriptions.
3. **Natural Language Inference:** Evaluates whether a prompt supports predefined hypotheses associated with sensitive-information categories.
4. **Classification and Fusion:** Combines predictions from the detection components according to the selected experimental configuration.
5. **Compliance Mapping:** Associates predicted categories with potentially relevant HIPAA and PCI DSS requirements.

All components execute locally without requiring external LLM inference APIs.

## Supported Sensitive-Information Categories

| Category | Description |
|---|---|
| PII | Personally Identifiable Information |
| PHI | Protected Health Information |
| CHD | Cardholder Data |
| SAD | Sensitive Authentication Data |

The rule-based component supports 12 entity types:

- Names
- Email addresses
- Phone numbers
- Social Security numbers
- Physical addresses
- Medical record numbers
- Medical conditions
- Medical treatments
- Primary account numbers
- Payment-card expiration dates
- Card verification codes
- Personal identification numbers

The system supports multi-label classification, allowing a single prompt to be associated with multiple sensitive-information categories.

## Technologies and Models

| Component | Technology |
|---|---|
| Programming language | Python |
| Rule-based detection | Python regular expressions and dictionaries |
| Sentence embeddings | BAAI/bge-small-en-v1.5 |
| Natural Language Inference | cross-encoder/nli-deberta-v3-xsmall |
| Model inference | PyTorch, Sentence Transformers |
| Experimental evaluation | Scikit-learn, NumPy, Pandas |
| Synthetic data generation | Faker |
| Compliance mapping | Deterministic dictionary-based mapping |

Both machine learning models are pretrained and used without additional training or fine-tuning.

## Dataset

The experimental dataset consists of 1,000 annotated prompts constructed from publicly available datasets and synthetically generated samples.

### Public Datasets

- [Databricks Dolly 15K](https://huggingface.co/datasets/databricks/databricks-dolly-15k)
- [AI4Privacy PII Masking 200K](https://huggingface.co/datasets/ai4privacy/pii-masking-200k)

### Synthetic Dataset

Additional samples were generated to represent:

- Healthcare-related sensitive information.
- Payment-card information.
- Sensitive authentication information.
- Prompts containing multiple sensitive-information categories.
- Hard-negative prompts discussing sensitive topics without containing sensitive information.

No real patient records or live payment-card credentials were intentionally used in the synthetic dataset.

### Dataset Distribution

| Source | Development | Test | Total |
|---|---:|---:|---:|
| Public datasets | 90 | 360 | 450 |
| Synthetic dataset | 110 | 440 | 550 |
| **Total** | **200** | **800** | **1,000** |

The development dataset was used for hyperparameter calibration, while the test dataset was reserved for final experimental evaluation.

### Model Selection Datasets

The following datasets were used to benchmark candidate pretrained models:

- [Semantic Textual Similarity Benchmark (STS-B)](https://huggingface.co/datasets/sentence-transformers/stsb)
- [Multi-Genre Natural Language Inference (MultiNLI)](https://huggingface.co/datasets/nyu-mll/multi_nli)

These datasets were used for model selection rather than training the proposed system.

## Experimental Configurations

Five configurations were evaluated to investigate the individual and combined contributions of the detection techniques.

| Configuration | Rules | Embeddings | NLI |
|---|:---:|:---:|:---:|
| M1 | Yes | No | No |
| M2 | Yes | Yes | No |
| M3 | Yes | No | Full |
| M4 | Yes | Yes | Full |
| M5 | Yes | Yes | Selective |

M1 represents the rule-based baseline.

M4 evaluates all detection components and combines their predictions.

M5 uses rule-based and embedding predictions to generate candidate hypotheses for selective NLI execution. If no candidate categories are identified, NLI execution is skipped. Rule-based predictions are preserved, while embedding-generated candidates require NLI confirmation.

### Hyperparameter Calibration

A grid search was conducted using the 200 development samples. A total of 3,938 configuration-parameter combinations were evaluated, using macro F1-score as the primary optimization metric.

| Configuration | Embedding Threshold | Relative Margin | NLI Threshold |
|---|---:|---:|---:|
| M1 | N/A | N/A | N/A |
| M2 | 0.70 | 0.08 | N/A |
| M3 | N/A | N/A | 0.95 |
| M4 | 0.70 | 0.08 | 0.95 |
| M5 | 0.60 | 0.05 | 0.90 |

The selected parameters were fixed before evaluating the test dataset.

## Experimental Results

All final experimental results were obtained using the same 800 test prompts.

### Binary Sensitive-Information Detection

All values are expressed as percentages.

| Configuration | Accuracy | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|
| M1 | 83.88 | 79.14 | 92.00 | **85.09** | 24.25 |
| M2 | 82.62 | 76.69 | **93.75** | 84.36 | 28.50 |
| M3 | 83.62 | 78.80 | 92.00 | 84.89 | 24.75 |
| M4 | 82.50 | 76.53 | **93.75** | 84.27 | 28.75 |
| M5 | 83.50 | 78.63 | 92.00 | 84.79 | 25.00 |

### Multi-Label Classification

| Configuration | Macro Precision | Macro Recall | Macro F1 | Micro F1 |
|---|---:|---:|---:|---:|
| M1 | 93.50% | 88.26% | 89.98% | 88.25% |
| M2 | 87.14% | 94.93% | **90.49%** | 88.01% |
| M3 | 93.28% | 88.26% | 89.87% | 88.12% |
| M4 | 86.92% | 94.93% | 90.38% | 87.88% |
| M5 | 93.23% | 88.57% | 90.01% | 88.22% |

### Per-Category F1-Score

| Configuration | PII | PHI | CHD | SAD |
|---|---:|---:|---:|---:|
| M1 | 82.02% | 94.39% | 100.00% | 83.50% |
| M2 | 81.78% | 94.39% | 96.39% | 89.39% |
| M3 | 81.90% | 94.08% | 100.00% | 83.50% |
| M4 | 81.66% | 94.08% | 96.39% | 89.39% |
| M5 | 81.78% | 94.77% | 100.00% | 83.50% |

### Compliance Mapping

| Configuration | HIPAA F1 | PCI DSS F1 | Macro F1 | Exact Match |
|---|---:|---:|---:|---:|
| M1 | 94.39% | 97.44% | 95.91% | 96.88% |
| M2 | 94.39% | 94.64% | 94.52% | 95.62% |
| M3 | 94.08% | 97.44% | 95.76% | 96.75% |
| M4 | 94.08% | 94.64% | 94.36% | 95.50% |
| M5 | 94.77% | 97.44% | **96.10%** | **97.00%** |

### Computational Latency

| Configuration | Mean (ms) | Median (ms) | P95 (ms) | NLI Execution Rate |
|---|---:|---:|---:|---:|
| M1 | 0.07 | 0.05 | 0.26 | 0.00% |
| M2 | 17.55 | 15.38 | 28.32 | 0.00% |
| M3 | 74.19 | 60.00 | 164.11 | 100.00% |
| M4 | 93.92 | 76.52 | 203.78 | 100.00% |
| M5 | 46.78 | 47.89 | 92.64 | 65.25% |

### Key Findings

- Rule-based detection achieved the highest binary detection F1-score of 85.09%.
- Sentence embeddings improved SAD recall from 71.67% to 98.33%.
- M2 achieved the highest multi-label macro F1-score of 90.49%.
- M5 achieved the highest compliance mapping macro F1-score of 96.10%.
- Selective NLI execution reduced mean processing latency by 50.20% compared with full hybrid execution.
- M5 reduced the number of evaluated premise-hypothesis pairs by 73.56% compared with M4.
- The hybrid configurations did not universally outperform the rule-based baseline, demonstrating that the effectiveness of contextual analysis depends on the sensitive-information category.

## Compliance Frameworks

The system currently supports mapping to:

- [HIPAA Privacy Rule](https://www.hhs.gov/hipaa/for-professionals/privacy/index.html)
- [PCI DSS v4.0.1](https://www.pcisecuritystandards.org/document_library/)

| Sensitive-Information Category | Potentially Relevant Framework |
|---|---|
| PII | No direct mapping within the current scope |
| PHI | HIPAA |
| CHD | PCI DSS |
| SAD | PCI DSS |

The system identifies potentially relevant requirements and generates an ALLOW or FLAG recommendation.

Compliance mapping does not constitute legal advice, regulatory compliance verification, or a determination that a specific requirement has been violated.

## Repository Structure

```text
context-aware-llm/
├── benchmarks/
│   ├── benchmarks_embeddings.py
│   └── benchmark_nli.py
├── data/
│   ├── prepare_dataset.py
│   ├── generate_synthetic.py
│   ├── development.jsonl
│   └── test.jsonl
├── experiments/
│   ├── calibrate.py
│   └── evaluate.py
├── results/
│   ├── best_parameters.json
│   ├── calibration.csv
│   ├── classification.csv
│   ├── compliance.csv
│   ├── detection.csv
│   ├── development_scores.jsonl
│   ├── errors.csv
│   ├── latency.csv
│   ├── per_category.csv
│   ├── per_framework.csv
│   └── predictions.jsonl
├── src/
│   ├── __init__.py
│   ├── classifier.py
│   ├── compliance.py
│   ├── embeddings.py
│   ├── nli.py
│   ├── pipeline.py
│   └── rule_based.py
├── .gitignore
├── README.md
└── requirements.txt
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Oteranga/context-aware-llm.git
cd context-aware-llm
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

Activate the environment on macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

An internet connection is required for the initial download of the pretrained models and any public datasets that are not already available locally.

## Reproducing the Experiments

Execute the following commands from the repository root.

### Hyperparameter Calibration

Ensure that the development dataset is available in the `data/` directory.

```bash
python experiments/calibrate.py
```

The calibration process evaluates the candidate hyperparameters and exports the selected parameters to:

```text
results/best_parameters.json
```

### Final Experimental Evaluation

Ensure that the test dataset and calibrated parameters are available.

```bash
python experiments/evaluate.py
```

The evaluation generates binary detection, multi-label classification, compliance mapping, and computational latency results in the `results/` directory.

Detailed predictions and classification errors are also exported to support further analysis.

Use only synthetic or appropriately sanitized prompts when generating experimental outputs.

## Experimental Environment

The experiments were conducted using the following environment:

| Parameter | Specification |
|---|---|
| Device | MacBook Air |
| Processor | Apple M1 |
| Memory | 8 GB unified memory |
| Python version | 3.14.7 |
| Inference device | CPU |
| Numerical precision | FP32 |

Reported latency includes local detection, classification, compliance mapping, and security recommendation generation. Model initialization, network transmission, and external LLM response times are excluded.

## Limitations

- The experimental dataset is partially synthetic and may not fully represent real-world LLM interactions.
- The rule-based detector relies on predefined patterns and dictionaries.
- The current implementation primarily supports English-language prompts and US-oriented personal identifiers.
- Semantic similarity does not necessarily establish the presence of sensitive information.
- Selective NLI cannot recover categories that were not proposed by the preceding detection components.
- The configurations were independently calibrated, limiting the ability to isolate individual component contributions.
- Statistical significance tests were not conducted.
- Compliance mapping is deterministic and limited to selected HIPAA and PCI DSS requirements.
- Requirement-level mapping accuracy was not independently evaluated.
- Computational latency was measured in a single hardware environment.
- The prototype generates security recommendations but does not automatically intercept or block external LLM requests.

## Future Work

Potential research directions include:

- Category-specific classification and fusion strategies.
- Improved contextual validation of rule-based predictions.
- Reduction of false-positive rates.
- Evaluation using larger and more diverse real-world datasets.
- Multilingual sensitive-information detection.
- Expansion to additional regulatory frameworks, including GDPR and CCPA.
- Independent evaluation of requirement-level compliance mapping.
- Integration with enterprise Data Loss Prevention (DLP) mechanisms.
- Evaluation of end-to-end latency and user experience in real-world LLM applications.

## References and Resources

- [Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://aclanthology.org/D19-1410/)
- [A Broad-Coverage Challenge Corpus for Sentence Understanding through Inference](https://aclanthology.org/N18-1101/)
- [Benchmarking Zero-shot Text Classification](https://aclanthology.org/D19-1404/)
- [DeBERTaV3](https://arxiv.org/abs/2111.09543)
- [BGE-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5)
- [NLI-DeBERTa-V3-XSmall](https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall)
- [Sentence Transformers](https://www.sbert.net/)
- [Microsoft Presidio](https://microsoft.github.io/presidio/)
- [OWASP GenAI Security Project](https://genai.owasp.org/)
- [HIPAA Privacy Rule](https://www.hhs.gov/hipaa/for-professionals/privacy/index.html)
- [PCI Security Standards Council](https://www.pcisecuritystandards.org/)

## Author

**Alejandro Otero**

Master of Science in Information Security Policy and Management (MSISPM)  
Heinz College, Carnegie Mellon University
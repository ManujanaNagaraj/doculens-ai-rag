# Evaluation

DocuLens uses this directory for reusable RAG evaluation assets, experiment
datasets, generated reports, and lightweight entrypoint scripts.

## Contents

- `datasets/`: JSON or CSV benchmark sets with question, ground truth, contexts, generated answer, and metadata.
- `reports/`: JSON, CSV, and Markdown outputs from evaluation runs.
- `scripts/`: Thin wrappers around the root evaluation CLI.
- `metrics/`: Central metric and threshold configuration for RAGAS experiments.

## Supported Metrics

- Faithfulness
- Context Precision
- Context Recall
- Answer Relevancy

## Example

```bash
python evaluate.py --dataset evaluation/datasets/sample.json --output evaluation/reports/
```

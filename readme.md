# Multi-Modal Evidence Review System

## Setup & Execution Instructions

To set up and run this project locally, execute the following commands in your terminal:

**1. Initialize Environment**
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows, use: .venv\Scripts\activate

```

**2. Install Dependencies**

```bash
pip install pandas pillow python-dotenv google-generativeai

```

**3. Configure Environment Variables**
Create a `.env` file in the root directory of the project and add your API key:

```text
GEMINI_API_KEY=your_actual_api_key_here

```

**4. Run the Pipeline**
Execute the main data processing script to evaluate claims and generate `output.csv`:

```bash
python code/main.py

```

**5. Run the Evaluation Harness**
Execute the evaluation script to calculate metrics and generate `evaluation_report.md`:

```bash
python code/evaluation/main.py

```

---

## System Overview

This project implements a comprehensive, multi-modal evidence review pipeline designed to automatically verify visual damage claims. Given a user's claim conversation, their historical risk profile, and sets of submitted images, I designed this system to act as an AI-powered claims reviewer. It processes the visual evidence, cross-references it with historical data, and exports a fully populated structured output adhering to a strict 14-column schema.

## Architecture & Data Flow

The data processing pipeline is orchestrated through my main driver script (`code/main.py`). The end-to-end data flow operates as follows:

1. **Ingestion**: I load the primary claims dataset (`dataset/claims.csv`) and the user risk history (`dataset/user_history.csv`) into pandas DataFrames.
2. **Path Resolution & Formatting**: For each claim, I parse the semicolon-separated image paths and prepend the necessary `dataset/` directory structure to ensure the physical images can be successfully loaded from disk.
3. **History Lookup**: I perform a lookup against the user history data based on `user_id` to extract their `past_claim_count` and any existing `history_flags`.
4. **VLM Evaluation**: The formatted image paths, claim details, and historical summaries are passed to my VLM evaluator module (`code/vlm_evaluator.py`).
5. **Deterministic Risk Filtering**: After retrieving the probabilistic predictions from the VLM, the pipeline applies hardcoded deterministic rules based on the user's history profile.
6. **Export**: Finally, the system aggregates the original claim data with the enriched VLM outputs into the strict required schema and exports the final rows to `output.csv`.

## The VLM Engine & API Fallback

The core intelligence of the system resides in `code/vlm_evaluator.py`, powered by the Google Gemini API (specifically `gemini-1.5-pro`). I used the `PIL` library to load the physical images and constructed a strict system prompt instructing the model to act as an expert claims reviewer. The VLM is instructed to return a raw, markdown-free JSON object containing precise output fields.

To ensure extreme robustness during local development, CI/CD execution, or unexpected API outages, I implemented a **Crucial Fallback** mechanism. The entire API call is wrapped in a `try/except` block. If the API key is missing, invalid, or the service is temporarily unavailable, the exception is caught and the evaluator safely returns a hardcoded, mocked JSON dictionary. This mocked response provides valid dummy values for all requested keys, ensuring the data pipeline and downstream evaluation loops never break.

## Deterministic Risk Engine

While VLMs are incredibly powerful at processing visual evidence, high-risk user profiles require strict, non-probabilistic compliance. In the processing loop, I implemented a programmatic risk filter to merge probabilistic AI outputs with hard business rules.

Specifically, the engine inspects the user's history profile. If a user has a `past_claim_count` greater than 3, OR if their `history_flags` indicate prior risks (anything other than 'none' or NaN), they are deterministically flagged. My pipeline dynamically updates the VLM's generated `risk_flags` output: if it was previously `none`, I replace it with `user_history_risk`; if other flags (like `blurry_image`) were already present, I append `;user_history_risk` to the string. This guarantees that risky users are always flagged for manual review, acting as a failsafe against the VLM's assessment.

## Evaluation Pipeline

To accurately measure system performance without relying on external graders, I built a standalone evaluation pipeline (`code/evaluation/main.py`). This script runs locally against the development predictions on `dataset/sample_claims.csv`.

The evaluator reads both the generated `output.csv` and the ground truth labels. It computes the percentage accuracy for three critical metrics: `claim_status`, `issue_type`, and `severity`. Furthermore, it calculates key operational metrics—including the total number of model calls and total images processed—and simulates an estimated token cost. These metrics are dynamically compiled and written to a markdown report (`code/evaluation/evaluation_report.md`), providing instant feedback on both model accuracy and operational efficiency.

## Future Improvements

If scaling this system for a production environment, I would prioritize the following architectural upgrades:

* **Asynchronous Processing:** Utilizing `asyncio` to batch VLM API calls concurrently, drastically reducing the overall pipeline latency for massive CSV datasets.
* **Image Caching Layer:** Implementing a hashing mechanism (e.g., SHA-256) for incoming images to prevent redundant VLM API calls for duplicate uploads, optimizing operational costs.
* **Confidence Thresholding:** Adjusting the VLM prompt to return a confidence score alongside its prediction, triggering a human-in-the-loop manual review queue for any outputs falling below a 90% confidence threshold.

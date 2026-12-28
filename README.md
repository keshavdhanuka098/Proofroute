# ProofRoute
### Evidence-Aware AI for Claim Verification, Source Analysis & Research Reliability

<p align="center">
  **Verify claims. Trace evidence. Understand uncertainty.**
</p>

ProofRoute is an evidence-aware AI research platform designed to analyze claims, retrieve supporting information, identify contradictions, and present transparent evidence trails.

Instead of producing answers without context, ProofRoute focuses on **where information comes from, how strongly the evidence supports a claim, and where uncertainty remains.**

---

## Overview

Information available online is often fragmented, contradictory, outdated, or insufficiently supported. Traditional AI systems can generate convincing responses without making the reliability of their underlying evidence clear.

ProofRoute addresses this problem through an evidence-oriented verification workflow that combines claim analysis, research retrieval, evidence assessment, and structured reporting.

The platform aims to make AI-assisted research more transparent, traceable, and accountable.

## Key Capabilities

| Capability | Description |
|---|---|
| Claim Analysis | Breaks submitted information into claims that can be investigated. |
| Evidence Retrieval | Collects relevant information from available research sources. |
| Source Traceability | Maintains references and source information for retrieved evidence. |
| Contradiction Analysis | Examines conflicting evidence and competing claims. |
| Evidence Assessment | Evaluates how retrieved evidence relates to the original claim. |
| Uncertainty Awareness | Avoids treating incomplete evidence as definitive verification. |
| Evaluation Framework | Provides datasets, annotation workflows, and validation scripts for systematic testing. |

## How It Works

ProofRoute follows a structured research and verification pipeline.

1. **Claim Input** – The user submits a statement or research question.
2. **Claim Processing** – The system identifies the claim and prepares it for investigation.
3. **Evidence Collection** – Relevant sources and supporting information are retrieved.
4. **Evidence Analysis** – Retrieved information is examined for relevance, support, and contradiction.
5. **Verification Assessment** – The system produces an evidence-based assessment.
6. **Transparent Reporting** – Results are presented with supporting references and uncertainty information.

## System Architecture

```text
             USER INPUT
                 |
                 v
          CLAIM PROCESSING
                 |
                 v
          RESEARCH PIPELINE
                 |
                 v
          EVIDENCE COLLECTION
                 |
                 v
          EVIDENCE ANALYSIS
                 |
          +------+------+
          |             |
          v             v
      SUPPORTING    CONTRADICTING
       EVIDENCE       EVIDENCE
          |             |
          +------+------+
                 |
                 v
        VERIFICATION ENGINE
                 |
                 v
       UNCERTAINTY ASSESSMENT
                 |
                 v
         STRUCTURED REPORT
```

## Evaluation Framework

A major component of ProofRoute is its dedicated evaluation infrastructure.

The evaluation module is designed to support systematic testing of evidence analysis and contradiction handling.

### Evaluation Components

- **Evidence Dataset:** Structured cases for evaluating evidence-related behaviour.
- **Contradiction Dataset:** Cases designed to examine conflicting information.
- **Annotation Workflow:** Human-readable annotation guidelines and pending label files.
- **Source Registry:** Records source information and dataset provenance.
- **Collection Scripts:** Tools for collecting and preparing evaluation material.
- **Validation Scripts:** Checks dataset structure and consistency.
- **Evaluation Reports:** Machine-readable summaries of collection and validation activities.

The evaluation infrastructure is intended to support reproducibility and facilitate future improvements.

## Technology Stack

### Frontend
- React
- TypeScript
- Vite
- Tailwind CSS

### Backend
- Python
- FastAPI
- REST API architecture

### Research & Evaluation
- Python-based research pipeline
- Structured JSON and JSONL datasets
- Evidence and contradiction annotation workflows
- Automated dataset validation

## Project Structure

```text
ProofRoute/
│
├── backend/
│   ├── app.py
│   ├── ml.py
│   ├── research.py
│   ├── requirements.txt
│   ├── test_app.py
│   ├── test_pipeline.py
│   ├── test_research.py
│   │
│   └── evaluation/
│       ├── annotations/
│       ├── datasets/
│       ├── reports/
│       ├── scripts/
│       ├── sources/
│       └── README.md
│
├── frontend/
│   ├── src/
│   ├── tests/
│   ├── package.json
│   └── vite.config.ts
│
├── shared/
│   ├── models.json
│   └── parity.json
│
├── RESEARCH.md
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/keshavdhanuka098/Proofroute.git
cd Proofroute
```

### 2. Set Up the Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment.

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend:

```bash
uvicorn app:app --reload
```

### 3. Set Up the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local development URL displayed by Vite.

*Note: Configure the frontend API endpoint according to the backend configuration before using integrated functionality.*

## Running Tests

From the backend directory:

```bash
pytest -v
```

The test suite covers the available application, research, and pipeline tests.

## Research and Documentation

For additional information about the project's research direction, methodology, and technical considerations, see:

- `RESEARCH.md` – Research documentation.
- `backend/evaluation/README.md` – Evaluation framework documentation.
- `backend/evaluation/annotations/ANNOTATION_GUIDE.md` – Annotation guidelines.

## Limitations & Responsible Use

ProofRoute is an AI-assisted research and evidence analysis system, not an authoritative fact-checking authority.

- Retrieved sources may contain errors or incomplete information.
- Evidence relevance does not automatically establish factual correctness.
- Conflicting information may require human interpretation.
- Uncertainty assessments should not be interpreted as guaranteed probabilities of truth.
- Human review remains important for consequential decisions.

Evaluation datasets and reports should be interpreted according to their actual collection, annotation, and validation status. Pending annotations must not be represented as completed human validation.

## Future Scope

Potential research and development directions include:

- Larger and more diverse evidence evaluation datasets.
- Improved contradiction detection.
- Stronger source credibility assessment.
- Multilingual claim verification.
- Better uncertainty calibration.
- Expanded human evaluation and benchmarking.
- Reproducible comparisons across research configurations.

## Contributing

Contributions, suggestions, and research discussions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Implement and test your changes.
4. Submit a pull request with a clear explanation.

## License

MIT License

---
 git add README.md
 git commit -m "Improve project documentation"
 git push origin main

<p align="center">
  **ProofRoute — Making AI-assisted research more transparent, traceable, and evidence-aware.**
</p>

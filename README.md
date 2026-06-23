---
title: Satellite Imagery Change Detection Agent
emoji: 🛰️
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 5.9.1
app_file: app.py
pinned: false
license: mit
short_description: AI satellite imagery analysis and change detection
python_version: "3.10"
---

# 🛰️ Satellite Imagery Change Detection Agent

> 🔗 **[Live n8n Workflow](https://aravind5.app.n8n.cloud/workflow/nAteoVvkLIsEjugz)**

An n8n-powered geospatial intelligence agent that fetches daily Planet Labs satellite imagery over monitored target sites, detects significant changes using NDVI and structural metrics, and delivers AI-generated GEOINT reports to analysts via Slack and email — fully automated, zero manual review for routine scans.

## What It Does

The agent runs daily and automatically:

1. **Fetches latest satellite imagery** — queries Planet Labs API for new scenes over target coordinates
2. **Compares against baseline** — calculates NDVI delta, building footprint change, vehicle count delta, land clearing hectares
3. **Scores change significance** — weighted composite change score against configurable threshold
4. **Classifies change type** — CONSTRUCTION, DEFORESTATION, MILITARY_BUILDUP, AGRICULTURAL, INDUSTRIAL
5. **Generates AI intel report** — GPT-4o-mini produces executive summary, key findings, and recommended actions
6. **Posts Slack alert** — #geoint-alerts with classified change summary and confidence level
7. **Emails full report** — analyst distribution list receives the complete intelligence document

## n8n Workflow Architecture

```mermaid
flowchart TD
    A[Schedule Trigger\nDaily] --> B[Fetch Planet Labs Imagery\nHTTP Request]
    B --> C[Detect Imagery Changes\nNDVI + Structural Analysis]
    C --> D{Significant Change\nDetected?}
    D -->|YES| E[Generate Intel Report\nGPT-4o-mini]
    E --> F[Extract Report Data\nSet Node]
    F --> G[Post Slack Alert\n#geoint-alerts]
    G --> H[Email Intelligence Report\nGmail - Analysts Team]
    D -->|NO| I[Log No Change\nChange Score + Timestamp]
```

## Setup Instructions

### 1. Clone or fork this Space

```bash
git clone https://huggingface.co/spaces/Darkweb007/satellite-imagery-agent
cd satellite-imagery-agent
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Secrets

In your Hugging Face Space settings, add the following secret:

| Secret Name | Description | Required |
|---|---|---|
| `OPENAI_API_KEY` | OpenAI API key for GPT-4o-mini | Yes (for Tab 2) |

Navigate to: **Space Settings → Variables and Secrets → New Secret**

### 4. Run locally

```bash
python app.py
```

### 5. Deploy to HF Spaces

Push to your Space repository — it will build and deploy automatically.

## n8n Integration

To connect this UI to a real n8n workflow:

1. Open the live n8n workflow linked above
2. Set your Planet Labs API key in the HTTP Request node Authorization header
3. Configure target site coordinates (bounding box polygon) in the request body
4. Set your baseline imagery metadata storage URL for change comparisons
5. Add Gmail OAuth2 and Slack OAuth2 credentials
6. Activate the workflow — it runs daily automatically

## Supported Systems

| System | Action |
|---|---|
| Planet Labs API | Daily satellite scene retrieval over target coordinates |
| Sentinel Hub | Alternative imagery source (configurable) |
| Gmail | Full GEOINT report to analyst distribution list |
| Slack | Concise change alert to #geoint-alerts channel |
| OpenAI GPT-4o-mini | Intel report generation and change classification |

## Change Detection Metrics

| Metric | Threshold |
|---|---|
| NDVI Delta | > 0.08 vegetation index change |
| Building Footprint | > 5,000 sqm new construction |
| Vehicle Count | > 15 vehicle delta |
| Land Clearing | > 1 hectare deforested |
| Composite Score | > 8.0 weighted combination |

## License

MIT

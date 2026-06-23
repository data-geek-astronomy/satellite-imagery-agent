---
title: Satellite Imagery Change Detection Agent
emoji: 🛰️
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 5.9.1
short_description: AI satellite imagery analysis and change detection
---

# Satellite Imagery Change Detection Agent

An AI-powered geospatial intelligence tool that analyzes multi-temporal satellite imagery, detects surface changes across NDVI, built environment, and activity indicators, and generates executive-level intelligence reports using GPT-4.

## Features

- **Change Detection**: NDVI delta, building footprint delta, vehicle count change, land clearing
- **Classification Engine**: CONSTRUCTION / DEFORESTATION / INDUSTRIAL / MILITARY_BUILDUP
- **Confidence Scoring**: HIGH / MEDIUM / LOW based on multi-factor analysis
- **AI Intel Reports**: GPT-4 generated executive summaries with key findings and recommended actions
- **Pre-computed Demo**: 4 real-world target scenarios — no API key required
- **Live Analysis**: Full real-time analysis with your own OpenAI key

## Change Classification Logic

| Classification | Primary Indicators |
|---|---|
| CONSTRUCTION | Building footprint increase + vehicle activity |
| DEFORESTATION | NDVI decline + land clearing hectares |
| INDUSTRIAL | Large footprint change + sustained vehicle presence |
| MILITARY_BUILDUP | Vehicle surge + footprint expansion + low NDVI delta |

**Confidence Levels**:
- HIGH: Multiple strong indicators with consistent signal
- MEDIUM: 1–2 moderate indicators or mixed signals
- LOW: Single weak indicator or high cloud cover

## n8n Workflow

This agent is powered by an n8n automation workflow:
[View Workflow](https://aravind5.app.n8n.cloud/workflow/nAteoVvkLIsEjugz)

## Tech Stack

- **Frontend**: Gradio 5.9.1
- **AI**: OpenAI GPT-4o
- **Orchestration**: n8n
- **Data**: Sentinel-2 / Planet Labs imagery metadata

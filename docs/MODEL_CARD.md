# Model Card — WorkMesh AI Assistant

## Overview
WorkMesh is a team collaboration and work-tracking platform with an AI knowledge assistant.

## Intended Use
Assist users in finding relevant project knowledge and understanding work-related information.

## Technology
- Backend: Python, FastAPI
- Frontend: React, TypeScript, Vite
- Database: PostgreSQL
- AI/RAG components: Refer to the implemented backend modules and configuration.

## Human Oversight
The assistant provides informational support. Users review responses and retain control over decisions and actions.

## Risks
- Incorrect or ungrounded answers
- Prompt injection
- Unauthorized cross-project information exposure
- Sensitive information disclosure
- Model-provider outages, latency, and cost

## Limitations
The assistant may produce incorrect answers. It should not be treated as an authoritative source without verification.

## Evaluation
Backend tests, frontend build/type checks, and manual workflow testing have been performed. Further live AI quality, security, and pilot evaluation is required.

## Deployment Status
Local development and CI validated. Full Docker runtime and production deployment are not yet confirmed.

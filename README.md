
# Document Intelligence Platform

A production-grade **AI Document Intelligence Platform** that ingests documents, runs deterministic AI workflows, extracts structured information, and stores immutable facts with full auditability.

This project demonstrates backend architecture used in **AI data pipelines, workflow orchestration systems, and document processing platforms**.

---

# Architecture Overview

The platform processes documents through a deterministic workflow pipeline.

Client
↓
FastAPI API
↓
Authentication (API Key)
↓
Document Upload
↓
Workflow Execution Service
↓
LangGraph Workflow Engine
↓
Extraction Pipeline
↓
Structured Data Persistence

---

# Core Workflow

ingest
↓
classify
↓
extract
↓
chunk
↓
embed
↓
retrieve
↓
answer
↓
finalize

Each step operates on an immutable workflow state.

---

# Key Features

## Deterministic AI Workflows
- Built using **LangGraph**
- Immutable state transitions
- Fully replayable execution

## Background Workflow Execution
Upload → API returns immediately → workflow runs in background.

## Immutable Document Facts
Extracted information is stored in an **append-only data model**.

Table:
DocumentFacts

Facts cannot be modified or deleted.

## Full Audit Trail
Every workflow event is recorded.

Examples:
WORKFLOW_STARTED
WORKFLOW_COMPLETED
WORKFLOW_FAILED

Stored in the `audit_logs` table.

## Failure Semantics
Workflow failures are explicitly tracked with:

status = FAILED  
error_message

## Observability
Each workflow run records:
created_at  
started_at  
completed_at  
duration

## Authentication
API endpoints are protected using **API key authentication**.

Header required:

X-API-Key: dev-secret-key

---

# Tech Stack

Backend
- FastAPI
- Python
- SQLAlchemy (Async)
- Alembic
- LangGraph

Storage
- SQLite (development)
- Local filesystem storage

Testing
- pytest
- 101 automated tests

Infrastructure
- Docker
- Docker Compose

---

# Project Structure

app
 ├── api
 │   └── document.py
 │
 ├── models
 │   ├── document.py
 │   ├── document_version.py
 │   ├── workflow_run.py
 │   ├── workflow_step.py
 │   ├── document_fact.py
 │   └── audit_log.py
 │
 ├── repositories
 │   ├── document_repository.py
 │   ├── workflow_run_repository.py
 │   ├── audit_log_repository.py
 │   └── workflow_event_repository.py
 │
 ├── services
 │   ├── document_service.py
 │   ├── workflow_execution_service.py
 │   └── workflow_failure_service.py
 │
 ├── workflows
 │   ├── graph.py
 │   ├── state.py
 │   └── nodes
 │
 ├── storage
 │   └── local_fs.py
 │
 └── security
     └── api_key.py

---

# Running the Platform

Start API:

uvicorn app.main:app --reload

API docs:
http://127.0.0.1:8000/docs

---

# Upload Document

Endpoint:

POST /documents/upload

Header:

X-API-Key: dev-secret-key

Example response:

{
  "document_id": "...",
  "document_version_id": "...",
  "workflow_run_id": "..."
}

---

# Running Tests

pytest -v

Current status:

101 tests passing

---

# Docker Deployment

Build:

docker compose build

Run:

docker compose up

API:

http://localhost:8000

---

# Design Principles

The system enforces strict architectural invariants:

- No deletion of truth-bearing entities
- No silent mutation of history
- Append-only audit logs
- Deterministic workflow execution
- Explicit state transitions

---

# Future Improvements

- Human-in-the-loop validation
- Vector database integration
- Cloud object storage
- Workflow monitoring dashboard
- Frontend document viewer

---

# License

MIT License

## Project Status — v0.3 (Foundation + Intelligence Contracts Frozen)

This repository represents the completed foundation and deterministic
intelligence scaffolding of an enterprise-grade Document Intelligence Platform.

Core domain models, ingestion flow, workflow orchestration, intelligence
contracts, and failure semantics are implemented and **frozen**.

No machine learning, LLMs, vector databases, async workers, or optimizations
are included at this stage by design.

---

## Core Architectural Guarantees (Non-Negotiable)

- Document identity is immutable and never deleted
- Document versions are append-only
- Workflow runs represent single execution attempts
- Workflow steps are atomic and strictly ordered
- No silent updates or history rewriting
- Audit logs are append-only and immutable
- Business logic does not live in API routes
- All invariants are enforced in repositories

---

## Workflow Execution Model

The system uses an explicit orchestration model where workflow execution
state is separated from authoritative domain truth.

- WorkflowState is an in-memory, ephemeral execution contract
- It carries derived intelligence outputs only
- It is never persisted and never treated as a source of truth

Authoritative truth is enforced exclusively via domain repositories:
- Document
- DocumentVersion
- WorkflowRun
- WorkflowStep
- AuditLog

---

## Workflow Orchestration

The system uses **LangGraph** to model document workflows.

At the current stage:
- The workflow graph is deterministic
- Nodes are pure functions
- No AI or external side effects
- No branching or retries
- Failures propagate explicitly to domain truth
- Execution is synchronous and service-controlled

This validates orchestration correctness and failure behavior before scaling.

---

## Intelligence Layer (Pre-LLM)

Before introducing machine learning or LLMs, the system implements
deterministic intelligence stubs.

These stubs:
- Simulate real-world classification and extraction behavior
- Are deterministic and testable
- May fail explicitly
- Do not perform database writes
- Do not mutate workflow or domain truth

This approach validates contracts, orchestration correctness, and failure
semantics before introducing stochastic components.

---

## Workflow State Contract (Frozen)

The workflow state is defined centrally and treated as a strict execution
contract:

```python
class WorkflowState(TypedDict):
    # Identity references (read-only)
    document_id: str
    document_version_id: str
    workflow_run_id: str

    # Orchestration metadata
    status: str
    errors: List[str]

    # Derived intelligence outputs (non-truth)
    document_type: Optional[str]
    extracted_fields: Dict[str, Any]
    confidence: Optional[float]

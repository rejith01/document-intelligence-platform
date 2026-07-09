import re
from typing import cast

from app.workflows.state import WorkflowState


INVOICE_PATTERNS = [
    r"\binvoice\b",
    r"\btax invoice\b",
    r"\binvoice number\b",
    r"\binvoice no\b",
    r"\bbill to\b",
]

RECEIPT_PATTERNS = [
    r"\breceipt\b",
    r"\bpayment receipt\b",
    r"\bcash receipt\b",
    r"\breceipt no\b",
]

SALARY_SLIP_PATTERNS = [
    r"\bpayslip\b",
    r"\bsalary slip\b",
    r"\bpay slip\b",
    r"\bnet pay\b",
    r"\bgross pay\b",
    r"\bearnings\b",
    r"\bdeductions\b",
    r"\bemployee id\b",
]

RESUME_PATTERNS = [
    r"\bcurriculum vitae\b",
    r"\bresume\b",
    r"\bprofessional summary\b",
    r"\bwork experience\b",
    r"\bemployment history\b",
    r"\beducation\b",
    r"\bskills\b",
    r"\bprojects\b",
]


def _count_matches(text: str, patterns: list[str]) -> int:
    return sum(1 for pattern in patterns if re.search(pattern, text))


def classify_node(state: WorkflowState) -> WorkflowState:
    """
    Deterministic rule-based classifier.

    Supported types:
    - invoice
    - receipt
    - salary_slip
    - resume
    - unknown
    """

    raw_text = state.get("raw_text")

    if raw_text is None:
        raise RuntimeError("Classification requires raw_text")

    text = raw_text.lower()

    invoice_score = _count_matches(text, INVOICE_PATTERNS)
    receipt_score = _count_matches(text, RECEIPT_PATTERNS)
    salary_slip_score = _count_matches(text, SALARY_SLIP_PATTERNS)
    resume_score = _count_matches(text, RESUME_PATTERNS)

    scores = {
        "invoice": invoice_score,
        "receipt": receipt_score,
        "salary_slip": salary_slip_score,
        "resume": resume_score,
    }

    best_doc_type = max(scores, key=scores.get)
    best_score = scores[best_doc_type]

    if best_score == 0:
        doc_type = "unknown"
        confidence = 0.4
    else:
        doc_type = best_doc_type

        # Simple confidence mapping
        if best_score >= 4:
            confidence = 0.95
        elif best_score == 3:
            confidence = 0.9
        elif best_score == 2:
            confidence = 0.8
        else:
            confidence = 0.7

    new_state = {
        **state,
        "document_type": doc_type,
        "confidence": confidence,
    }

    return cast(WorkflowState, new_state)
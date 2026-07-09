from app.workflows.state import WorkflowState


def validate_structured_node(state: WorkflowState) -> WorkflowState:
    doc_type = state.get("document_type")
    extracted = state.get("extracted_fields")

    if doc_type is None:
        raise RuntimeError("Validation requires document_type")

    if extracted is None:
        raise RuntimeError("Validation requires extracted_fields")

    # -----------------------
    # SCHEMAS
    # -----------------------
    if doc_type == "invoice":
        required = {
            "invoice_number": str,
            "total_amount": (int, float),
        }

    elif doc_type == "receipt":
        required = {
            "merchant": str,
            "total_amount": (int, float),
        }

    elif doc_type == "salary_slip":
        required = {
            "employee_name": str,
            "net_salary": (int, float),
        }

    elif doc_type == "resume":
        required = {
            "candidate_name": str,
        }

    elif doc_type == "unknown":
        return {**state}  # nothing to validate

    else:
        raise RuntimeError(f"Unsupported document_type: {doc_type}")

    # -----------------------
    # VALIDATION
    # -----------------------
    for field, field_type in required.items():
        if field not in extracted:
            raise RuntimeError(f"Missing required field: {field}")

        value = extracted[field]
        if value is None:
            raise RuntimeError(f"Field '{field}' cannot be null")

        if not isinstance(value, field_type):
            if isinstance(field_type, tuple):
                expected = " or ".join(t.__name__ for t in field_type)
            else:
                expected = field_type.__name__

            raise RuntimeError(
                f"Field '{field}' must be {expected}, got {type(value).__name__}"
            )

    return {**state}
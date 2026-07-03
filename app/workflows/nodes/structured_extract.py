import re
from app.workflows.state import WorkflowState


def structured_extract_node(state: WorkflowState) -> WorkflowState:
    """
    Deterministic structured field extraction using regex.
    """

    doc_type = state.get("document_type")
    if not doc_type:
        raise RuntimeError("Missing document_type in state")

    raw_text = state.get("raw_text")
    if not raw_text:
        raise RuntimeError("Missing raw_text in state")

    text = raw_text.lower()

    extracted: dict = {}

    # -----------------------
    # INVOICE
    # -----------------------
    if doc_type == "invoice":
        # invoice number: look for 'invoice' followed by optional separators and then a alphanumeric ID
        # excluding common filler words like 'is', 'number', 'no'
        m = re.search(r"invoice(?:\s*(?:is|number|no|#|not))?\s*[:\-#]?\s*([a-z0-9\-]+)", text)
        if m:
            val = m.group(1).strip()
            if val not in ["is", "number", "no", "not", "found", "to"]:
                extracted["invoice_number"] = val
            else:
                # If it matched a filler, try searching again after it
                m2 = re.search(r"invoice(?:\s*(?:is|number|no|#|not))?\s*[:\-#]?\s*(?:is|number|no|not|found)?\s*([a-z0-9\-]+)", text)
                if m2:
                    extracted["invoice_number"] = m2.group(1).strip()

        # total amount
        m = re.search(r"(\d+\.\d{2})", text)
        if m:
            extracted["total_amount"] = float(m.group(1))

    # -----------------------
    # RECEIPT
    # -----------------------
    elif doc_type == "receipt":
        # merchant
        m = re.search(r"merchant:\s*([a-z ]+?)(?:\s+total|$)", text)
        if m:
            extracted["merchant"] = m.group(1).strip()

        # total amount
        m = re.search(r"(\d+\.\d{2})", text)
        if m:
            extracted["total_amount"] = float(m.group(1))

    # -----------------------
    # UNKNOWN
    # -----------------------
    else:
        extracted = {}

    return {
        **state,
        "extracted_fields": extracted,
    }

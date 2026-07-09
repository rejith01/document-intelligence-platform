import json
import logging
import re
from typing import Any

from openai import AsyncOpenAI

from app.core.config import settings
from app.workflows.state import WorkflowState
from app.workflows.nodes.structured_extract import structured_extract_node

logger = logging.getLogger(__name__)


def _clean_money(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    text = text.replace(",", "")
    text = text.replace("₹", "").replace("$", "").replace("INR", "").replace("USD", "").strip()

    m = re.search(r"\d+(?:\.\d{1,2})?", text)
    if not m:
        return None
    return float(m.group(0))


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _clean_list(value: Any) -> list[str] | None:
    if value is None:
        return None

    if isinstance(value, list):
        cleaned = [str(v).strip() for v in value if str(v).strip()]
        return cleaned or None

    text = str(value).strip()
    if not text:
        return None

    # fallback if LLM returns comma-separated text instead of array
    parts = [part.strip() for part in text.split(",") if part.strip()]
    return parts or [text]


def _normalize_invoice_result(extracted: dict[str, Any], confidence: float | None) -> dict[str, Any]:
    normalized: dict[str, Any] = {
        "document_type": "invoice",
    }

    if confidence is not None:
        normalized["classification_confidence"] = confidence

    normalized["invoice_number"] = _clean_text(extracted.get("invoice_number"))
    normalized["order_number"] = _clean_text(extracted.get("order_number"))
    normalized["invoice_date"] = _clean_text(extracted.get("invoice_date"))
    normalized["order_date"] = _clean_text(extracted.get("order_date"))
    normalized["vendor_name"] = _clean_text(extracted.get("vendor_name"))
    normalized["currency"] = _clean_text(extracted.get("currency"))

    total_amount = _clean_money(extracted.get("total_amount"))
    if total_amount is not None:
        normalized["total_amount"] = total_amount

    tax_amount = _clean_money(extracted.get("tax_amount"))
    if tax_amount is not None:
        normalized["tax_amount"] = tax_amount

    return {k: v for k, v in normalized.items() if v is not None}


def _normalize_salary_slip_result(extracted: dict[str, Any], confidence: float | None) -> dict[str, Any]:
    normalized: dict[str, Any] = {
        "document_type": "salary_slip",
    }

    if confidence is not None:
        normalized["classification_confidence"] = confidence

    normalized["employee_name"] = _clean_text(extracted.get("employee_name"))
    normalized["employer_name"] = _clean_text(extracted.get("employer_name"))
    normalized["employee_id"] = _clean_text(extracted.get("employee_id"))
    normalized["pay_period"] = _clean_text(extracted.get("pay_period"))
    normalized["payslip_date"] = _clean_text(extracted.get("payslip_date"))
    normalized["currency"] = _clean_text(extracted.get("currency"))

    gross_salary = _clean_money(extracted.get("gross_salary"))
    if gross_salary is not None:
        normalized["gross_salary"] = gross_salary

    net_salary = _clean_money(extracted.get("net_salary"))
    if net_salary is not None:
        normalized["net_salary"] = net_salary

    tax_amount = _clean_money(extracted.get("tax_amount"))
    if tax_amount is not None:
        normalized["tax_amount"] = tax_amount

    return {k: v for k, v in normalized.items() if v is not None}


def _normalize_resume_result(extracted: dict[str, Any], confidence: float | None) -> dict[str, Any]:
    normalized: dict[str, Any] = {
        "document_type": "resume",
    }

    if confidence is not None:
        normalized["classification_confidence"] = confidence

    normalized["candidate_name"] = _clean_text(extracted.get("candidate_name"))
    normalized["email"] = _clean_text(extracted.get("email"))
    normalized["phone"] = _clean_text(extracted.get("phone"))
    normalized["current_title"] = _clean_text(extracted.get("current_title"))
    normalized["total_experience"] = _clean_text(extracted.get("total_experience"))

    skills = _clean_list(extracted.get("skills"))
    if skills is not None:
        normalized["skills"] = skills

    education = _clean_list(extracted.get("education"))
    if education is not None:
        normalized["education"] = education

    return {k: v for k, v in normalized.items() if v is not None}


def _normalize_receipt_result(extracted: dict[str, Any], confidence: float | None) -> dict[str, Any]:
    normalized: dict[str, Any] = {
        "document_type": "receipt",
    }

    if confidence is not None:
        normalized["classification_confidence"] = confidence

    normalized["receipt_number"] = _clean_text(extracted.get("receipt_number"))
    normalized["merchant_name"] = _clean_text(extracted.get("merchant_name"))
    normalized["receipt_date"] = _clean_text(extracted.get("receipt_date"))
    normalized["currency"] = _clean_text(extracted.get("currency"))

    total_amount = _clean_money(extracted.get("total_amount"))
    if total_amount is not None:
        normalized["total_amount"] = total_amount

    tax_amount = _clean_money(extracted.get("tax_amount"))
    if tax_amount is not None:
        normalized["tax_amount"] = tax_amount

    return {k: v for k, v in normalized.items() if v is not None}


def _normalize_unknown_result(
    extracted: dict[str, Any],
    doc_type: str,
    confidence: float | None,
) -> dict[str, Any]:
    normalized: dict[str, Any] = {
        "document_type": doc_type,
    }

    if confidence is not None:
        normalized["classification_confidence"] = confidence

    for key, value in extracted.items():
        if value is not None:
            normalized[key] = value

    return normalized


def _looks_invalid_invoice_result(extracted: dict[str, Any]) -> bool:
    invoice_number = extracted.get("invoice_number")
    total_amount = extracted.get("total_amount")

    if not invoice_number or len(str(invoice_number).strip()) < 3:
        return True

    if total_amount is None:
        return True

    try:
        amt = float(total_amount)
        if amt <= 0:
            return True
    except Exception:
        return True

    return False


async def llm_extract_node(state: WorkflowState) -> WorkflowState:
    """
    Primary extraction path:
    - Uses OpenAI to extract structured fields from raw text.
    - Uses document-type-specific prompts for invoice / salary_slip / resume / receipt.
    - Falls back to regex extraction only if API key is missing or LLM fails.
    """

    api_key = settings.openai_api_key
    logger.warning(f"DEBUG openai_api_key present? {bool(api_key)}")

    if not api_key:
        logger.warning("OpenAI API key not found. Falling back to regex extraction.")
        fallback_state = structured_extract_node(state)
        return {
            **fallback_state,
            "extraction_method": "regex_fallback_no_api_key",
        }

    raw_text = state.get("raw_text")
    if not raw_text:
        raise RuntimeError("Missing raw_text in state")

    doc_type = state.get("document_type", "unknown")
    confidence = state.get("confidence")
    client = AsyncOpenAI(api_key=api_key)

    logger.info(f"Triggering LLM extraction for {doc_type}. Text length: {len(raw_text)}")

    if doc_type == "invoice":
        prompt = f"""
You are an expert invoice extraction system.

Your task:
Read the invoice text and extract structured fields as JSON.

Rules:
1. Return ONLY valid JSON. No markdown. No explanation.
2. Prefer the FINAL GRAND TOTAL actually paid by the customer.
3. Do NOT confuse dates like 31.03.2026 with money values.
4. If there are multiple amounts, choose the final invoice total / grand total / total payable amount.
5. If a field is not present, return null for that field.
6. Keep invoice numbers and order numbers exactly as written if possible.
7. Preserve vendor/seller legal name if visible.
8. Dates can stay in the original visible format from the document if needed.

Return exactly this JSON shape:
{{
  "invoice_number": null,
  "order_number": null,
  "invoice_date": null,
  "order_date": null,
  "total_amount": null,
  "tax_amount": null,
  "currency": null,
  "vendor_name": null
}}

Invoice text:
\"\"\"
{raw_text}
\"\"\"
"""
    elif doc_type == "salary_slip":
        prompt = f"""
You are an expert salary slip / payslip extraction system.

Extract the following fields from the salary slip as JSON.

Rules:
1. Return ONLY valid JSON. No markdown. No explanation.
2. If a field is missing, return null.
3. Prefer the employee's final net salary for net_salary.
4. Keep employee name / employer name exactly as visible if possible.

Return exactly this JSON shape:
{{
  "employee_name": null,
  "employer_name": null,
  "employee_id": null,
  "pay_period": null,
  "payslip_date": null,
  "gross_salary": null,
  "net_salary": null,
  "tax_amount": null,
  "currency": null
}}

Salary slip text:
\"\"\"
{raw_text}
\"\"\"
"""
    elif doc_type == "resume":
        prompt = f"""
You are an expert resume extraction system.

Extract the following structured information from the resume as JSON.

Rules:
1. Return ONLY valid JSON. No markdown. No explanation.
2. If a field is missing, return null.
3. skills and education should be arrays if possible.
4. total_experience can be a text value such as "5 years" if exact calculation is not possible.

Return exactly this JSON shape:
{{
  "candidate_name": null,
  "email": null,
  "phone": null,
  "current_title": null,
  "total_experience": null,
  "skills": [],
  "education": []
}}

Resume text:
\"\"\"
{raw_text}
\"\"\"
"""
    elif doc_type == "receipt":
        prompt = f"""
You are an expert receipt extraction system.

Extract the following fields from the receipt as JSON.

Rules:
1. Return ONLY valid JSON. No markdown. No explanation.
2. If a field is missing, return null.
3. Prefer the final paid amount as total_amount.

Return exactly this JSON shape:
{{
  "receipt_number": null,
  "merchant_name": null,
  "receipt_date": null,
  "total_amount": null,
  "tax_amount": null,
  "currency": null
}}

Receipt text:
\"\"\"
{raw_text}
\"\"\"
"""
    else:
        prompt = f"""
You are a document extraction assistant.

The document type could not be confidently classified.
Extract the most important structured fields you can identify from the document.

Rules:
1. Return ONLY valid JSON. No markdown. No explanation.
2. If a field is missing, return null.
3. Keep the response compact and meaningful.

Document text:
\"\"\"
{raw_text}
\"\"\"
"""

    try:
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": "You extract structured fields from documents and return JSON only."
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )

        content = response.choices[0].message.content
        logger.info(f"LLM Response: {content}")

        if not content:
            raise RuntimeError("Empty response from OpenAI")

        parsed = json.loads(content)

        if doc_type == "invoice":
            extracted = _normalize_invoice_result(parsed, confidence)

            if _looks_invalid_invoice_result(extracted):
                logger.warning(
                    "LLM returned weak invoice extraction. Falling back to regex. Parsed=%s",
                    extracted,
                )
                fallback_state = structured_extract_node(state)
                return {
                    **fallback_state,
                    "extraction_method": "regex_fallback_invalid_llm_output",
                }

        elif doc_type == "salary_slip":
            extracted = _normalize_salary_slip_result(parsed, confidence)

        elif doc_type == "resume":
            extracted = _normalize_resume_result(parsed, confidence)

        elif doc_type == "receipt":
            extracted = _normalize_receipt_result(parsed, confidence)

        else:
            extracted = _normalize_unknown_result(parsed, doc_type, confidence)

        return {
            **state,
            "extracted_fields": extracted,
            "extraction_method": "llm",
        }

    except Exception:
        logger.exception("LLM extraction failed. Falling back to regex.")
        fallback_state = structured_extract_node(state)
        return {
            **fallback_state,
            "extraction_method": "regex_fallback_exception",
        }
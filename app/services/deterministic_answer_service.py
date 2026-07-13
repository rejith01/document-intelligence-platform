from __future__ import annotations

from decimal import Decimal, InvalidOperation

from app.services.document_field_matcher import DocumentFieldMatcher


class DeterministicAnswerService:
    """
    Answers simple field lookup questions directly from the latest immutable
    document fact snapshot.

    Returns None when deterministic answering is not possible.
    """

    FIELD_MAPPING = {
        "invoice_total": "total_amount",
        "invoice_number": "invoice_number",
        "order_number": "order_number",
        "invoice_date": "invoice_date",
        "order_date": "order_date",
        "vendor_name": "vendor_name",
        "buyer_name": "buyer_name",
        "currency": "currency",
        "tax_amount": "tax_amount",
        "subtotal": "subtotal",
        "shipping_amount": "shipping_amount",
        "discount_amount": "discount_amount",
        "marketplace_fee": "marketplace_fee",
        "receipt_number": "receipt_number",
        "payment_method": "payment_method",
        "transaction_id": "transaction_id",
        "employee_name": "employee_name",
        "employer_name": "employer_name",
        "gross_salary": "gross_salary",
        "net_salary": "net_salary",
    }

    MONEY_FIELDS = {
        "invoice_total",
        "subtotal",
        "tax_amount",
        "shipping_amount",
        "discount_amount",
        "marketplace_fee",
        "gross_salary",
        "net_salary",
    }

    @staticmethod
    def _format_value(field: str, value):
        """
        Apply field-specific formatting.
        """

        if value is None:
            return None

        if field in DeterministicAnswerService.MONEY_FIELDS:
            try:
                amount = Decimal(str(value))
                return f"₹{amount:.2f}"
            except (InvalidOperation, ValueError):
                return str(value)

        return str(value)

    def answer(
        self,
        *,
        question: str,
        document_facts: dict | None,
        fact_source: str = "none",
    ):
        """
        Returns None if deterministic answering is not possible.

        Otherwise returns:

        {
            "canonical_field": str,
            "fact_key": str,
            "value": Any,
            "formatted_value": str,
            "matched_by": "deterministic",
            "confidence": 1.0,
            "source": str,
        }
        """

        if not document_facts:
            return None

        canonical_field = DocumentFieldMatcher.match(question)

        if canonical_field is None:
            return None

        fact_key = self.FIELD_MAPPING.get(canonical_field)

        if fact_key is None:
            return None

        value = document_facts.get(fact_key)

        if value is None:
            return None

        if fact_source == "manual":
            source = "manual_fact_snapshot"
        elif fact_source == "workflow":
            source = "workflow_fact_snapshot"
        else:
            source = "document_fact_snapshot"

        return {
            "canonical_field": canonical_field,
            "fact_key": fact_key,
            "value": value,
            "formatted_value": self._format_value(
                canonical_field,
                value,
            ),
            "matched_by": "deterministic",
            "confidence": 1.0,
            "source": source,
        }
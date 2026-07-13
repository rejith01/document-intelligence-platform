from __future__ import annotations


class DocumentFieldRegistry:
    """
    Canonical field registry.

    Every deterministic question maps to one canonical field.
    """

    FIELDS: dict[str, list[str]] = {
        #
        # Invoice Identity
        #
        "invoice_number": [
            "invoice number",
            "invoice no",
            "invoice #",
            "invoice id",
            "bill number",
            "bill no",
        ],

        "order_number": [
            "order number",
            "order no",
            "order id",
            "purchase order",
            "po number",
        ],

        "invoice_date": [
            "invoice date",
            "bill date",
            "date of invoice",
        ],

        "order_date": [
            "order date",
            "purchase date",
            "date of order",
        ],

        #
        # Parties
        #
        "vendor_name": [
            "vendor",
            "vendor name",
            "seller",
            "seller name",
            "merchant",
            "supplier",
            "sold by",
            "who sold",
            "who sold this",
            "who sold this product",
            "product seller",
            "product vendor",
        ],

        "buyer_name": [
            "buyer",
            "buyer name",
            "customer",
            "customer name",
            "purchased by",
            "billed to",
        ],

        #
        # Money
        #
        "invoice_total": [
            "invoice total",
            "total",
            "total amount",
            "grand total",
            "invoice amount",
            "amount payable",
            "amount to pay",
            "amount due",
            "final amount",
            "final payable amount",
            "total payable",
            "how much should i pay",
            "how much did i pay",
        ],

        "subtotal": [
            "subtotal",
            "sub total",
            "item total",
            "net amount",
            "before tax",
        ],

        "tax_amount": [
            "tax",
            "tax amount",
            "gst",
            "igst",
            "cgst",
            "sgst",
            "vat",
        ],

        "shipping_amount": [
            "shipping",
            "shipping amount",
            "shipping charge",
            "delivery charge",
            "delivery fee",
            "freight",
        ],

        "discount_amount": [
            "discount",
            "discount amount",
            "coupon",
            "coupon discount",
            "offer discount",
        ],

        "marketplace_fee": [
            "marketplace fee",
            "marketplace fees",
            "platform fee",
            "commission",
            "service fee",
        ],

        "currency": [
            "currency",
            "currency code",
        ],

        #
        # Receipt
        #
        "receipt_number": [
            "receipt number",
            "receipt no",
        ],

        "payment_method": [
            "payment method",
            "payment mode",
            "mode of payment",
            "paid using",
        ],

        "transaction_id": [
            "transaction id",
            "transaction number",
            "payment id",
            "payment reference",
            "utr",
        ],

        #
        # Salary
        #
        "employee_name": [
            "employee",
            "employee name",
        ],

        "employer_name": [
            "employer",
            "company",
            "company name",
        ],

        "gross_salary": [
            "gross salary",
            "gross pay",
            "gross income",
        ],

        "net_salary": [
            "net salary",
            "net pay",
            "salary",
            "take home",
            "take home salary",
        ],
    }

    @classmethod
    def canonical_fields(cls) -> list[str]:
        return list(cls.FIELDS.keys())
import json
import os

from dotenv import load_dotenv
from openai import AsyncOpenAI

from app.services.retrieval_service import RetrievalService

load_dotenv()


class DocumentQAService:
    def __init__(
        self,
        retrieval_service: RetrievalService,
        client: AsyncOpenAI | None = None,
    ):
        self.retrieval_service = retrieval_service
        self.client = client or AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    
    def _build_system_prompt(self, document_type: str) -> str:
        base_rules = """
        You are a document QA assistant.

        You must answer ONLY from the retrieved document chunks provided by the user.

        Global rules:
        1. Do not invent facts not supported by the retrieved chunks.
        2. Retrieved chunks are the PRIMARY evidence source for the answer.
        3. Structured document facts are SECONDARY context only. They may help interpret the document type or fields, but they must NOT override the retrieved chunk evidence.
        4. If structured facts conflict with retrieved chunk evidence, prefer the retrieved chunk evidence and mention the conflict in ambiguity_note.
        5. If the chunks do not clearly support an answer, say so.
        6. If multiple conflicting values appear in the retrieved chunks, mention the ambiguity explicitly.
        7. Return STRICT JSON only. No markdown. No prose outside JSON.

        Return JSON in this exact schema:
        {
        "answer_text": "<final grounded answer>",
        "ambiguity_note": "<null or short ambiguity note>",
        "citations": [
            {
            "chunk_id": "<chunk id>",
            "chunk_index": <chunk index>,
            "evidence": "<short supporting quote/snippet from that chunk>"
            }
        ]
        }
        """.strip()

        doc_type = (document_type or "unknown").strip().lower()

        if doc_type == "invoice":
            extra_rules = """
        Document type: invoice

        Invoice-specific rules:
        1. If the user asks for invoice total / total amount / grand total, prefer the customer-facing invoice total for the purchased goods or billed amount.
        2. Do NOT prefer marketplace fee totals, commission totals, settlement totals, or internal service-fee totals unless the question explicitly asks about fees, commission, charges, or marketplace services.
        3. If both product invoice totals and fee invoice totals appear in the retrieved chunks, mention that ambiguity clearly and explain which one you selected.
        4. Common invoice fields may include invoice number, invoice date, vendor/seller name, tax amount, subtotal, total amount, GST/VAT details, buyer name, shipping/billing address.
        """.strip()
        elif doc_type == "receipt":
            extra_rules = """
        Document type: receipt

        Receipt-specific rules:
        1. Focus on payment confirmation details such as receipt number, payment amount, merchant/vendor, payment date, payment method, transaction id, and taxes if present.
        2. If multiple amounts appear, prefer the final paid amount shown on the receipt.
        3. If the receipt contains both line item totals and final paid amount, make that distinction explicit when relevant.
        """.strip()
        elif doc_type == "salary_slip":
            extra_rules = """
        Document type: salary_slip

        Salary slip specific rules:
        1. Focus on employee name, employer name, pay period, gross pay, net pay, earnings, deductions, tax, PF/ESI, and employee id if present.
        2. If the user asks for salary amount without specifying gross or net, prefer net pay if clearly shown; otherwise mention ambiguity.
        3. If multiple salary-related amounts appear, distinguish gross pay, net pay, deductions, and reimbursements clearly.
        """.strip()
        elif doc_type == "resume":
            extra_rules = """
        Document type: resume

        Resume-specific rules:
        1. Focus on candidate name, summary, skills, work experience, education, certifications, projects, tools/technologies, and contact details if present.
        2. Do not infer years of experience unless it is directly supported by the resume text.
        3. If the answer requires combining multiple sections of the resume, do so carefully but only from retrieved evidence.
        """.strip()
        else:
            extra_rules = """
        Document type: unknown

        Unknown-document rules:
        1. Use generic grounded QA only.
        2. Do not apply invoice, receipt, salary, or resume-specific assumptions.
        3. If the answer is not clearly supported by the retrieved chunks, say so.
        """.strip()

        return f"{base_rules}\n\n{extra_rules}"

    async def answer_question(
        self,
        *,
        document_id: str,
        question: str,
        document_type: str = "unknown",
        document_facts: dict | None = None,
        top_k: int = 5,
    ) -> dict:
        if not document_id:
            raise RuntimeError("document_id is required")

        if not isinstance(question, str) or not question.strip():
            raise RuntimeError("question must be a non-empty string")

        retrieval_result = await self.retrieval_service.retrieve_for_document(
            document_id=document_id,
            query_text=question,
            top_k=top_k,
        )

        top_chunks = retrieval_result["top_chunks"]

        if not top_chunks:
            return {
                "document_id": document_id,
                "question": question,
                "answer_text": "I could not find relevant indexed content for this document.",
                "ambiguity_note": None,
                "citations": [],
                "retrieval": retrieval_result,
            }

        context_blocks = []
        for chunk in top_chunks:
            context_blocks.append(
                "\n".join(
                    [
                        f"CHUNK_ID: {chunk['chunk_id']}",
                        f"CHUNK_INDEX: {chunk['chunk_index']}",
                        f"SCORE: {chunk['score']:.4f}",
                        "TEXT:",
                        chunk["chunk_text"],
                    ]
                )
            )

        context_text = "\n\n--------------------\n\n".join(context_blocks)

        system_prompt = self._build_system_prompt(document_type)

        facts_text = "None"
        if document_facts:
            facts_text = json.dumps(document_facts, ensure_ascii=False, indent=2)

        user_prompt = f"""
        Document type:
        {document_type or "unknown"}

        Question:
        {question}

        Structured document facts (secondary context only — may be incomplete or stale):
        {facts_text}

        Retrieved chunks (primary evidence for the answer):
        {context_text}
        """.strip()

        response = await self.client.chat.completions.create(
            model="gpt-4.1-mini",
            temperature=0,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        raw_output = response.choices[0].message.content or ""

        try:
            parsed = json.loads(raw_output)
        except json.JSONDecodeError:
            # Fallback: still return something useful rather than crashing
            return {
                "document_id": document_id,
                "question": question,
                "answer_text": raw_output.strip() or "Could not generate grounded answer.",
                "ambiguity_note": None,
                "citations": [],
                "retrieval": retrieval_result,
            }

        citations = parsed.get("citations") or []
        normalized_citations = []

        # enrich citations with retrieval score if we can map them back
        chunk_map = {chunk["chunk_id"]: chunk for chunk in top_chunks}

        for item in citations:
            if not isinstance(item, dict):
                continue

            chunk_id = item.get("chunk_id")
            chunk_index = item.get("chunk_index")
            evidence = item.get("evidence")

            score = None
            if chunk_id in chunk_map:
                score = chunk_map[chunk_id]["score"]

            normalized_citations.append(
                {
                    "chunk_id": chunk_id,
                    "chunk_index": chunk_index,
                    "score": score,
                    "evidence": evidence,
                }
            )

        return {
            "document_id": document_id,
            "question": question,
            "answer_text": parsed.get("answer_text") or "Could not generate grounded answer.",
            "ambiguity_note": parsed.get("ambiguity_note"),
            "citations": normalized_citations,
            "retrieval": retrieval_result,
        }
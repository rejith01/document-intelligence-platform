import json
import os

from dotenv import load_dotenv
from openai import AsyncOpenAI

from app.services.context_compression_service import ContextCompressionService
from app.services.retrieval_service import RetrievalService

load_dotenv()


class DocumentQAService:
    """
    Generic Retrieval-Augmented Generation (RAG) QA service.

    Responsibilities:
    -----------------
    1. Retrieve relevant document chunks.
    2. Build an LLM prompt.
    3. Ask the LLM.
    4. Normalize citations.
    5. Return a grounded answer.

    Deterministic fact answering is handled by
    DeterministicAnswerService before this service is invoked.
    """

    def __init__(
        self,
        retrieval_service: RetrievalService,
        client: AsyncOpenAI | None = None,
    ):
        self.retrieval_service = retrieval_service

        self.client = client or AsyncOpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )

        self.context_compressor = ContextCompressionService()

    def _build_system_prompt(self, document_type: str) -> str:

        base_rules = """
You are a document QA assistant.

You answer ONLY from the retrieved document chunks supplied to you.

Rules:

1. Never invent information.

2. If the retrieved evidence is insufficient,
   clearly say that the answer cannot be determined.

3. If multiple retrieved chunks disagree,
   explain the disagreement in ambiguity_note.

4. Use ONLY the retrieved chunks as evidence.

5. Structured document facts have already been handled by
   the deterministic layer before this service is called.

6. Never fabricate citations.

7. Return STRICT JSON.

Return exactly:

{
  "answer_text": "...",
  "ambiguity_note": "...",
  "citations": [
      {
          "chunk_id":"...",
          "chunk_index":0,
          "evidence":"..."
      }
  ]
}
""".strip()

        document_type = (document_type or "unknown").lower().strip()

        if document_type == "invoice":

            extra_rules = """
Document type: invoice

Focus on:

- invoice number
- invoice date
- seller
- buyer
- taxes
- line items
- payment details

If multiple invoice totals exist,
explain the ambiguity.
""".strip()

        elif document_type == "receipt":

            extra_rules = """
Document type: receipt

Focus on:

- payment amount
- receipt number
- merchant
- payment date
- payment method
- transaction id
""".strip()

        elif document_type == "salary_slip":

            extra_rules = """
Document type: salary slip

Focus on:

- employee
- employer
- gross salary
- net salary
- deductions
- taxes
- PF
- ESI
""".strip()

        elif document_type == "resume":

            extra_rules = """
Document type: resume

Focus on:

- candidate
- skills
- experience
- education
- certifications
- projects

Never infer unsupported experience.
""".strip()

        else:

            extra_rules = """
Unknown document.

Answer only from retrieved evidence.
""".strip()

        return f"{base_rules}\n\n{extra_rules}"

    def _build_retrieval_metadata(
        self,
        retrieval_result: dict,
    ) -> dict:
        """
        Normalize retrieval metadata so that both deterministic
        and RAG responses expose the same API contract.
        """

        return {
            **retrieval_result,
            "matched_by": "rag",
            "confidence": (
                retrieval_result["top_chunks"][0]["embedding_score"]
                if retrieval_result["top_chunks"]
                else 0.0
            ),
            "source": retrieval_result["query_embedding_model"],
        }

    async def answer_question(
        self,
        *,
        document_id: str,
        question: str,
        document_type: str = "unknown",
        document_facts: dict | None = None,
        fact_source: str = "none",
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

        top_chunks = self.context_compressor.compress(
            top_chunks
        )

        if not top_chunks:

            return {
                "document_id": document_id,
                "question": question,
                "answer_text": "I could not find relevant indexed content for this document.",
                "ambiguity_note": None,
                "citations": [],
                "retrieval": self._build_retrieval_metadata(
                    retrieval_result
                ),
            }

        context_blocks = []

        for chunk in top_chunks:

            block = [
                f"CHUNK_ID: {chunk['chunk_id']}",
                f"CHUNK_INDEX: {chunk['chunk_index']}",
            ]

            if "rerank" in chunk:

                block.extend(
                    [
                        f"RERANK_POSITION: {chunk['rerank']}",
                        f"HYBRID_SCORE: {chunk.get('hybrid_score', 0):.4f}",
                        f"EMBEDDING_SCORE: {chunk.get('embedding_score', 0):.4f}",
                        f"KEYWORD_SCORE: {chunk.get('keyword_score', 0):.4f}",
                        f"FIELD_BONUS: {chunk.get('field_bonus', 0):.4f}",
                    ]
                )

            else:

                block.append(
                    f"EMBEDDING_SCORE: {chunk['score']:.4f}"
                )

            block.extend(
                [
                    "TEXT:",
                    chunk["chunk_text"],
                ]
            )

            context_blocks.append(
                "\n".join(block)
            )

        context_text = "\n\n--------------------\n\n".join(
            context_blocks
        )
        system_prompt = self._build_system_prompt(
            document_type
        )

        facts_payload = {
            "fact_source": fact_source,
            "facts": document_facts or {},
        }

        facts_text = json.dumps(
            facts_payload,
            ensure_ascii=False,
            indent=2,
        )

        user_prompt = f"""
Document type:
{document_type or "unknown"}

Structured document facts:
{facts_text}

Question:
{question}

Retrieved document chunks
(already reranked by the retrieval pipeline):

{context_text}

Instructions:

1. Prefer evidence from higher-ranked chunks.
2. If multiple chunks disagree, explain the conflict.
3. Use structured document facts whenever they represent the latest immutable fact snapshot.
4. Never invent values.
5. Every answer must be supported by at least one retrieved chunk or structured fact.
""".strip()

        response = await self.client.chat.completions.create(
            model="gpt-4.1-mini",
            temperature=0,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
        )

        raw_output = response.choices[0].message.content or ""

        try:
            parsed = json.loads(raw_output)

        except json.JSONDecodeError:

            return {
                "document_id": document_id,
                "question": question,
                "answer_text": raw_output.strip()
                or "Could not generate grounded answer.",
                "ambiguity_note": None,
                "citations": [],
                "retrieval": self._build_retrieval_metadata(
                    retrieval_result
                ),
            }

        citations = self._normalize_citations(
            citations=parsed.get("citations") or [],
            retrieved_chunks=top_chunks,
        )

        return {
            "document_id": document_id,
            "question": question,
            "answer_text": parsed.get("answer_text")
            or "Could not generate grounded answer.",
            "ambiguity_note": parsed.get("ambiguity_note"),
            "citations": citations,
            "retrieval": self._build_retrieval_metadata(
                retrieval_result
            ),
        }
    
    def _normalize_citations(
        self,
        *,
        citations: list,
        retrieved_chunks: list[dict],
    ) -> list[dict]:
        """
        Only return citations that actually exist in retrieval.

        Also enrich them with retrieval metadata.
        """

        chunk_map = {
            chunk["chunk_id"]: chunk
            for chunk in retrieved_chunks
        }

        normalized: list[dict] = []

        for citation in citations:

            if not isinstance(citation, dict):
                continue

            chunk_id = citation.get("chunk_id")

            if chunk_id not in chunk_map:
                continue

            retrieved = chunk_map[chunk_id]

            normalized.append(
                {
                    "chunk_id": chunk_id,
                    "chunk_index": retrieved["chunk_index"],
                    "score": retrieved["score"],
                    "evidence": (
                        citation.get("evidence")
                        or retrieved["chunk_text"][:220]
                    ),
                }
            )

        return normalized
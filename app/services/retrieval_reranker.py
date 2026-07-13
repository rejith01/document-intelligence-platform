from __future__ import annotations

import re
from collections import Counter


class RetrievalReranker:
    """
    Lightweight hybrid reranker.

    Combines:

    - embedding similarity
    - keyword overlap
    - question/token overlap
    - simple document-aware boosts

    No external models required.
    """

    STOPWORDS = {
        "what",
        "is",
        "the",
        "a",
        "an",
        "of",
        "to",
        "for",
        "did",
        "does",
        "who",
        "when",
        "where",
        "which",
        "show",
        "me",
        "this",
        "that",
        "in",
        "on",
        "at",
        "and",
        "or",
    }

    FIELD_HINTS = {
        "invoice": [
            "invoice",
            "bill",
        ],
        "vendor": [
            "vendor",
            "seller",
            "supplier",
            "sold",
        ],
        "product": [
            "product",
            "item",
            "description",
            "goods",
        ],
        "amount": [
            "amount",
            "total",
            "payable",
            "price",
            "grand",
        ],
        "tax": [
            "tax",
            "igst",
            "cgst",
            "sgst",
            "gst",
        ],
        "date": [
            "date",
            "issued",
            "invoice date",
            "order date",
        ],
    }

    def _tokenize(self, text: str) -> list[str]:
        text = text.lower()

        text = re.sub(r"[^a-z0-9 ]", " ", text)

        tokens = [
            t
            for t in text.split()
            if t and t not in self.STOPWORDS
        ]

        return tokens

    def _keyword_score(
        self,
        question: str,
        chunk_text: str,
    ) -> float:

        q_tokens = Counter(self._tokenize(question))
        c_tokens = Counter(self._tokenize(chunk_text))

        score = 0.0

        for token in q_tokens:
            if token in c_tokens:
                score += 1.0

        return score

    def _field_bonus(
        self,
        question: str,
        chunk_text: str,
    ) -> float:

        q = question.lower()
        c = chunk_text.lower()

        bonus = 0.0

        for aliases in self.FIELD_HINTS.values():
            if any(alias in q for alias in aliases):
                if any(alias in c for alias in aliases):
                    bonus += 2.0

        return bonus

    def rerank(
        self,
        *,
        question: str,
        chunks: list[dict],
    ) -> list[dict]:

        reranked = []

        for chunk in chunks:

            embedding_score = chunk["score"]

            keyword_score = self._keyword_score(
                question,
                chunk["chunk_text"],
            )

            field_bonus = self._field_bonus(
                question,
                chunk["chunk_text"],
            )

            phrase_bonus = self._phrase_bonus(
                question,
                chunk["chunk_text"],
            )

            position_bonus = self._position_bonus(
                chunk["chunk_index"],
            )

            exact_bonus = self._exact_value_bonus(
                question,
                chunk["chunk_text"],
            )

            hybrid_score = (
                embedding_score
                + keyword_score
                + phrase_bonus
                + field_bonus
                + exact_bonus
                + position_bonus
            )

            chunk = dict(chunk)

            chunk["embedding_score"] = embedding_score
            chunk["keyword_score"] = keyword_score
            chunk["field_bonus"] = field_bonus
            chunk["hybrid_score"] = hybrid_score
            chunk["phrase_bonus"] = phrase_bonus
            chunk["position_bonus"] = position_bonus
            chunk["exact_bonus"] = exact_bonus
            chunk["hybrid_score"] = hybrid_score

            reranked.append(chunk)

        reranked.sort(
            key=lambda x: x["hybrid_score"],
            reverse=True,
        )

        for rank, chunk in enumerate(reranked, start=1):
            chunk["rerank"] = rank

        return reranked
    @staticmethod
    def _phrase_bonus(question: str, chunk_text: str) -> float:
        """
        Reward chunks containing the exact user phrase.
        """

        q = question.lower().strip()
        text = chunk_text.lower()

        if q in text:
            return 2.0

        return 0.0
    
    @staticmethod
    def _position_bonus(chunk_index: int) -> float:
        """
        Earlier chunks are usually more important in invoices,
        receipts and resumes.
        """

        if chunk_index == 0:
            return 1.0

        if chunk_index == 1:
            return 0.8

        if chunk_index == 2:
            return 0.5

        return 0.0
    
    @staticmethod
    def _exact_value_bonus(question: str, chunk_text: str) -> float:
        """
        Reward chunks that literally contain important values
        requested by the user.
        """

        q = question.lower()

        text = chunk_text.lower()

        bonus = 0.0

        important_words = [
            "invoice",
            "vendor",
            "seller",
            "buyer",
            "order",
            "invoice date",
            "invoice number",
            "total",
            "tax",
            "payment",
            "product",
        ]

        for word in important_words:
            if word in q and word in text:
                bonus += 0.5

        return bonus
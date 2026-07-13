from __future__ import annotations

import re

from app.services.document_field_registry import DocumentFieldRegistry


class DocumentFieldMatcher:
    """
    Maps a natural language question to a canonical document field.

    Returns None when the question is too generic so that
    the request falls back to Retrieval + LLM.
    """

    MIN_SCORE = 8

    GENERIC_WORDS = {
        "invoice",
        "document",
        "bill",
        "receipt",
        "salary",
        "slip",
        "record",
        "file",
    }

    @staticmethod
    def _normalize(text: str) -> str:
        text = text.lower()
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    @classmethod
    def match(cls, question: str) -> str | None:
        normalized_question = cls._normalize(question)

        best_field = None
        best_score = 0

        for canonical_field, aliases in DocumentFieldRegistry.FIELDS.items():

            for alias in aliases:

                normalized_alias = cls._normalize(alias)

                #
                # Ignore overly generic aliases
                #
                if normalized_alias in cls.GENERIC_WORDS:
                    continue

                #
                # Exact phrase match
                #
                if normalized_alias in normalized_question:

                    score = len(normalized_alias)

                    #
                    # Longer aliases are stronger
                    #
                    if " " in normalized_alias:
                        score += 5

                    if score > best_score:
                        best_score = score
                        best_field = canonical_field

        #
        # Confidence threshold.
        #
        if best_score < cls.MIN_SCORE:
            return None

        return best_field
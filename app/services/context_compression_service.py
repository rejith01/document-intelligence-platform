from __future__ import annotations


class ContextCompressionService:
    """
    Removes redundant retrieved chunks before sending them to the LLM.

    Goal:
        - reduce prompt size
        - reduce duplicate evidence
        - improve answer quality
        - preserve reranking order
    """

    def __init__(
        self,
        similarity_threshold: float = 0.70,
    ):
        self.similarity_threshold = similarity_threshold

    @staticmethod
    def _normalize(text: str) -> set[str]:
        """
        Very lightweight tokenizer.

        Lowercase
        Remove duplicate whitespace
        Split into unique words.
        """

        if not text:
            return set()

        return {
            token
            for token in text.lower().split()
            if token.strip()
        }

    def _similarity(
        self,
        text1: str,
        text2: str,
    ) -> float:
        """
        Jaccard similarity.

        |A ∩ B|
        -------
        |A ∪ B|
        """

        words1 = self._normalize(text1)
        words2 = self._normalize(text2)

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        return len(intersection) / len(union)

    def compress(
        self,
        chunks: list[dict],
    ) -> list[dict]:
        """
        Preserve ranking.

        Skip chunks that substantially overlap with
        previously selected chunks.
        """

        selected: list[dict] = []

        for chunk in chunks:

            chunk_text = chunk.get("chunk_text", "")

            duplicate = False

            for existing in selected:

                similarity = self._similarity(
                    chunk_text,
                    existing.get("chunk_text", ""),
                )

                if similarity >= self.similarity_threshold:
                    duplicate = True
                    break

            if not duplicate:
                selected.append(chunk)

        return selected
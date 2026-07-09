import hashlib
from typing import List


CHUNK_SIZE = 500


class ChunkingService:
    def __init__(self, chunk_size: int = CHUNK_SIZE):
        self.chunk_size = chunk_size

    def chunk_text(self, raw_text: str) -> list[dict]:
        if not isinstance(raw_text, str):
            raise RuntimeError("raw_text must be a string")

        if not raw_text.strip():
            raise RuntimeError("raw_text cannot be empty")

        chunks: List[dict] = []

        for i in range(0, len(raw_text), self.chunk_size):
            content = raw_text[i : i + self.chunk_size]

            descriptor = {
                "chunk_id": self._chunk_id(content, len(chunks)),
                "index": len(chunks),
                "content": content,
                "content_hash": self._hash(content),
                "start_char": i,
                "end_char": min(i + self.chunk_size, len(raw_text)),
            }

            chunks.append(descriptor)

        return chunks

    @staticmethod
    def _hash(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    @staticmethod
    def _chunk_id(content: str, index: int) -> str:
        raw = f"{index}:{content}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
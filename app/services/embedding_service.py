import hashlib
import os
from typing import Protocol

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


EMBEDDING_DIM = 16
HASH_EMBEDDING_MODEL = "hash-embedder-v1"
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"


class EmbeddingProvider(Protocol):
    model_name: str

    def embed_text(self, text: str) -> list[float]:
        ...

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        ...


class HashEmbeddingProvider:
    model_name = HASH_EMBEDDING_MODEL

    def embed_text(self, text: str) -> list[float]:
        return self._hash_to_vector(text)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._hash_to_vector(text) for text in texts]

    @staticmethod
    def _hash_to_vector(text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()

        vector: list[float] = []
        for i in range(0, EMBEDDING_DIM * 2, 2):
            hex_pair = digest[i : i + 2]
            value = int(hex_pair, 16) / 255.0
            vector.append(value)

        return vector


class OpenAIEmbeddingProvider:
    model_name = OPENAI_EMBEDDING_MODEL

    def __init__(self, api_key: str):
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is required for OpenAI embeddings")

        self.client = OpenAI(api_key=api_key)

    def embed_text(self, text: str) -> list[float]:
        vectors = self.embed_texts([text])
        return vectors[0]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        response = self.client.embeddings.create(
            model=self.model_name,
            input=texts,
        )

        return [item.embedding for item in response.data]


class EmbeddingService:
    def __init__(self, provider: EmbeddingProvider | None = None):
        self.provider = provider or self._build_default_provider()
        print("DEBUG embedding provider:", self.provider.model_name)

    def embed_text(self, text: str) -> list[float]:
        if not isinstance(text, str) or not text.strip():
            raise RuntimeError("text must be a non-empty string")

        return self.provider.embed_text(text)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not isinstance(texts, list) or len(texts) == 0:
            raise RuntimeError("texts must be a non-empty list")

        cleaned: list[str] = []
        for text in texts:
            if not isinstance(text, str) or not text.strip():
                raise RuntimeError("all texts must be non-empty strings")
            cleaned.append(text)

        return self.provider.embed_texts(cleaned)

    @property
    def model_name(self) -> str:
        return self.provider.model_name

    @staticmethod
    def _build_default_provider() -> EmbeddingProvider:
        provider_name = os.getenv("EMBEDDING_PROVIDER", "").strip().lower()
        api_key = os.getenv("OPENAI_API_KEY", "").strip()

        if provider_name == "hash":
            return HashEmbeddingProvider()

        if provider_name == "openai":
            if not api_key:
                raise RuntimeError("EMBEDDING_PROVIDER=openai but OPENAI_API_KEY is missing")
            return OpenAIEmbeddingProvider(api_key)

        # Default behavior:
        # if OPENAI key exists, use real embeddings; otherwise fallback to hash
        if api_key:
            return OpenAIEmbeddingProvider(api_key)

        return HashEmbeddingProvider()
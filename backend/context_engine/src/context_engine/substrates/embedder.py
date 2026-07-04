from __future__ import annotations
import hashlib
import os


class Embedder:
    def __init__(self):
        self.provider = os.getenv("EMBEDDING_PROVIDER", "hash_fallback")
        self._client = None
        self._deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")
        self._dim = 1536

    def _get_client(self):
        if self._client is None:
            if self.provider == "azure_openai":
                from openai import AzureOpenAI
                self._client = AzureOpenAI(
                    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
                    api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01"),
                    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", ""),
                )
        return self._client

    def embed(self, text: str) -> list[float]:
        if self.provider == "azure_openai":
            try:
                client = self._get_client()
                resp = client.embeddings.create(input=[text[:8000]], model=self._deployment)
                return resp.data[0].embedding
            except Exception:
                pass
        return self._hash_embed(text)

    def _hash_embed(self, text: str) -> list[float]:
        """Deterministic pseudo-embedding for offline/test use."""
        h = hashlib.sha256(text.encode()).digest()
        vec = []
        for i in range(0, min(len(h), self._dim // 8)):
            byte = h[i % len(h)]
            for bit in range(8):
                vec.append(1.0 if (byte >> bit) & 1 else -1.0)
        while len(vec) < self._dim:
            vec.append(0.0)
        norm = sum(x * x for x in vec) ** 0.5 or 1.0
        return [x / norm for x in vec[:self._dim]]

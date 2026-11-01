"""
Embedding generation using a local Ollama model.
"""

from __future__ import annotations

from typing import Sequence

import ollama


MODEL_NAME = "nomic-embed-text-v2-moe"


class OllamaEmbeddingProvider:
    """Generate text embeddings using an Ollama embedding model."""

    def __init__(self, model_name: str = MODEL_NAME) -> None:
        self.model_name = model_name

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """
        Generate embeddings for a collection of documents.

        Args:
            texts: Texts to embed.

        Returns:
            A list of embedding vectors.

        Raises:
            RuntimeError: If the Ollama request fails.
        """
        try:
            response = ollama.embed(
                model=self.model_name,
                input=list(texts),
            )

            embeddings = response.get("embeddings")

            if embeddings is None:
                raise RuntimeError(
                    "Ollama response did not contain 'embeddings'."
                )

            return embeddings

        except Exception as exc:
            raise RuntimeError(
                f"Error generating document embeddings with "
                f"Ollama model '{self.model_name}': {exc}"
            ) from exc

    def embed_query(self, text: str) -> list[float]:
        """
        Generate an embedding for a user query.

        Args:
            text: Query to embed.

        Returns:
            Embedding vector.

        Raises:
            RuntimeError: If the Ollama request fails.
        """
        try:
            response = ollama.embed(
                model=self.model_name,
                input=text,
            )

            embeddings = response.get("embeddings")

            if not embeddings:
                raise RuntimeError(
                    "Ollama response did not contain a query embedding."
                )

            return embeddings[0]

        except Exception as exc:
            raise RuntimeError(
                f"Error generating query embedding with "
                f"Ollama model '{self.model_name}': {exc}"
            ) from exc
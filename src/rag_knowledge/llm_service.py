"""
LLM provider using a local Ollama model.
"""

from __future__ import annotations
from dotenv import load_dotenv
from observability import langfuse
import os
import ollama

load_dotenv()
DEFAULT_MODEL = os.getenv("OLLAMA_LLM_MODEL")


class OllamaLLM:
    """Generate responses using a local Ollama chat model."""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
    ) -> None:
        self.model_name = model_name

    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        observation_name: str = "llm_generation",
    ) -> str:
        """
        Generate a response from the local LLM.

        Args:
            prompt: User prompt.
            system_prompt: Optional system instruction.

        Returns:
            Generated text.

        Raises:
            ValueError: If prompt is empty.
            RuntimeError: If Ollama fails.
        """

        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        messages = []

        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": system_prompt,
                }
            )

        messages.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        try:

            with langfuse.start_as_current_observation(
                as_type="generation",
                name=observation_name,
                model=self.model_name,
                input={
                    "system_prompt": system_prompt,
                    "prompt": prompt,
                },
            ) as generation:

                response = ollama.chat(
                    model=self.model_name,
                    messages=messages,
                )

                content = response.message.content

                if not content:
                    raise RuntimeError(
                        "Ollama returned an empty response."
                    )

                generation.update(
                    output=content,
                    metadata={
                        "provider": "ollama",
                        "model": self.model_name,
                    },
                )

                return content.strip()

        except Exception as exc:
            raise RuntimeError(
                f"Error generating response with Ollama: {exc}"
            ) from exc
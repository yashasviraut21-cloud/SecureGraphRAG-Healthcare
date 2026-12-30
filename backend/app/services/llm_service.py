
import re
import httpx
from typing import Dict, Any, List

from backend.app.core.config import settings


MEDICAL_DISCLAIMER = (
    "DISCLAIMER: SecureGraphRAG is a research prototype developed for "
    "privacy-preserving information retrieval and knowledge reasoning. "
    "It does not provide medical diagnosis, clinical prognosis, or "
    "prescription recommendations. Consult a licensed healthcare provider."
)


class LLMService:
    """
    Cloud LLM generation service using Groq, with an offline
    evidence-excerpt fallback.

    Generated answers are marked unverified until they pass through
    AnswerVerificationService.
    """

    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.GROQ_MODEL
        self.endpoint = "https://api.groq.com/openai/v1/chat/completions"

    def is_api_available(self) -> bool:
        """Check whether a Groq API key is configured."""
        return bool(
            self.api_key
            and len(self.api_key.strip()) > 10
        )

    @staticmethod
    def _extract_citations(text: str) -> List[str]:
        """Extract supported citation labels from generated text."""
        pattern = re.compile(
            r"\[(?:Document:\s*Chunk\s*\d+|Graph Relationship)\]",
            re.IGNORECASE
        )

        return list(dict.fromkeys(pattern.findall(text)))

    def generate_answer(
        self,
        query: str,
        secure_context: str,
        retrieval_strategy: str = "HYBRID_ADAPTIVE",
        pii_protected: bool = True
    ) -> Dict[str, Any]:
        """
        Generate an answer using only the supplied authorized context.

        This method does not independently verify factual correctness.
        """

        if not secure_context or not secure_context.strip():
            return {
                "answer": (
                    "I could not find authorized healthcare evidence "
                    "matching your query. No answer can be generated "
                    "from the available authorized records."
                ),
                "is_grounded": False,
                "generation_status": "NO_AUTHORIZED_EVIDENCE",
                "model_used": "system-fallback",
                "citations": [],
                "disclaimer": MEDICAL_DISCLAIMER,
                "api_connected": False
            }

        system_prompt = (
            "You are SecureGraphRAG Healthcare Assistant, a privacy-aware "
            "healthcare knowledge retrieval assistant.\n\n"
            "STRICT INSTRUCTIONS:\n"
            "1. Use ONLY the supplied authorized healthcare context.\n"
            "2. Do not use outside knowledge to fill missing evidence.\n"
            "3. Cite document evidence using [Document: Chunk X].\n"
            "4. Cite graph evidence using [Graph Relationship].\n"
            "5. Do not invent filenames, chunk numbers, graph relationships, "
            "patient details, or citations.\n"
            "6. If evidence is insufficient, explicitly say so.\n"
            "7. Never provide a medical diagnosis, prognosis, or prescription.\n"
            "8. Respect all PII redactions in the supplied context.\n"
            "9. Distinguish recorded facts from interpretations.\n"
            "10. End the answer with this disclaimer:\n"
            f"{MEDICAL_DISCLAIMER}"
        )

        user_prompt = (
            f"USER QUERY:\n{query}\n\n"
            f"RETRIEVAL STRATEGY:\n{retrieval_strategy}\n\n"
            f"PII PROTECTION ACTIVE:\n{pii_protected}\n\n"
            "AUTHORIZED HEALTHCARE CONTEXT:\n"
            f"{secure_context}\n\n"
            "Generate a concise evidence-based answer with citations."
        )

        # Attempt Groq generation.
        if self.is_api_available():
            try:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }

                payload = {
                    "model": self.model,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": user_prompt
                        }
                    ],
                    "temperature": 0.1,
                    "max_tokens": 1024
                }

                with httpx.Client(timeout=30.0) as client:
                    response = client.post(
                        self.endpoint,
                        headers=headers,
                        json=payload
                    )

                    response.raise_for_status()
                    data = response.json()

                    generated_text = (
                        data["choices"][0]["message"]["content"]
                    )

                    if not generated_text or not generated_text.strip():
                        raise ValueError("Groq returned an empty answer.")

                    # Ensure the required disclaimer is present.
                    if MEDICAL_DISCLAIMER not in generated_text:
                        generated_text = (
                            generated_text.rstrip()
                            + "\n\n"
                            + MEDICAL_DISCLAIMER
                        )

                    return {
                        "answer": generated_text,
                        "is_grounded": False,
                        "generation_status": "GENERATED_UNVERIFIED",
                        "model_used": f"Groq/{self.model}",
                        "citations": self._extract_citations(generated_text),
                        "api_connected": True,
                        "disclaimer": MEDICAL_DISCLAIMER
                    }

            except Exception as exc:
                print(
                    "Groq generation failed. "
                    f"Using offline fallback. Error: {exc}"
                )

        # Offline fallback: present evidence excerpts without inventing
        # a synthesized medical conclusion.
        fallback_answer = self._generate_grounded_fallback(
            query=query,
            context=secure_context,
            strategy=retrieval_strategy
        )

        return {
            "answer": fallback_answer,
            "is_grounded": False,
            "generation_status": "GENERATED_UNVERIFIED",
            "model_used": "Offline-Evidence-Excerpt-Generator",
            "citations": self._extract_citations(fallback_answer),
            "api_connected": False,
            "disclaimer": MEDICAL_DISCLAIMER
        }

    def _generate_grounded_fallback(
        self,
        query: str,
        context: str,
        strategy: str
    ) -> str:
        """
        Return selected lines from authorized context.

        This fallback does not claim to perform medical reasoning.
        """

        lines = [
            line.strip()
            for line in context.splitlines()
            if line.strip()
        ]

        evidence_lines = []

        for line in lines:
            if line.startswith("#"):
                continue

            if line.lower().startswith("retrieval strategy"):
                continue

            if line.lower().startswith("authorized healthcare context"):
                continue

            evidence_lines.append(line)

        answer_parts = [
            "Evidence retrieved from authorized records:",
            "",
            f"Query: {query}",
            f"Retrieval strategy: {strategy}",
            "",
        ]

        if evidence_lines:
            answer_parts.append("Retrieved evidence excerpts:")

            for line in evidence_lines[:8]:
                answer_parts.append(line)
        else:
            answer_parts.append(
                "The authorized context did not contain readable evidence excerpts."
            )

        answer_parts.extend([
            "",
            "Note: The offline mode displays retrieved evidence excerpts. "
            "It does not independently interpret or verify medical claims.",
            "",
            MEDICAL_DISCLAIMER
        ])

        return "\n".join(answer_parts)


# Singleton instance
llm_service = LLMService()

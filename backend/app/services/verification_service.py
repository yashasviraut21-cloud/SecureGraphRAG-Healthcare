
import re
from typing import Dict, List, Any


class AnswerVerificationService:
    """
    Lightweight lexical evidence-coverage checker.

    This is a research heuristic, not a semantic fact-checker
    or a guarantee of clinical correctness.
    """

    STOPWORDS = {
        "the", "and", "was", "for", "with", "that", "this",
        "from", "are", "have", "has", "had", "based", "upon",
        "record", "records", "using", "retrieved", "evidence",
        "according", "there", "their", "these", "those",
        "which", "were", "been", "being", "into", "also",
        "patient"
    }

    METADATA_PREFIXES = (
        "evidence retrieved from",
        "query:",
        "retrieval strategy:",
        "pii protection active:",
        "retrieved evidence excerpts:",
        "knowledge graph relationships identified:",
        "clinical document evidence:",
        "note:",
        "disclaimer:",
    )

    def split_into_claims(self, text: str) -> List[str]:
        """
        Extract candidate factual statements.

        Excludes complete metadata/note lines before sentence splitting.
        """

        claims = []

        for line in text.splitlines():
            cleaned_line = line.strip()

            if not cleaned_line:
                continue

            lowered_line = cleaned_line.lower()

            # Skip the entire line, including any following sentences.
            if lowered_line.startswith(self.METADATA_PREFIXES):
                continue

            if cleaned_line.startswith("#") or cleaned_line.startswith("**"):
                continue

            # Split only lines that may contain factual evidence.
            segments = re.split(
                r"(?<=[.!?])\s+",
                cleaned_line
            )

            for segment in segments:
                cleaned = segment.strip()

                if len(cleaned) < 15:
                    continue

                lowered = cleaned.lower()

                if "disclaimer" in lowered:
                    continue

                if "research prototype" in lowered:
                    continue

                if "consult a licensed healthcare provider" in lowered:
                    continue

                if "medical diagnosis" in lowered:
                    continue

                if "clinical prognosis" in lowered:
                    continue

                if "prescription recommendations" in lowered:
                    continue

                if re.fullmatch(
                    r"\[(?:Document:\s*Chunk\s*\d+|Graph Relationship)\]",
                    cleaned,
                    re.IGNORECASE
                ):
                    continue

                claims.append(cleaned)

        return claims

    def extract_citations(self, text: str) -> List[str]:
        """Extract document and graph citation labels."""

        pattern = re.compile(
            r"\[(?:Document:\s*Chunk\s*\d+|Graph Relationship)\]",
            re.IGNORECASE
        )

        return list(dict.fromkeys(pattern.findall(text)))

    def _extract_meaningful_words(self, text: str) -> List[str]:
        """Extract normalized words for lexical comparison."""

        words = re.findall(
            r"\b[A-Za-z0-9_]{3,}\b",
            text.lower()
        )

        return [
            word for word in words
            if word not in self.STOPWORDS
        ]

    def verify_answer(
        self,
        answer: str,
        secure_context: str
    ) -> Dict[str, Any]:
        """
        Estimate evidence coverage using lexical overlap.

        Word overlap does not prove semantic or clinical correctness.
        """

        claims = self.split_into_claims(answer)
        citations = self.extract_citations(answer)

        if not claims:
            return {
                "verification_status": "UNVERIFIED",
                "verification_method": "LEXICAL_OVERLAP_HEURISTIC",
                "evidence_coverage_score": 0.0,
                "total_claims": 0,
                "supported_claims": 0,
                "unsupported_claims": [],
                "claim_results": [],
                "citations_found": citations,
                "citation_count": len(citations),
                "summary": (
                    "No factual claims were identified for "
                    "evidence-coverage assessment."
                )
            }

        context_words = set(
            self._extract_meaningful_words(secure_context)
        )

        supported_count = 0
        unsupported_claims = []
        claim_results = []

        for claim in claims:
            claim_words = self._extract_meaningful_words(claim)

            if not claim_words:
                claim_results.append({
                    "claim": claim,
                    "status": "UNVERIFIED",
                    "overlap_score": 0.0
                })
                continue

            matched_words = [
                word for word in claim_words
                if word in context_words
            ]

            overlap_score = round(
                len(matched_words) / len(claim_words),
                2
            )

            if overlap_score >= 0.50:
                supported_count += 1
                claim_status = "LEXICALLY_SUPPORTED"
            else:
                unsupported_claims.append(claim)
                claim_status = "INSUFFICIENT_LEXICAL_EVIDENCE"

            claim_results.append({
                "claim": claim,
                "status": claim_status,
                "overlap_score": overlap_score
            })

        coverage_score = round(
            supported_count / len(claims),
            2
        )

        if coverage_score >= 0.85:
            status = "FULLY_SUPPORTED"
        elif coverage_score >= 0.50:
            status = "PARTIALLY_SUPPORTED"
        else:
            status = "UNSUPPORTED"

        return {
            "verification_status": status,
            "verification_method": "LEXICAL_OVERLAP_HEURISTIC",
            "evidence_coverage_score": coverage_score,
            "total_claims": len(claims),
            "supported_claims": supported_count,
            "unsupported_claims": unsupported_claims,
            "claim_results": claim_results,
            "citations_found": citations,
            "citation_count": len(citations),
            "summary": (
                f"{supported_count} of {len(claims)} candidate factual "
                f"statements met the lexical overlap threshold. "
                f"Evidence coverage: {int(coverage_score * 100)}%. "
                "This score does not establish semantic or clinical correctness."
            )
        }


# Singleton instance
verification_service = AnswerVerificationService()

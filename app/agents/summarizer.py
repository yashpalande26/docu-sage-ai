# app/agents/summarizer.py
import os
from typing import List, Dict, Any, Tuple

class Summarizer:
    def __init__(self):
        self.enabled = bool(os.getenv("GEMINI_API_KEY"))
        self.model = None
        if self.enabled:
            try:
                import google.generativeai as genai
                genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
                model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
                self.model = genai.GenerativeModel(model_name)
                # print(f"[Summarizer] Initialized Gemini model: {model_name}")
            except Exception:
                self.enabled = False
                self.model = None

    def rewrite_reasoning(
        self,
        *,
        recommendation: str,
        offers: List[Dict[str, Any]],
        baseline: str,
        query: str
    ) -> Tuple[str, bool]:
        """
        Returns (final_text, used_gemini).
        If Gemini is unavailable or errors, returns (baseline, False).
        """
        if not self.enabled or not self.model:
            return baseline, False

        prompt = f"""
Rewrite the reasoning in 2–4 sentences, grounded ONLY in the provided offers.

User query:
{query}

Chosen supplier: {recommendation}

Offers (JSON):
{offers}

Rules:
- Do NOT invent facts or numbers: only use fields present in 'offers'.
- Emphasize trade-offs (price, delivery, terms, risk) and constraints if relevant.
- Be crisp, professional, and readable to a business stakeholder.

Baseline reasoning (for context):
{baseline}
"""

        try:
            resp = self.model.generate_content(prompt)
            text = (resp.text or "").strip()
            if not text:
                return baseline, False
            return text, True
        except Exception:
            return baseline, False
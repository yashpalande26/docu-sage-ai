import os
from typing import Dict, Optional

class IntentWeighter:
    """
    Uses Gemini to infer decision intent from the natural-language query and
    maps it to numeric weights for the evaluator.

    Intents:
      - balanced
      - lowest_price
      - fastest_delivery
      - low_risk
    """

    def __init__(self):
        self.enabled = bool(os.getenv("GEMINI_API_KEY"))
        self.model = None
        if self.enabled:
            try:
                import google.generativeai as genai
                genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
                model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
                self.model = genai.GenerativeModel(model_name)
            except Exception:
                # If anything goes wrong, just disable and fall back to None
                self.enabled = False
                self.model = None

    def _classify_intent(self, query: str) -> str:
        """
        Ask Gemini to classify the query into one of:
          balanced, lowest_price, fastest_delivery, low_risk
        """
        if not self.enabled or not self.model:
            return "balanced"

        prompt = f"""
You are an intent classifier for supplier selection.

Classify this user query into EXACTLY ONE of the following intents:
- balanced
- lowest_price
- fastest_delivery
- low_risk

Return only the intent word, nothing else.

User query:
{query}
"""

        try:
            resp = self.model.generate_content(prompt)
            text = (resp.text or "").strip().lower()
        except Exception:
            return "balanced"

        # Very simple parsing – look for one of the known labels
        for label in ["lowest_price", "fastest_delivery", "low_risk", "balanced"]:
            if label in text:
                return label
        return "balanced"

    def infer_weights(self, query: str) -> Optional[Dict[str, float]]:
        """
        For a given query, return a weights dict:
          { "price": ..., "delivery": ..., "terms": ..., "risk": ... }
        or None if intent inference is disabled.
        """
        if not self.enabled or not self.model:
            return None

        intent = self._classify_intent(query)
        print(f"[intent] detected: {intent}")

        # weights per intent 

        if intent == "fastest_delivery":
            # Delivery dominates, risk is ignored (0.0) so Premier can win
            weights = {
                "price": 0.10,
                "delivery": 0.85,
                "terms": 0.05,
                "risk": 0.00,
            }
        elif intent == "lowest_price":
            weights = {
                "price": 0.70,
                "delivery": 0.15,
                "terms": 0.05,
                "risk": 0.10,
            }
        elif intent == "low_risk":
            weights = {
                "price": 0.20,
                "delivery": 0.20,
                "terms": 0.10,
                "risk": 0.50,
            }
        else:  # "balanced" or fallback
            weights = {
                "price": 0.25,
                "delivery": 0.25,
                "terms": 0.25,
                "risk": 0.25,
            }

        # Normalise just in case
        total = sum(weights.values())
        if total > 0:
            weights = {k: v / total for k, v in weights.items()}

        print(f"[intent] weights used: {weights}")
        return weights
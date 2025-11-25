from typing import List, Dict, Any, Optional

def _parse_net_days(terms: Optional[str]) -> Optional[int]:
    if not terms:
        return None
    import re
    m = re.search(r'(\d+)', terms)
    return int(m.group(1)) if m else None

def _score_offer(meta: Dict[str, Any], constraints: Dict[str, Any]) -> float:
    """
    Flexible weighted scoring system:
     - Supports optional 'weights' dict in constraints (price, delivery, terms, risk).
    Example:
      {"price": 0.7, "delivery": 0.15, "terms": 0.05, "risk": 0.1}
      - Lower price  → better (weighted by w_price)
      - Shorter delivery time → better (weighted by w_delivery)
        > Adds +2 days if delivery is in business days for fair comparison
      - Longer payment terms (Net 60 > Net 30) → better (weighted by w_terms)
      - Risk handling (weighted by w_risk):
        > "Low Risk" adds bonus
        > "High Risk" subtracts penalty
      - Delivery constraint:
        > If offer.delivery_days > max_delivery_days → strong negative penalty
      - Final score = weighted sum of all normalized criteria
    """
    # Default weights
    w = (constraints.get("weights") or {})
    w_price    = float(w.get("price",    0.40))
    w_delivery = float(w.get("delivery", 0.35))
    w_terms    = float(w.get("terms",    0.10))
    w_risk     = float(w.get("risk",     0.15))

    score = 0.0

    # Price
    price = meta.get("unit_price")
    if isinstance(price, (int, float)):
        score += (1.0 / (1.0 + float(price))) * w_price

    # Delivery (add +2 if business days)
    days = meta.get("delivery_days")
    if isinstance(days, int):
        adj = days + (2 if meta.get("delivery_is_business_days") else 0)
        score += (1.0 / (1.0 + adj)) * w_delivery

    # Payment terms
    net = _parse_net_days(meta.get("payment_terms"))
    if isinstance(net, int):
        score += (min(net, 90) / 90.0) * w_terms

    # Risk
    risk = (meta.get("risk_assessment") or "").lower()
    if "high" in risk:
        score -= 0.15 * (w_risk / 0.15)  # keep relative impact
    elif "low" in risk:
        score += 0.10 * (w_risk / 0.15)

    # Constraint: max_delivery_days
    max_dd = constraints.get("max_delivery_days")
    if isinstance(days, int) and isinstance(max_dd, int):
        if days > max_dd:
            score -= 0.50  # hard penalty

    return score

class EvaluatorAgent:
    """Compares retrieved offers by criteria and selects the best supplier."""
    def evaluate(self, retrieved: List[Dict[str, Any]], constraints: Dict[str, Any]) -> Dict[str, Any]:
        if not retrieved:
            return {"recommendation": None, "reasoning": "No relevant offers were found for the query.", "offers_evaluated": []}

        desired = constraints.get("desired_size")  
        filtered = []
        for r in retrieved:
            meta = r.get("meta", {})
            if desired is not None:
                if meta.get("diameter_mm") != desired:
                    continue  # skip offers with a different bolt size
            filtered.append(r)
        
        if not filtered:
            filtered = retrieved

        scored = []
        for r in filtered:
            meta = r.get("meta", {})
            s = _score_offer(meta, constraints)
            scored.append((s, meta))

        scored.sort(key=lambda x: x[0], reverse=True)
        best_score, best_meta = scored[0]

        offers_list = []
        for s, m in scored:
            offers_list.append({
                "supplier": m.get("supplier"),
                "item": m.get("item"),
                "unit_price": m.get("unit_price"),
                "delivery_days": m.get("delivery_days"),
                "payment_terms": m.get("payment_terms"),
                "risk_assessment": m.get("risk_assessment"),
                "score": round(s, 4)
            })

        reason_bits = []
        if best_meta.get("unit_price") is not None:
            reason_bits.append(f"price ${best_meta['unit_price']}")
        if best_meta.get("delivery_days") is not None:
            reason_bits.append(f"delivery {best_meta['delivery_days']} days")
        if best_meta.get("payment_terms"):
            reason_bits.append(f"terms {best_meta['payment_terms']}")
        if best_meta.get("risk_assessment"):
            reason_bits.append(best_meta["risk_assessment"])

        reasoning = "Selected the supplier with the best overall balance of " + ", ".join(reason_bits) + \
                    ". Constraints (if any) were applied to penalize offers that miss them."

        return {
            "recommendation": best_meta.get("supplier"),
            "reasoning": reasoning,
            "offers_evaluated": offers_list
        }
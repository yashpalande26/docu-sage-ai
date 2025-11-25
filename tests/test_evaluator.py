# import the EvaluatorAgent and build small "retrieved" samples
# that look like what the retriever returns (id, text, meta).
from app.agents.evaluator import EvaluatorAgent

def _retrieved_from_meta(meta):
    """Helper: wrap a meta dict in the shape returned by retriever."""
    return [{"id": "x", "text": "", "meta": meta}]

def test_evaluator_prefers_quickfix_over_premier():
    """
    Given the two offers parsed earlier, evaluator should prefer QuickFix because
    of lower risk, despite Premier being cheaper/faster.
    """
    evaluator = EvaluatorAgent()

    quickfix = {
        "supplier": "QuickFix",
        "item": "10mm steel bolt",
        "unit_price": 0.75,
        "delivery_days": 10,
        "delivery_is_business_days": True,
        "payment_terms": "Net 45",
        "risk_assessment": "Low Risk (reliable supplier)",
    }
    premier = {
        "supplier": "Premier Metals",
        "item": "10mm steel bolt",
        "unit_price": 0.70,
        "delivery_days": 8,
        "delivery_is_business_days": False,
        "payment_terms": "Net 60",
        "risk_assessment": "High Risk (quality concerns)",
    }

    retrieved = _retrieved_from_meta(quickfix) + _retrieved_from_meta(premier)
    constraints = {"max_delivery_days": 10}
    result = evaluator.evaluate(retrieved, constraints)

    assert result["recommendation"] == "QuickFix"

    # also assert both offers are present with scores
    names = [o["supplier"] for o in result["offers_evaluated"]]
    assert "QuickFix" in names and "Premier Metals" in names


def test_evaluator_penalizes_delivery_constraint():
    """
    If we set a tight delivery constraint (e.g., 7 days), an offer with 10 days
    should get penalized heavily.
    """
    evaluator = EvaluatorAgent()

    # Two otherwise identical offers but different delivery days.
    a = {
        "supplier": "A",
        "item": "X",
        "unit_price": 1.00,
        "delivery_days": 10,
        "delivery_is_business_days": True,
        "payment_terms": "Net 30",
        "risk_assessment": "Low Risk",
    }
    b = {
        "supplier": "B",
        "item": "X",
        "unit_price": 1.00,
        "delivery_days": 6,
        "delivery_is_business_days": False,
        "payment_terms": "Net 30",
        "risk_assessment": "Low Risk",
    }

    retrieved = _retrieved_from_meta(a) + _retrieved_from_meta(b)

    # With max_delivery_days=7, supplier A (10 days) should be penalized.
    result = evaluator.evaluate(retrieved, {"max_delivery_days": 7})
    assert result["recommendation"] == "B"
# import the function we want to test.
# Because,I already created app/__init__.py and run pytest from project root,
# 'app' is an importable package.
from app.agents.extractor import extract_offers

# Using the same sample texts as the PDF.
QUICKFIX_TXT = """
Supplier QuickFix
Quotation:
QuickFix is currently running a promotion on their specialty fastening components. They offer the 10mm steel bolt (Product ID: SB-10) at a discounted rate of $0.75 per unit for orders over 1,000 units. Smaller orders are available at $0.85/unit. Due to high demand, delivery is estimated at 10 business days from order confirmation. Their standard payment terms are Net 45. Historically, our on-time delivery rate with this supplier is 95%.

Internal Note:
Reliable supplier with great quality and a long record of on-time delivery.
"""

PREMIER_TXT = """
Supplier Premier Metals
Quotation:
Premier Metals now offers specialty fastening components. We quote the 10mm steel bolt (Product ID: SB-10) at a competitive rate of $0.70 per unit for orders over 500 units. We guarantee delivery within 8 calendar days. We offer standard Net 60 terms.

Internal Note:
Had major quality issues with their stock last year. The fixtures didn't meet specifications and caused production delays. Be cautious with this supplier; high risk.
"""


def test_quickfix_extraction():
    """
    This verifies the extractor finds the correct fields for QuickFix:
    - supplier
    - item
    - unit_price (decimal)
    - delivery_days and business/calendar flag
    - payment_terms
    - risk_assessment (low risk)
    """
    offer = extract_offers(QUICKFIX_TXT)
    assert offer["supplier"] == "QuickFix"
    assert "10mm steel bolt" in offer["item"].lower()
    assert offer["unit_price"] == 0.75
    assert offer["delivery_days"] == 10
    assert offer["delivery_is_business_days"] is True
    assert offer["payment_terms"] == "Net 45"
    assert "low risk" in (offer["risk_assessment"] or "").lower()


def test_premier_extraction():
    """
    Same checks for Premier Metals; especially risk should be 'High'.
    """
    offer = extract_offers(PREMIER_TXT)
    assert offer["supplier"] == "Premier Metals"
    assert "10mm steel bolt" in offer["item"].lower()
    assert offer["unit_price"] == 0.70
    assert offer["delivery_days"] == 8
    # For Premier the text says "8 calendar days" -> business flag should be False
    assert offer["delivery_is_business_days"] is False
    assert offer["payment_terms"] == "Net 60"
    assert "high risk" in (offer["risk_assessment"] or "").lower()
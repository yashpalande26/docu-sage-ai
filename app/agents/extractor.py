import re
from typing import Optional, Dict


# Regex helpers (robust)
# Prefer prices that have decimals and mention "unit"
PRICE_UNIT_RE = re.compile(
    r'(?:(?P<curr>[$€£])\s*)?(?P<price>\d+\.\d+)\s*(?:/|per)?\s*unit',
    re.IGNORECASE
)

# Fallback: any decimal-looking price, but avoid IDs like "SB-10" (no decimal) and plain integers (e.g., "10 days")
PRICE_DECIMAL_RE = re.compile(
    r'(?:(?P<curr>[$€£])\s*)?(?P<price>\d+\.\d+)\b',
    re.IGNORECASE
)

DELIVERY_RE = re.compile(
    r'(?P<days>\d+)\s*(?P<kind>business|calendar)?\s*days?',
    re.IGNORECASE
)

TERMS_RE = re.compile(r'net\s*(?P<net>\d+)', re.IGNORECASE)

# e.g., "10mm steel bolt", "8 mm drill bit"
ITEM_RE = re.compile(
    r'(\d+\s*mm\s+[a-z][a-z0-9]*(?:\s+[a-z][a-z0-9]*)*)',
    re.IGNORECASE
)

SUPPLIER_LINE_RE = re.compile(r'^\s*Supplier\s+(?P<name>.+)$', re.IGNORECASE)


# Field finders
def _find_diameter_mm(text: str) -> int | None:
    m = re.search(r'(\d+)\s*mm', text.lower())
    return int(m.group(1)) if m else None

def _find_supplier(text: str) -> Optional[str]:
    for line in text.splitlines():
        m = SUPPLIER_LINE_RE.match(line.strip())
        if m:
            return m.group("name").strip()
    return None

def _find_item(text: str) -> Optional[str]:
    m = ITEM_RE.search(text)
    return m.group(1).strip() if m else None

def _find_price(block: str) -> Optional[Dict]:
    # 1) Best: explicit unit price with decimals
    m = PRICE_UNIT_RE.search(block)
    if m:
        return {
            "unit_price": float(m.group("price")),
            "currency": m.group("curr") or "$"
        }
    # 2) Fallback: any decimal-looking price (avoid SB-10 etc. since that has no decimal)
    m = PRICE_DECIMAL_RE.search(block)
    if m:
        return {
            "unit_price": float(m.group("price")),
            "currency": m.group("curr") or "$"
        }
    return None

def _find_delivery(block: str) -> Optional[Dict]:
    m = DELIVERY_RE.search(block)
    if not m:
        return None
    kind = m.group("kind") or ""
    return {
        "delivery_days": int(m.group("days")),
        "delivery_is_business_days": ("business" in kind.lower())
    }

def _find_terms(block: str) -> Optional[str]:
    m = TERMS_RE.search(block)
    return f"Net {m.group('net')}" if m else None

def _risk_from_note(note: str) -> Optional[str]:
    s = note.lower()
    # High-risk cues
    if any(x in s for x in [
        "high risk", "be cautious", "quality issue", "quality issues",
        "didn't meet specifications", "production delays", "poor quality"
    ]):
        return "High Risk (quality concerns)"
    # Low-risk cues
    if any(x in s for x in [
        "reliable", "on-time", "on time", "95% on-time", "95% on time",
        "great quality", "long record"
    ]):
        return "Low Risk (reliable supplier)"
    return None


# Main extraction

def extract_offers(doc_text: str) -> Dict:
    """
    Return a single structured offer for this quotation text.
    Fields required: supplier, item, unit price, delivery time, payment terms (+ risk/internal note).
    """
    supplier = _find_supplier(doc_text) or "Unknown Supplier"
    item = _find_item(doc_text) or "Unknown Item"

    # scan each non-empty line/paragraph
    blocks = [b.strip() for b in doc_text.split("\n") if b.strip()]

    unit_price, currency = None, "$"
    delivery_days, delivery_is_business_days = None, True
    payment_terms, risk_assessment = None, None

    for b in blocks:
        # Price
        p = _find_price(b)
        if p and unit_price is None:
            unit_price = p["unit_price"]
            currency = p["currency"]

        # Delivery
        d = _find_delivery(b)
        if d and delivery_days is None:
            delivery_days = d["delivery_days"]
            delivery_is_business_days = d["delivery_is_business_days"]

        # Terms
        t = _find_terms(b)
        if t and payment_terms is None:
            payment_terms = t

        # Risk (from any "Internal Note" or descriptive sentence)
        if "internal note" in b.lower() or "note:" in b.lower():
            risk_assessment = _risk_from_note(b) or risk_assessment
        else:
            # fallback: detect risk cues anywhere
            risk_assessment = _risk_from_note(b) or risk_assessment

    diam = _find_diameter_mm(item or doc_text)

    return {
        "supplier": supplier,
        "item": item,
        "unit_price": unit_price,
        "currency": currency,
        "delivery_days": delivery_days,
        "delivery_is_business_days": delivery_is_business_days,
        "payment_terms": payment_terms,
        "risk_assessment": risk_assessment,
        "raw_snippet": doc_text[:1000],
        "diameter_mm": diam
    }
import os
import json
import requests
import streamlit as st

# Page setup
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="Supplier Quotation RAG", page_icon="🧠", layout="wide")

# Minimal styling
st.markdown("""
    <style>
      /* Hide Streamlit default menu/footer for a cleaner look */
      #MainMenu {visibility: hidden;}
      footer {visibility: hidden;}
      header {visibility: hidden;}

      .badge {
        display: inline-block;
        padding: 2px 8px;
        font-size: 11px;
        border-radius: 999px;
        background-color: #EEF2FF;
        color: #3730A3;
        margin-left: 6px;
      }
      .section-title {
        font-weight: 600;
        font-size: 1.05rem;
        margin-bottom: 0.25rem;
      }
      .subtle {
        color: #6b7280;
        font-size: 0.9rem;
      }
    </style>
""", unsafe_allow_html=True)

st.markdown("<h2>Supplier Quotation RAG</h2>", unsafe_allow_html=True)
st.caption(f"Backend: {API_URL}")

# Sidebar: Upload 
st.sidebar.header("Upload quotations (.txt)")
uploaded_files = st.sidebar.file_uploader(
    "Select one or more plain-text files",
    type=["txt"],
    accept_multiple_files=True
)
if st.sidebar.button("Ingest uploads"):
    if not uploaded_files:
        st.sidebar.warning("Please choose at least one .txt file.")
    else:
        ingested, errors = [], []
        for f in uploaded_files:
            try:
                files = {"quotation": (f.name, f.getvalue(), "text/plain")}
                r = requests.post(f"{API_URL}/upload", files=files, timeout=30)
                if r.ok:
                    ingested.append(r.json())
                else:
                    errors.append((f.name, r.text))
            except Exception as e:
                errors.append((f.name, str(e)))

        if ingested:
            st.sidebar.success(f"Ingested {len(ingested)} file(s).")
            with st.sidebar.expander("Details"):
                st.sidebar.json(ingested)
        if errors:
            st.sidebar.error(f"{len(errors)} file(s) failed.")
            with st.sidebar.expander("Error details"):
                for name, err in errors:
                    st.sidebar.write(f"**{name}**")
                    st.sidebar.code(err)

st.sidebar.markdown("---")
st.sidebar.header("Decision priority")

priority_mode = st.sidebar.selectbox(
    "How should the system prioritize?",
    [
        "Let query decide",         
        "Balanced",
        "Lowest Price",
        "Fastest Delivery",
        "Reliability / Low Risk",
        "Custom",
    ],
    index=0,
)

PRESET_WEIGHTS = {
    "Balanced":              {"price": 0.25, "delivery": 0.25, "terms": 0.25, "risk": 0.25},
    "Lowest Price":          {"price": 0.70, "delivery": 0.15, "terms": 0.05, "risk": 0.10},
    "Fastest Delivery":      {"price": 0.15, "delivery": 0.70, "terms": 0.10, "risk": 0.05},
    "Reliability / Low Risk":{"price": 0.25, "delivery": 0.20, "terms": 0.10, "risk": 0.45},
}

def normalize_weights(w: dict) -> dict:
    total = sum(w.values())
    return {k: (v / total if total > 0 else 0.0) for k, v in w.items()}

# Main: Query
st.markdown('<div class="section-title">Query</div>', unsafe_allow_html=True)
query = st.text_area(
    "Describe what you need",
    placeholder="e.g., I need 10mm steel bolts for a large order (over 1,000 units). Which supplier should I use?",
    height=100,
    label_visibility="collapsed"
)

c1, c2 = st.columns(2)
with c1:
    use_delivery_constraint = st.checkbox("Set a max delivery (days)?", value=False)
with c2:
    max_days = st.number_input(
        "Max delivery days",
        min_value=1, max_value=60, value=10, step=1,
        disabled=not use_delivery_constraint
    )

# Weights UI 
st.markdown('<div class="section-title">Weights</div>', unsafe_allow_html=True)
weights = None  # default: no numeric weights > let query drive priorities

if priority_mode == "Let query decide":
    st.caption("No numeric weights.")

elif priority_mode in PRESET_WEIGHTS:
    weights = PRESET_WEIGHTS[priority_mode]
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        p = st.number_input("Price", 0.0, 1.0, float(weights["price"]), 0.05)
    with c2:
        d = st.number_input("Delivery", 0.0, 1.0, float(weights["delivery"]), 0.05)
    with c3:
        t = st.number_input("Terms", 0.0, 1.0, float(weights["terms"]), 0.05)
    with c4:
        r = st.number_input("Risk", 0.0, 1.0, float(weights["risk"]), 0.05)
    weights = normalize_weights({"price": p, "delivery": d, "terms": t, "risk": r})

elif priority_mode == "Custom":
    st.caption("Adjust the sliders. Set all to 0 to omit weights.")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        p = st.number_input("Price", 0.0, 1.0, 0.0, 0.05)
    with c2:
        d = st.number_input("Delivery", 0.0, 1.0, 0.0, 0.05)
    with c3:
        t = st.number_input("Terms", 0.0, 1.0, 0.0, 0.05)
    with c4:
        r = st.number_input("Risk", 0.0, 1.0, 0.0, 0.05)
    s = p + d + t + r
    weights = normalize_weights({"price": p, "delivery": d, "terms": t, "risk": r}) if s > 0 else None

st.markdown("---")
ask = st.button("Ask")

if ask:
    if not query.strip():
        st.warning("Please enter a query.")
    else:
        payload = {"query": query.strip()}
        if use_delivery_constraint:
            payload["max_delivery_days"] = int(max_days)
        if weights is not None:
            payload["weights"] = weights


        with st.spinner("Processing..."):
            try:
                r = requests.post(f"{API_URL}/query", json=payload, timeout=60)
                r.raise_for_status()
                data = r.json()
            except Exception as e:
                st.error(f"Request failed: {e}")
                data = None

        if data:
            rec = data.get("recommendation")
            reason = data.get("reasoning")
            source = data.get("reasoning_source", "baseline").upper()
            offers = data.get("offers_evaluated", [])
            retrieved_count = data.get("retrieved_count")

            if rec:
                st.success(f"Recommended supplier: {rec}")
            else:
                st.warning("No recommendation returned.")

            if retrieved_count is not None:
                st.caption(f"Retrieved {retrieved_count} document(s).")

            st.markdown(f'<div class="section-title">Reasoning <span class="badge">{source}</span></div>', unsafe_allow_html=True)
            st.write(reason or "—")

            if offers:
                try:
                    offers_sorted = sorted(offers, key=lambda x: x.get("score", 0), reverse=True)
                except Exception:
                    offers_sorted = offers

                st.markdown('<div class="section-title">Offers evaluated</div>', unsafe_allow_html=True)
                st.dataframe(offers_sorted, use_container_width=True)
            else:
                st.info("No offers were evaluated. Upload quotations to begin.")
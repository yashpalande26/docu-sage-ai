import re
from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
from app.storage.vector_store import VectorStore
from app.agents.extractor import extract_offers
from app.agents.retriever import RetrieverAgent
from app.agents.evaluator import EvaluatorAgent
from app.agents.summarizer import Summarizer
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Supplier Quotation RAG")
vs = VectorStore()
retriever = RetrieverAgent(vs)
evaluator = EvaluatorAgent()
summarizer = Summarizer()


class QueryBody(BaseModel):
    query: str
    max_delivery_days: int | None = None
    weights: dict | None = None 

def _desired_size(query: str) -> int | None:
    m = re.search(r'(\d+)\s*mm', query.lower())
    return int(m.group(1)) if m else None

@app.post("/upload")
async def upload(quotation: UploadFile = File(...)):
    text = (await quotation.read()).decode("utf-8", errors="ignore")
    offer = extract_offers(text)

    doc = (
        f"{offer['supplier']}\n"
        f"{offer['item']}\n"
        f"price:{offer['unit_price']}{offer['currency']}\n"
        f"delivery:{offer['delivery_days']} days\n"
        f"terms:{offer['payment_terms']}\n"
        f"risk:{offer['risk_assessment']}\n\n"
        f"{offer['raw_snippet']}"
    )

    vs.add_one(doc, meta=offer)
    return {"status": "ingested", "supplier": offer["supplier"], "item": offer["item"]}

@app.post("/query")
async def query(body: QueryBody):
    desired = _desired_size(body.query)
    constraints = {
        "max_delivery_days": body.max_delivery_days,
        "weights": getattr(body, "weights", None),
        "desired_size": desired,
    }
    retrieved = retriever.retrieve(body.query, k=8, desired_size=desired)
    result = evaluator.evaluate(retrieved, constraints)

    final_reasoning, used_gemini = summarizer.rewrite_reasoning(
        recommendation=result["recommendation"],
        offers=result["offers_evaluated"],
        baseline=result["reasoning"],
        query=body.query
    )

    return {
        "recommendation": result["recommendation"],
        "reasoning": final_reasoning,
        "reasoning_source": "gemini" if used_gemini else "baseline",
        "offers_evaluated": result["offers_evaluated"]
    }
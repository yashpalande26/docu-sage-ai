Supplier Quotation RAG System

This project implements a multi-agent Retrieval-Augmented Generation (RAG) system for supplier quotation analysis. It automatically extracts, evaluates, and ranks supplier offers from plain-text quotations based on key factors such as price, delivery, payment terms, and risk level.

1. System Overview

The system assists buyers in selecting the most suitable supplier by analyzing unstructured quotation text files. It combines rule-based evaluation with an optional Gemini language model for clear and concise reasoning.

Main functions include:
- Extraction: Reads supplier quotations and identifies supplier name, item, price, delivery time, payment terms, and reliability or risk.
- Storage: Converts extracted quotations into vector embeddings and stores them in a local Chroma vector database for semantic search.
- Retrieval: Finds the most relevant quotations for a user query using vector similarity search.
- Evaluation: Scores offers using transparent rules that reward low prices, faster delivery, longer payment terms, and lower risk. The user can also provide custom weights.
- Summarization: Optionally refines the reasoning text using the Google Gemini API to make it more concise and business-friendly.

2. System Components and Agent Roles

ExtractorAgent - Extracts structured information from unstructured text.
RetrieverAgent - Retrieves the top relevant quotations from the vector store.
EvaluatorAgent - Applies scoring logic to rank suppliers.
SummarizerAgent - Rewrites the reasoning using Gemini for readability.

These agents interact through a FastAPI backend. Two main endpoints are provided:
- POST /upload : Upload one or more plain-text quotation files.
- POST /query : Submit a query to evaluate and compare supplier offers.

A Streamlit frontend is used for uploading files, setting weights, and viewing results.

3. Technology Stack

Programming Language: Python
Backend Framework: FastAPI
Frontend: Streamlit
Vector Store: ChromaDB
Embeddings: Sentence-Transformers
LLM Integration: Google Gemini API
Containerization: Docker and Docker Compose

4. Setup and Usage

Step 1: Clone the repository
git clone https://github.com/yashpalande26/quotation-rag.git
cd quotation-rag-system

Step 2: Create environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

Step 3: Add environment variables
Create a .env file in the root directory:
GEMINI_API_KEY=your_api_key_here

Step 4: Run the application
Option A: Run locally
uvicorn app.main:app --reload
Open the browser at http://127.0.0.1:8000/docs

Then in another terminal:
streamlit run ui/streamlit_app.py
Frontend runs at http://127.0.0.1:8501

Option B: Run with Docker
docker compose up --build
Backend runs at http://localhost:8000
Frontend runs at http://localhost:8501

5. Example Queries and Expected Results

Example 1: Balanced decision
Query: I need 10mm steel bolts for a large order (over 1,000 units). Which supplier should I use?
Expected Result: Recommended supplier is QuickFix, based on an overall balance of reliability, price, and delivery.
Note: Uses default balanced weights (no manual weights provided).

Example 2: Fastest delivery
Query: I need 10mm steel bolts urgently for an ongoing job. Delivery speed is the top priority; price is less important.
Expected Result: Recommended supplier is Premier Metals, offering the fastest delivery (8 days) despite higher risk.
Tip: You can set max_delivery_days = 8 in the query or enable “Set a max delivery (days)” in the UI to prioritize speed.

Example 3: Lowest price (using custom weights)
Query: We are running on a tight budget and need 10mm steel bolts. Price is the main concern. Delivery up to 20 days is acceptable.
Expected Result: Recommended supplier is SteelPro, providing the lowest unit price and acceptable delivery time.
Tip: In the UI, select “Lowest Price” preset or set weights as
{"price": 0.70, "delivery": 0.15, "terms": 0.05, "risk": 0.10}.

Example 4: Size-specific filtering (13mm)
Query: We need 13mm steel bolts for a repair job. Recommend the best supplier.
Expected Result: Recommended supplier is BoltWorks Industrial, since it offers the correct 13mm size while others list 10mm bolts.
Note: The system automatically filters offers by diameter mentioned in the query. If no match is found, it falls back to all available offers.

6. Weight Configurations

The system supports user-defined weights for the following parameters:
- Price
- Delivery
- Payment Terms
- Risk

Examples of weight configurations:
Balanced: Price 0.4, Delivery 0.35, Terms 0.1, Risk 0.15
Fast Delivery: Price 0.15, Delivery 0.7, Terms 0.1, Risk 0.05
Lowest Price: Price 0.7, Delivery 0.15, Terms 0.05, Risk 0.1
Reliability Priority: Price 0.25, Delivery 0.25, Terms 0.1, Risk 0.4

7. Example Output

{
  "recommendation": "QuickFix",
  "reasoning": "QuickFix is selected for its strong reliability and reasonable delivery time. Although slightly more expensive, its low risk and consistent performance make it the preferred choice.",
  "offers_evaluated": [
    {
      "supplier": "QuickFix",
      "unit_price": 0.75,
      "delivery_days": 10,
      "payment_terms": "Net 45",
      "risk_assessment": "Low Risk (reliable supplier)"
    },
    {
      "supplier": "Premier Metals",
      "unit_price": 0.70,
      "delivery_days": 8,
      "payment_terms": "Net 60",
      "risk_assessment": "High Risk (quality concerns)"
    }
  ]
}

8. Known Limitations

- Evaluation logic is rule-based and not machine-learning driven.
- Risk and reliability are derived from simple keyword detection.
- Gemini summarization requires active API access.
- Vector storage is local (Chroma); can be extended to a cloud vector store.

9. Next Steps

- Use a production-grade database (e.g., PostgreSQL) to store supplier offers, embeddings, and query logs for scalability and persistence.
- Automate file ingestion using Airflow or Prefect to detect, extract, and index new quotation files directly into the system.
- Integrate supplier performance data (e.g, on-time delivery rate, quality score) to enhance scoring accuracy.
- Replace the current rule-based evaluation with a trained machine learning model based on historical supplier performance and decision outcomes.
- Add user authentication and role-based access control for secure multi-user usage.
- Improve observability with structured logging, performance metrics, and model monitoring dashboards.
- Deploy to a managed cloud environment such as Azure or GCP with containerized services and CI/CD automation for continuous updates.


10. Submission Information

Submitted by: Yash Palande
Submission for: Python Developer (Backend & AI Agents Focus)
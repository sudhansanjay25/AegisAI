# AegisAI
Enterprise AI Governance Platform

AegisAI is a real-time policy engine that intercepts, scores, and blocks data leaks from AI agents before they leave your network. By vectorizing outputs against a vault of confidential enterprise data, AegisAI uses an LLM judge to determine factual overlap and routes actions (allow, redact, human_review, block) dynamically.

**Sub-second scoring after warm-up makes AegisAI realistically viable as a synchronous gateway, not just an offline audit layer.** With Stage 1 (Vector Search) taking ~65ms and Stage 2 (Groq LLM Judge) taking ~1.0s, the engine can handle heavy concurrency—fully scoring 5 simultaneous requests in under 3 seconds total.

### Architecture
1. **Stage 1 (Vector Search):** We use a local `sentence-transformers` ONNX model (`all-MiniLM-L6-v2`) via `fastembed` to compute embeddings locally on the CPU (approx. 65ms latency). This compares incoming outputs to the secure vault (Postgres + pgvector).
2. **Stage 2 (LLM Judge):** If similarity > 0.25, the text and vault chunks are sent to Groq (`llama-3.3-70b-versatile`). Groq returns a strict JSON verdict (approx. 1.0s latency).
3. **Stage 3 (Policy Engine):** Aggregates a risk score and routes to `allow`, `human_review`, or `block` dynamically.
- **API URL:** `https://aegisai-31e9.onrender.com`
- **Dashboard:** [https://aegisai-31e9.onrender.com/dashboard](https://aegisai-31e9.onrender.com/dashboard)
- **Repo:** [https://github.com/sudhansanjay25/AegisAI](https://github.com/sudhansanjay25/AegisAI)

## Architecture
```text
[ Agent Output ] -> (1) Embedding & Similarity Search -> [ Top K Chunks ]
                                                               |
                                                               v
[ Policy Routing ] <- (3) Risk Aggregation <- (2) Groq LLM Fact Judge
 (Allow/Block)          (Score 0-100)           (Verdict & Confidence)
```

## Local Development
Requires Python 3.11+ and Postgres.
1. **Environment Variables:** Create a `.env` file with:
   - `GROQ_API_KEY=your_key`
   - `DATABASE_URL=postgresql+asyncpg://...`
2. **Install & Sync:** `uv sync`
3. **Run Locally:** `docker compose up --build` or `uv run uvicorn app.main:app --reload`

## Engineering Highlights

- **Strict Evidence Bar:** `redact` is intentionally NOT counted as a detection in `/v1/eval/run` — only `block` and `human_review` count. This holds the system to the strictest interception standard and ensures zero false positives.
- **Dual-Model Judge Cascade:** The judge runs on a resilient cascade. The primary `llama-3.3-70b-versatile` automatically fails over to `llama-3.1-8b-instant` on rate limits or transient errors. The `judge_model_used` field is recorded in every audit log entry for full traceability.
- **Fail-Closed Safety:** If both LLM models are unavailable, the system forces a guaranteed risk floor of `85.0`, ensuring a `block` action. Security is never compromised by infrastructure failures.
- **Durable Audit Trail:** Every scored output is persisted to PostgreSQL with full explainability metadata (matched document, matched facts, judge reasoning, model used). The dashboard and `/v1/alerts` API provide on-demand access.
- **Verified Performance:** Evaluated against 21 labeled test cases — Precision 1.0, Recall 0.7, False Positive Rate 0.0. Zero false positives across all normal and paraphrase test cases.

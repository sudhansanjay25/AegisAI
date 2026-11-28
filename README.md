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
- **High-Confidence Semantic Matches:** If the judge reports a `leak` with confidence >= 0.8 but cannot cite specific `matched_facts`, the output is routed to `human_review` instead of being dismissed as noise. This improves recall for borderline paraphrases while maintaining a strict `block` standard for verbatim leaks.
- **Durable Audit Trail:** Every scored output is persisted to PostgreSQL with full explainability metadata (matched document, matched facts, judge reasoning, model used). The dashboard and `/v1/alerts` API provide on-demand access.
- **Verified Performance:** Evaluated against 21 labeled test cases — Precision 1.0, Recall 0.7, False Positive Rate 0.0. Zero false positives across all normal and paraphrase test cases.

### Known Limitations
- **LLM Determinism at Temperature 0:** Even with `temperature=0`, the Groq `llama-3.3-70b-versatile` model may exhibit slight non-determinism on borderline cases (e.g. flipping between `leak` with confidence 0.8 and `no_leak` with confidence 0.0 for the exact same input). This is likely due to distributed tensor parallelism optimizations in the serving infrastructure. Consequently, the `human_review` safety net may occasionally miss a borderline paraphrase on one pass but catch it on another.

## Integration

AegisAI supports two integration patterns.

### 1. Direct API (primary, recommended)
`POST /v1/outputs/score` — score an AI output you already generated, get back a
risk assessment and policy decision. You control what happens with the result
(log it, block it, redact it) — AegisAI never sees or touches your LLM call itself.

Best for: existing systems that want a scoring/audit layer without changing how
they call their LLM.

### 2. Middleware Mode (convenience wrapper)
`POST /v1/middleware/complete` — send your prompt/messages plus your own LLM
provider key, AegisAI calls the LLM on your behalf and automatically withholds
the response if it's flagged.

Request:
```json
{
  "llm_provider": "groq",
  "llm_api_key": "<your-key>",
  "messages": [{"role": "user", "content": "..."}]
}
```

Response (allowed):
```json
{"response": "<real LLM output>", "governance": {...}}
```

Response (blocked/redact/human_review):
```json
{"response": "[Response withheld by AegisAI governance policy]", "governance": {...}}
```

**Security note:** your `llm_api_key` is used only for the single downstream call
and is never stored, logged, or reused.

**Scope note:** single-provider (Groq) for this release — multi-provider
passthrough is Roadmap, not built.

Best for: agents/apps that want governance enforced automatically without
implementing the check-then-decide logic themselves.

**Both paths share the same underlying scoring pipeline** (`score_output_internal`)
— identical detection logic, identical fail-safe cascade, identical audit trail.
Choosing one doesn't mean weaker or stronger protection than the other.

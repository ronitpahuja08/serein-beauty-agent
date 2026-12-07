# RAGtutor comparison and Serein improvements

Reference: https://github.com/Aadhar-Gupta-0/RAGtutor (public source reviewed 7 December 2026).
Inspected implementation: backend/rag/hybrid.py, graph.py, rag.py, dedup.py,
backend/eval/retrieval_eval.py, run_eval.py and README.md. This is a code review,
not a live quality or security audit of the friend's deployed application.

RAGtutor uses semantic retrieval from persistent Chroma plus keyword BM25 fused
by reciprocal rank fusion. LangGraph grades retrieved evidence and can rewrite a
query for up to three retrieval attempts. Its answer path can repair citations
once and verifies that citation identifiers point to retrieved passages. This
identifier check alone does not establish factual entailment. It has labelled
retrieval/decline evaluation and separates manual correctness assessment.
Serein has a smaller, attributed health-guidance corpus, catalogue matching,
medical boundaries, lexical/numeric grounding and both web and Streamlit clients.
Its NumPy index is sufficient for the current 44 guidance chunks. Switching to
Chroma/LangGraph does not itself improve factual accuracy.

Implemented independently using the standard algorithms (no source code copied):
1. BM25 + rank fusion reranks semantically eligible passages only. Existing
   model-specific thresholds and unsupported policy remain gates. The strongest
   semantic match stays first. Duplicate text is removed; remaining evidence
   prioritises at most two passages per source URL before returning to that URL.
2. OpenAI answers failing the existing grounding check may receive one bounded
   rewrite from the same evidence. The rewrite is checked again. Failure returns
   a source excerpt; no threshold is loosened. No extra grader or unconstrained
   multi-turn agent calls are introduced. One repair may consume an extra call.
3. Streamlit Sources now displays actual evidence passages, publisher/chunk IDs,
   and retrieval method when available. This is attached to answers, not a
   separate reference-only project overview dashboard.
4. iPhone project retains public automatic connection and improves connection
   messaging. Latest branding is prepared as the app icon.

Evaluation: evaluation/evidence-reranking.json compares the unchanged semantic
ranking with the new reranking using saved local nomic vectors and 59 existing
queries. Supported hits remain 30/30 development and 12/12 additional; unsupported
rejection remains 17/17 including policy filtering. Mean distinct source pages
among supported-query evidence rises from 2.26 to 2.71. This measures diversity,
not answer quality. It is developer-authored local regression evidence, not an
independent or hosted OpenAI accuracy measurement. Added tests cover duplicate
removal, source diversity, repaired-answer validation, failure and near-deadline
behaviour. Final merged unit and frontend results are recorded in the handoff.

Not added: textbook content, a vector database migration, voice tutoring, an
unbounded agent loop, clinical diagnosis or unverified accuracy claims.

During implementation, upstream main added guidance_retrieval.py, bounded keyword
evidence expansion and web source passages. These changes are merged intact.
Guidance owns its own retry; backend repair is disabled when allow_excerpt=False
so the two retry mechanisms never multiply model calls. The direct shopping
generation path retains a single source-checked repair when time permits.

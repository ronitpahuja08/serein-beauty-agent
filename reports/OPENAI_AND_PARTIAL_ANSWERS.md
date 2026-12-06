# Acne question and optional OpenAI deployment

Screenshot failure: a mixed personal question (grade, acne marks, what to use,
intervals) got an all-or-nothing refusal. Guidance routing now asks retrieval and
generation for general acne self-care and post-acne dark spots, while explicitly
stating that acne grade and individual treatment intervals require assessment.
Stale shampoo category is cleared on the educational topic switch. This does not
confirm a diagnosis or invent a dosing regimen. No new medical records were added.
Source excerpts remain a labelled fallback when retrieval or generation fails.

OpenAI is now an optional server-side provider for embeddings, grounded answers,
consented photo observations and ingredient transcription. Uses Responses API,
store=false, gpt-4.1-mini default, text-embedding-3-small embeddings. These models
are configurable, and all generated guidance still passes source checks.

Hosting owner: add OPENAI_API_KEY, AI_PROVIDER=openai, OPENAI_MODEL=gpt-4.1-mini,
OPENAI_EMBED_MODEL=text-embedding-3-small to the Production Vercel environment and
redeploy. Keep SEREIN_SESSION_SECRET stable across provider changes so stored chat
tokens remain valid. Never paste keys into chat or commit them. Gemini can remain
configured; AI_PROVIDER=gemini switches back. OpenAI-only photo flows supported.

A $2 balance is a spending budget, not a quality level or an accuracy guarantee.
Do not spend it on image generation or embedding the entire catalogue by default.
Hosted/Streamlit cloud guidance uses the 44 guidance chunks. New embedding models
rebuild their vectors; old Gemini vectors are not reused for OpenAI queries.
Retrieval thresholds were tuned on the previous local model; independent OpenAI
retrieval calibration and factual answer evaluation remain outstanding. A failed
retrieval yields a clearly labelled source excerpt, not an unsupported answer.

Regression suite: 146 Python tests passed before final documentation-only edits,
including screenshot reproduction, stale-category reset, excerpt fallback,
OpenAI output/refusal/incomplete handling and embedding order/count validation.
Live OpenAI calls cannot be claimed without a configured server key and deployed
version. Existing Gemini behaviour is retained. No overall accuracy claim made.

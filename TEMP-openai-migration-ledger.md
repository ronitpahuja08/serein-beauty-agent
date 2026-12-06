# Serein provider migration

Objective: implement the user's requested OpenAI-key switch alongside the acne partial-answer fix.
Credential decision: user says their friend supplies the existing OpenAI key through hosting. No new key creation, disclosure or local secret writes.
Workloads: embeddings, grounded text generation, optional consented image observations and label transcription. Gemini and local Ollama retained.
Implementation: OpenAI Responses API and embedding endpoint; bounded output, store=false; source checks remain shared. Embedding caches identify model/provider. New provider vectors are rebuilt, never mixed with Gemini vectors.
Verification: mocked provider success, malformed, refusal and incomplete response cases; existing regression suite; public smoke checks after deployment when credentials available. No claim of improved accuracy without evaluation.

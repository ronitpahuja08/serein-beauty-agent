# Serein: five-minute presenter guide

Use the nine-slide `Serein_Final_Presentation.pptx`. The figures come from the prototype's developer-written tests. Open the deck on the presentation computer and rehearse the camera flow once.

## Suggested five-minute delivery

| Time | Slides | What to say |
|---|---|---|
| 0:00–0:35 | 1–2 | Introduce an Indian beauty shopper and the discovery, comparison and trust problems. State that the problem is a hypothesis, not a measured study result. |
| 0:35–1:05 | 3–4 | Explain the product concept, potential business model and three data categories. Distinguish hypothetical affiliate revenue from existing provider affiliate links. |
| 1:05–2:05 | 5–6 | Trace the system from Streamlit through routing, chunks, nomic embeddings, the NumPy index, retrieval and grounded generation. Explain why the index is rebuilt when the data changes. |
| 2:05–3:40 | 7 | Show a cited chat answer. Open Photo shopping guide and have a teammate take a picture or upload their backup photo. Select Dry skin and show the sourced moisturiser shortlist. The photo checks quality and the selected concern drives the options. Then show retailer search and explain variant verification. |
| 3:40–4:30 | 8 | Explain a harder retrieval failure and the separate image research results. Severe recall was 18/35 on the reused test set. |
| 4:30–5:00 | 9 | Close with catalogue expansion, price verification and customer validation as next steps. |

## Important technical explanations

- **Chunking:** guidance is packed by sentence up to 700 characters, overlapping by one sentence; product descriptions use 700 characters with 100-character overlap. A 36-setting sweep tied the chosen setup for best on a small developer-written set, which is not independent evidence.
- **Embeddings and storage:** Ollama's `nomic-embed-text` encodes document chunks and user questions. The app normalises vectors and stores them in `data/index.npz`, a local NumPy vector index, not an external vector database. A content digest triggers rebuilding after data/model changes.
- **Retrieval:** cosine similarity, top six, 0.65 relevance threshold, a 0.03 preferred-kind ranking boost and a 0.05 rare-term boost; rare exact-term matches may pass a 0.57 floor. Those thresholds are prototype settings, not guarantees of answerability.
- **Generation:** local Qwen 2.5 3B receives the question and numbered retrieved passages. Gemini is optional and was not live-tested. Citation and lexical support checks can filter sentences or fall back to an excerpt, but they do not prove correctness.
- **Safety and limits:** the harder test found expected sources for 17/20 answerable questions but only 4/10 unsupported queries were rejected at retrieval. This is not an end-to-end safety score. The image research is separate from recommendations and is not clinically validated.
- **Commerce:** recent search results come from PriceInIndia, a third party. Results can refer to different variants; the user selects and confirms matches, and the app ranks only eligible dated INR observations. Shipping, PIN-specific checkout conditions and final price are unknown. The chat route currently uses demo offers. Potential Serein referral revenue is a business hypothesis, not demonstrated revenue.

## Sources and project evidence

- Assessment brief: original user-provided end-term guidelines, pages 3–5; five minutes, 100 marks, including 50 for the RAG pipeline.
- [Open Beauty Facts](https://github.com/openfoodfacts/openbeautyfacts): community-contributed product information; review reuse terms.
- Educational sources: [AAD](https://www.aad.org/), [NHS](https://www.nhs.uk/) and [DermNet](https://dermnetnz.org/); individual links and checked dates appear in `data/guidance.json`.
- [PriceInIndia provider documentation](https://www.priceinindia.website/mcp): provider claims hourly refresh; confirm final price with the merchant.
- Project evidence: `data/retrieval_evaluation.json`, `data/chunk_sweep.json`, `TEST_REGISTER.md`, `research/IMAGE_RESEARCH.md`, `research/acne04_finetune_results.json` and `CASE_DRAFT.md`.

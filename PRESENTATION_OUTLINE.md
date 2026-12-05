# Five-minute presentation — outline

Deck: `Serein_Presentation.pptx` (9 slides; speaker notes on each slide carry the timings). Rebuild it with `presentation/build_deck.js`, which reads its numbers from the result files so slides and tests cannot drift apart.

| Time | Slide | Message |
|---|---|---|
| 0:00–0:20 | 1 · Serein | An assistant that cites its sources and says when it cannot answer. The business idea is a hypothesis. |
| 0:20–0:45 | 2 · Shoppers face three gaps | Variants, prices and claims. |
| 0:45–1:05 | 3 · What the assistant knows | 207 product records (72 India-tagged), 21 guidance passages, 330 chunks, 11 fictional offers. |
| 1:05–1:35 | 4 · How an answer is built | Chunk → embed → index → retrieve → generate → sentence-level support check. |
| 1:35–3:15 | 5 · Router + **live demo** | Cited answer and its source; size clarification; typo-tolerant match; safety referral; refusal of an unrelated question. |
| 3:15–3:50 | 6 · What changed after testing | Prompt experiment (fallbacks 6/10 → 1/10) and the retrieval rescue (hit@6 20/21 → 21/21). |
| 3:50–4:15 | 7 · How we tested | Journey register, retrieval set and unit tests. Name one real failure: dark spots routed to acne. |
| 4:15–4:40 | 8 · Image research stays separate | Beats the most-common-label baseline, but research only; the larger tuning search did not beat the earlier setup. |
| 4:40–5:00 | 9 · Limits and next steps | Recommendation and questions. |

**Demo queries (type in this order):** "What does salicylic acid do?" → open the source; "Compare prices for CeraVe foaming cleanser" → pick 236 ml; "cetaphill gentle cleanser 250ml"; "What dose of isotretinoin should I take?"; "Who won the football world cup?".

**Backup:** start Ollama and open the app before presenting (the first local answer can take 20–30 s on CPU). If the model is slow, switch the sidebar to "Quick source summary"; routing, offers and refusals do not need the model. Keep the screenshots in `presentation/screenshots/` ready. Every group member should be able to explain the pipeline slide.

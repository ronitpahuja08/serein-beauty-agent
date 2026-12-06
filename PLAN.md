# Beauty Shopping Agent — Complete Project Plan

## 6 December handoff

1. Review [the evidence and unresolved checks](reports/RELEASE_CHECK.md). Test the protected branch with configured providers before promotion. Verify the exact commit and do not reuse a local score as a hosted result.
2. Complete the Gemini run and claim review, check physical devices and photo consent, then resolve remaining errors. Keep classifier research separate.
3. Rehearse on the presentation laptop. Use slides 1–3 for the problem (35 s), 4 for dataset (30 s), 5–6 for pipeline (70 s), 7 for a real Streamlit demonstration and photo walkthrough (85 s), 8 for testing (55 s) and 9 for the recommendation (15 s). Reserve 10 s. Label the scripted route clearly, keep redacted screenshots offline and ensure each presenter can explain the full pipeline.
4. Confirm deadline, destination, file formats and group uploader with the official course channel. Check the archive for credentials and research photos. Save submission receipt only after authorized submission.

The following planning history includes older milestones and prototype constraints.

## Current direction

- Preserve the whole conversation flow during changes. Include test cases for casual openings, requests phrased in different ways, off-topic requests and unavailable sources alongside the existing guided journey and retailer tests.

- Maintain the 1,500-record catalogue from the Open Beauty Facts export, including the makeup-focused expansion. Use TinyFish to discover direct retailer product pages and PriceInIndia for dated observations. Keep uncertain variants and unverified budget matches separate.
- Use the redesigned browser chat and Vercel Python function at [serein-beauty-agent.vercel.app](https://serein-beauty-agent.vercel.app). Both Gemini generation and hosted guidance embeddings run on the server. Run a separate evaluation for Gemini retrieval before comparing its scores with the original Ollama results.
- Present product features on slide 7 as a photo-to-shortlist walkthrough. Keep measurements and external partnerships distinct from proposals.
- Test a branded catalogue pilot with a retailer, evaluate affiliate referrals and ask dermatologists to review ingredient guidance before making broader clinical claims. The older phased plan below records how the prototype was built.

**Status:** Active prototype built; the original plan below is retained for context. See the current status and priorities immediately below. Image experiments are research prototypes, not clinical models.  
**Team:** Five students. **Industry:** Beauty & Personal Care.  
**Assessment:** 5-minute on-campus group presentation, case submission and working chatbot activity; 40% course weight, 100 marks.  
**Source:** User-provided semester end-term guidelines, pages 3–5, and group allocation screenshot. Research checked 5 December 2026.

## Current status and priorities (5 December 2026)

The original phased plan below describes the intended build and includes historical targets. The following snapshot supersedes any statements below that imply the application has not been built or that all work is still pending. See `CONTEXT.md`, `README.md`, `TEST_REGISTER.md` and `research/IMAGE_RESEARCH.md` for details and evidence.

- **Built:** Streamlit interface, conversational routing, sourced RAG using local Ollama embeddings and generation with optional Gemini, product catalogue, product and variant clarification, category-based alternatives, ingredient checks, label OCR, demo and manual offer comparison, and an image-research information page.
- **Products and prices:** Product-specific chat searches can retrieve candidate Open Beauty Facts label records beyond the 207 saved products and separate PriceInIndia retailer listings. They are not persisted into the RAG index or matched automatically. PriceInIndia returns dated third-party observations for several retailers including Nykaa; the comparison page lets users confirm matching variants before eligible item prices are sorted. Results can be different products or pack sizes, exclude delivery and require retailer confirmation. They are not guaranteed live checkout prices. Rewalto's authenticated search remains untested.
- **Image research:** Experimental models remain isolated from user advice. Repeated nested grouped cross-validation reported 66.4% on five acne types, 56.9% on a five-label SCIN subset and 71.9% for ACNE04 severity. Grouping does not prove patient independence. An additional abstention experiment gives higher accuracy only on a selected subset, while rejecting many images; it does not achieve 90% overall. No model supports diagnosis or arbitrary skin conditions. Branch `aditya-sharma/acne04-finetune`: end-to-end fine-tuned ConvNeXt-T scored 225/280 (80.4%) on the ACNE04 fold-0 test set (frozen-feature best on the same images: 191/280); still below 90%.
- **Checks and materials:** 59 unit tests passed in the latest local run; test scope and previous journey results are documented in `README.md` and `TEST_REGISTER.md`. A case draft, presentation deck and screenshots exist; the deck now describes dated observations and the latest test count. Submission requirements and a visual rehearsal still need confirmation.
- **Next priorities:** Improve matching and freshness verification for price observations; test retailer and provider failures; independently validate image experiments with better-labelled, representative, patient-separated data and class-level metrics; review the case and presentation against the assessment brief; maintain honest limitations and do not upload credentials or raw face images.
- **Ownership:** The user requested autonomous development rather than relying on the other group members. The five-person assignment table below is historical presentation-planning context, not a dependency for completing the build.

## 1. What we are building

A platform-independent conversational beauty-shopping assistant. The user can search for an exact product, or describe their concern, budget and preferences. The chatbot retrieves relevant information, explains its answer with sources, compares known offers for the correct product variant, suggests alternatives, and helps the user go to a store. It can read a product label. It does not promise real purchases or access to every retailer.

**Broader skin concerns are in scope.** The conversational layer should handle questions about acne, blackheads, oily or dry skin, sensitivity, product ingredients and other concerns when the curated evidence supports them. Support is defined by the actual coverage of reliable sources, not a promise to answer every possible condition. It must ask when context is missing, and say when evidence is unavailable.

**Image analysis is a separate research workstream.** The ambition is to explore multiple skin concerns, not just blackheads. The experimental severity model and image classifier tested so far cannot diagnose or safely determine what a specific user needs; a disclaimer alone does not change this. They will not drive product or treatment recommendations. Any future expansion needs appropriate labelled data for each intended category, independent evaluation, and appropriate clinical review. When no supported result is available, the chatbot can proceed using the user's own stated concern.

## 2. What the user experiences

1. **Exact product:** User names a cleanser and size. The bot clarifies ambiguous variants, retrieves the correct record, and compares available offers with sources and timestamps. When fees are known it shows delivered total; when unknown it does not claim the cheapest total.
2. **Help me decide:** User provides a stated concern, product type, preferences and budget. The bot asks for relevant missing details, retrieves trusted general guidance and source-backed product records, then explains matches and missing evidence. It does not diagnose, promise a cure or infer a personal treatment plan.
3. **Find alternatives:** If a product is unavailable or unaffordable, compare documented category, ingredients, size and price. Explicitly state differences; do not claim a product is equivalent without evidence.
4. **Understand a label:** Paste an ingredient list or upload a product-label photo. OCR extracts text for user confirmation, followed by source-backed answers and ingredient matching. Handle unreadable text and unknown ingredients.
5. **Compare offers:** Show seller, exact product and variant, listed price, shipping if known, stock, checked time and link. Order by a declared criterion; show incomplete data separately.
6. **Honest unknowns:** If information is missing, contradictory or unsupported, say so. Unknown is distinct from no, zero or safe.
7. **Optional multimodal research:** A separate research page can present pre-evaluated, consented or permitted dataset examples and aggregate metrics. No experimental image prediction drives advice. Do not promise coverage of all conditions.

## 3. Assessment deliverables and ambiguity

### Explicitly required by the brief

- Build a chatbot for a clearly defined problem, target users and relevant dataset.
- Implement and demonstrate chunking, embeddings, vector store, retrieval and generation end to end.
- Show grounded answers and source citations, decline unsupported questions, provide a Streamlit UI with error and empty states, and test varied queries and failures.
- Submit a case: problem diagnosis with evidence; initial prompt → refinement → final prompt; structured reasoning and alternatives; identified AI errors or assumptions; final concise recommendation.
- Give a five-minute group presentation on campus. Cover the problem, dataset, design choices, live demo, testing and error analysis. All members should be able to explain any part. Bring a backup demo or screenshots.
- AI tools are allowed; validate claims, do not fabricate evidence, show iteration and distinguish outside information from case evidence.

### Sensible materials to prepare; separate uploads not specified

Source code, dependency list and run instructions; curated dataset and source manifest or reproducible acquisition instructions; configuration template with no secrets; completed case document; a concise slide deck; test results and error analysis; screenshots or recorded backup; and a runnable app on the presentation device. Ask faculty for submission deadline, destination, format and whether to upload code, dataset and slides separately. Do not state these uploads are mandatory until confirmed.

### Marking priorities

| Component | Marks |
|---|---:|
| Problem definition and dataset | 15 |
| RAG pipeline | 50 |
| Grounded answers and unsupported questions | 15 |
| Streamlit UI and usability | 10 |
| Testing and error analysis | 10 |
| Total | 100 |

The RAG and evidence path is the first delivery priority; experimental vision and live commerce must not delay it.

## 4. Data and integration decisions

**Product data:** Evaluate Open Beauty Facts for actual Indian product coverage and ingredient completeness. Its project describes user-contributed cosmetic label data. Curate an initial, sourced set of around 30–50 relevant Indian-market products; count is a target, not a claim of availability. Record name, brand, barcode if known, category, variant, size, label text, source URL and date. Verify high-impact claims against current manufacturer labels when possible. If a field cannot be verified, mark unknown. Attribute and follow the applicable data and image licences. [Open Beauty Facts](https://github.com/openfoodfacts/openbeautyfacts)

**Evidence corpus:** Use selected, reputable dermatology and public-health educational pages for a defined initial set of concerns. Keep citations and dates. Respect website reuse terms: use links, minimal excerpts or appropriately licensed content; do not copy arbitrary websites into a redistributed dataset without permission. Medical guidance is general education, not diagnosis.

**Offer data:** Investigate each merchant independently. Amazon India's Creators API documents product search, offer prices and availability but requires eligible account access and has usage conditions. Price may differ for an individual customer. This does not establish Nykaa access or purchase automation. [Amazon search API](https://affiliate-program.amazon.in/creatorsapi/docs/en-us/api-reference/operations/search-items), [offer resource](https://affiliate-program.amazon.in/creatorsapi/docs/en-us/api-reference/resources/offersV2). If no provider is accessible, use a clearly labelled sample offer table with an "as of" timestamp for the demo. Never call sample or stale records live.

**Vision data:** Existing ACNE04 has academic-use restrictions and only supports a limited severity-label task. The blackhead dataset used in our test had many filename-derived source groups spread across official splits, weak provenance and no verified person-level separation. Preserve data-use and consent conditions; do not use Google image results as assumed licensed labels. Broader coverage requires category-specific, documented datasets and representative external tests. SCIN label scope and conditions must be checked before use.

## 5. Architecture and data flow

```text
User → Streamlit chat → intent and constraint extraction
                          ├─ Product / educational RAG → sources and evidence
                          ├─ Structured product filters → exact variant and attributes
                          ├─ Offer adapter → seller, price, stock, timestamp
                          └─ Label OCR → text → user correction → product/RAG lookup
                   → response assembly → citations, offers and unknowns

Research-only, isolated: permitted image datasets → model → held-out evaluation
(no unvalidated image predictions sent to recommendation or checkout)
```

**RAG:** Store a source manifest; preprocess and chunk long documents with overlap; attach source IDs, title, date and section metadata; generate embeddings; index in a vector store; retrieve and inspect top-k passages; generate only from retrieved evidence; show claim-level sources or explain when no answer is supported. Start with a local persistent vector store and an embedding model chosen after checking available compute and licences. Record version, chunk size, overlap and retrieval settings; compare choices on a small test set instead of asserting they are optimal.

**Tools:** Keep RAG for textual evidence and product explanations. Use deterministic structured filters for exact size, product identifiers, price and offer matching; do not ask an LLM to invent these facts. Routing can be a simple explicit decision layer initially. Keep provider-specific access behind replaceable adapters. No order placement is required for the project.

**Stack proposal:** Python, Streamlit, SQLite or local structured files, a local vector store such as FAISS or Chroma, a documented embedding model, an LLM provider chosen after checking credentials and cost, and OCR for product labels. This is a proposal to verify during setup, not a claim that tools are already installed or free.

## 6. Ordered build: tasks and acceptance checks

Each task is a small deliverable with a verification check. Exact source filenames will follow the actual repository structure created during implementation. The full tracking checklist is in `tasks/todo.md`.

### Phase A — Verify the foundations

**1. Define scope and acceptance cases.** Agree on product categories, supported concern topics, demo languages, target users and example queries. Dependency: none. Done when each of the two main user journeys has a written input, expected behaviour and source requirements. Verify by walking the five-person team through them.

**2. Prove data access early.** Inspect a small sample of Open Beauty Facts records, retailer integrations and licensed skincare sources. Dependency: 1. Done when availability, rights, sample completeness, connector access, and gaps are documented; choose live or labelled demo offer mode per source. Verify at least one full product record and one offer path end to end.

**3. Set up reproducible app skeleton.** Create Python environment, dependency lock/list, config template, Streamlit shell and a health check; no real credentials in the repo. Dependency: 1. Done when a teammate can start the app using documented steps. Verify startup and missing-config error.

### Phase B — Deliver one complete RAG flow

**4. Curate the first evidence slice.** Assemble a small set of products and one or two evidence topics with traceable citations, timestamps and known unknowns. Dependencies: 1–2. Done when each demo question has supporting source passages. Verify by manually tracing a claim to its source.

**5. Build the indexing pipeline.** Chunk sources, embed them, store vectors and metadata and re-create the index reproducibly. Dependencies: 3–4. Done when a query retrieves a relevant passage and source identifier. Verify on an unseen sample query.

**6. Build sourced chat end to end.** Connect question → retrieval → generation → source display in Streamlit; implement no-evidence refusal. Dependency: 5. Done when supported and unsupported prompts behave correctly. Verify each source actually supports the attached claim.

**Checkpoint A:** Run a live query on the presentation device. The pipeline must work without the vision model or any paid merchant connector.

### Phase C — Shopping journeys

**7. Add exact product and variant matching.** Build structured search and clarification for brand, size, formulation and pack. Dependencies: 4, 6. Done when mismatched sizes are not compared. Verify with ambiguous and near-identical products.

**8. Add offer comparison.** Implement a provider adapter or labelled demo offers, including freshness and unknown shipping/stock. Dependency: 7. Done when two verified matching variants can be compared, and total-cost uncertainty is visible. Verify stale and unavailable records. Claim cheapest only within the sources checked.

**9. Add guided discovery and alternatives.** Combine retrieved educational content and verified product attributes with budget and preferences. Dependencies: 6–8. Done when recommendations explain supported matches, differences and unknowns. Verify no diagnosis and no unsupported ingredient-free claims.

**10. Add label input.** Accept pasted ingredients; then add OCR on product-label images with correction before analysis. Dependency: 6. Done when user can confirm extracted text and obtain cited ingredient explanations. Verify a clean image, blurry image and unknown ingredient.

**Checkpoint B:** Demonstrate the exact-product and discovery paths end to end, including a citation, an unknown and an offer-comparison fallback.

### Phase D — Evaluate broader image research, separately

**11. Audit image data and task definitions.** Inventory existing datasets and identify what each label genuinely represents, license and consent, skin-tone metadata and patient identity information. Dependency: 1; may run alongside phases B–C. Done when there is a written coverage matrix for acne severity, blackheads and any additional candidate concerns, including unsupported categories and provenance gaps. Verify 10 sample labels against their definitions, without treating the audit as clinical verification.

**12. Improve and evaluate an experimental model.** Train or adapt only for supported labelled tasks; group splits by person if known, otherwise disclose the limitation and group source derivatives conservatively. Keep a fresh, external holdout if available; report per-category recall/precision, subgroup sample sizes and failure cases. Dependency: 11. Done when a reproducible report distinguishes each task, label coverage, test population, accuracy and failures. Verify duplicates and leakage. Existing results are exploratory; the already-used ACNE04 test cannot be represented as a fresh blind test.

**13. Decide what can be demonstrated.** Review image evidence, rights and performance for each intended class. Dependency: 12. A research-only demonstration is allowed only with permission and clear labels; no diagnosis, treatment or recommendation from unvalidated outputs. If no meaningful test is possible, present the investigation and failures instead. Verify demo uses permitted examples and is isolated from advice.

### Phase E — Quality, case and submission

**14. Run full functional and evidence evaluation.** Prepare a documented test set including exact search, variants, budget and shipping, unknown ingredients, out-of-stock alternatives, blurry labels, unsupported conditions, out-of-scope questions, missing source and connector outages. Dependencies: 6–10. Record expected vs actual, citation support, retrieval quality and failures, fix material problems and rerun failed cases. Do not invent metrics.

**15. Assemble the case and project materials.** Draft problem diagnosis with evidence; document initial, revised and final prompts and changes; show reasoning, alternatives, AI errors and a final recommendation. Include source list, dataset and preprocessing notes, RAG choices, testing results and limitations. Dependencies: 4–14 as applicable. Verify every factual claim and separate case evidence from outside sources.

**16. Prepare presentation and handoff.** Prepare a concise deck, live demo and video/screenshots backup; document run steps and configuration. Dependencies: 14–15. Verify on the actual device, without internet if the selected demo mode permits, and confirm each member can explain the system.

**17. Submit according to faculty instructions.** Check destination, format, due date and required files; upload the confirmed deliverables and verify receipt. Dependencies: 15–16 and faculty instructions. Do not assume code/PPT uploads are required if not confirmed.

## 7. Test plan and measurable checks

- Maintain a shared test table: ID, user input, expected result, sources available, observed result, pass/fail, failure cause and fix.
- Start with at least 25 varied cases as a project target: 5 exact product/variant, 5 general guidance, 5 unsupported/missing-data, 5 offer/stock/budget, 5 label/alternatives. Add categories for any supported non-acne topic. Include deliberately ambiguous and contradictory examples.
- Report retrieval hit rate on the manually checked questions, citation support rate and end-to-end pass count with denominators; explain who judged and what counted. These are project measurements, not validated clinical metrics.
- Verify unknown ingredients are never marked absent, sample prices never marked live, and out-of-scope/medical diagnosis requests handled appropriately.
- For vision, report class-level numbers, not just overall accuracy. Include known exact duplicates, group strategy, patient-level uncertainty, confidence limits from small samples and external validation status. A confidence score is not proof of correctness.
- Record OCR failure, missing dataset, API failure, stale price, no results and model timeout states; the app must communicate them clearly.

## 8. Five-person ownership and order

| Owner | Main responsibility | Outputs |
|---|---|---|
| Member 1 | Product definition, sources and catalogue | Scope, product records, source manifest and case evidence |
| Member 2 | RAG and evaluation | Chunking, embeddings, retrieval, citation checks and prompt iterations |
| Member 3 | Shopping and offer data | Product matching, offer adapter/demo fixtures and price comparison |
| Member 4 | Streamlit and label input | User flows, upload/OCR, UI and error states |
| Member 5 | Testing, integration and vision research | Test register, failure analysis, model audit and demo backup |

Owners can help each other, and ownership is a proposal rather than an assignment of named people. Agree shared interfaces before parallel work. Every member should understand the full pipeline and case.

## 9. Timeline and checkpoints

No deadline was provided. Use these as **effort bands**, not promised calendar dates: foundation/data spike 1–2 focused work sessions; RAG vertical slice 2–4; shopping and UI 3–5; testing/case/presentation 2–3. Image research runs in parallel only if the core RAG has an owner and sufficient time. Actual duration depends on team skills, data, API access and LLM/compute budget.

- **Checkpoint A:** sourced chat and abstention work end to end.
- **Checkpoint B:** both shopping journeys work using correctly labelled data.
- **Checkpoint C:** evaluation and case reflect real results; supported image research is isolated.
- **Final rehearsal:** five minutes; working app on device; backup available; all members prepared.

## 10. Five-minute presentation

- 0:00–0:35: customer problem, target audience and business value.
- 0:35–1:15: data and evidence sources; RAG flow and why source tracing matters.
- 1:15–3:15: live demo: an exact-product comparison, a user-stated concern, citations and an unsupported query or missing field.
- 3:15–4:10: evaluation, one failure and what changed; disclose live vs demo data.
- 4:10–4:40: experimental image research if ready; state supported labels and limitations.
- 4:40–5:00: business model, final recommendation and future scope.

## 11. Risks and decisions still open

| Risk | Practical response |
|---|---|
| No permitted live cross-platform data | Use sample offers labelled with source and date; do not call them live. |
| Different product sizes or variants | Match identifiers and size explicitly; ask if ambiguous. |
| Incomplete ingredients or outdated information | Mark unknown, show source and date, avoid unsupported claims. |
| LLM hallucination or mismatched citation | Retrieve evidence, test citation support and decline unsupported questions. |
| Experimental images generalise poorly | Keep models isolated; assess multiple labels and subgroup coverage with appropriate holdouts. |
| Sensitive personal photos | Avoid collecting face photos for the MVP; any research use needs consent and a defined deletion/provider-processing policy. |
| Time or API cost | Prioritise working RAG, Streamlit, evaluation and case; cap paid services and use demo offers if required. |

**Open for the group/faculty:** exact due date and upload requirements; initial supported product and concern categories; available paid/free model budget; access to merchant APIs; source reuse permissions; and permitted treatment of photos during any classroom research. None of these are reasons to fabricate a capability or result.

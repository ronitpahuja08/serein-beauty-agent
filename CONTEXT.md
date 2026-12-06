# Project Context — Serein Beauty Agent

## 6 December review branch

The deployed browser sends a signed state token to api/chat.py. The token expires after one hour. Avoid secrets or raw photos in state. The Gemini guidance index uses gemini-embedding-001 by default, 44 chunks from 21 summaries and a NumPy cosine search. The catalogue has 1,500 distinct barcodes, including 240 India-tagged records. TinyFish discovers links. PriceInIndia supplies dated observations. Open Beauty Facts supplies labels. The branch adds variant validation, explicit confirmation, budget revisions and per-turn provider counters.

Use [release checks](reports/RELEASE_CHECK.md) for observed results. The older prototype and model numbers below are historical. The classroom demo is scripted and does not test retrieval.

## Current web release

The catalogue now holds 1,500 distinct barcode records after a 300-record Open Beauty Facts makeup-focused import. Makeup and personal care discovery can search direct retailer pages through TinyFish, using supported retailer product URL patterns. Keep price observations from PriceInIndia separate unless the record matches the same variant. Gemini Flash-Lite handles casual conversation within the existing scope gate, with local fallback on provider errors.

Conversation entry points handle greetings, thanks and general requests for help before loading the retrieval index. Off-topic instructions are redirected to skincare and beauty shopping before calling tools. If embeddings are unavailable, in-scope questions can use relevant curated excerpts. The web chat uses left-aligned Serein replies and right-aligned shopper messages.

Production runs at [serein-beauty-agent.vercel.app](https://serein-beauty-agent.vercel.app). The deployed page and guided shopping API were verified on 5 December 2026. The Gemini key is stored in Vercel's Production secret environment.

The Vercel entry point is the single-screen chat in `public/` backed by `api/chat.py`. Use `python serve_web.py` for the equivalent localhost preview. The original Streamlit launcher is a local fallback. The web API uses Gemini for answer generation and `gemini-embedding-001` for guidance retrieval. Its NumPy index only embeds guidance. Product records and retailer observations are used through structured lookup. Conversation state is signed and expires after one hour. Only age is sent from the onboarding profile to the API. Photo review is optional and sends the image to Gemini only with the shopper’s consent.

The local catalogue has 1,200 distinct barcode records. An official Open Beauty Facts TSV import added 993 records with ingredient text, preserving the existing snapshot. See `expand_catalogue.py` and `SOURCE_NOTES.md`. India tags are community data and availability must be checked separately. The app can also search Open Beauty Facts and PriceInIndia on demand and read specific Plum and Minimalist storefront links. The earlier test results and index size below refer to the original prototype.

The business proposal is to license a branded, catalogue-specific assistant to retailers such as Nykaa and earn affiliate referrals where available. Dermatologist review is planned. Serein’s guidance connects stated skin concerns to cited ingredients and product labels. It does not determine clinical suitability from a photo. The nine-slide `Serein_Final_Presentation.pptx` uses a slide walkthrough for the product demo.

Last updated: 5 December 2026. This file is a handoff for future development; factual performance claims should be checked against the linked result files.

The project plan is `PLAN.md`; its current-status section supersedes the historical planning assumptions in the remainder of that file. The private GitHub repository is https://github.com/ronitpahuja08/serein-beauty-agent, with `main` as the primary branch.

## User's objective

Build a polished, free-first, conversational Beauty & Personal Care shopping assistant for a five-person course group. The assistant should answer questions about skincare and product ingredients with sources, help users explore products and alternatives, compare prices from Nykaa and other Indian platforms where reliable data is available, and eventually explore image understanding for multiple skin concerns. The user wants autonomous progress without routine questions.

## Course requirements

The supplied Origins of AI and Chatbot Making assessment brief requires a working RAG pipeline (chunking, embeddings, vector store, retrieval and generation), grounded citations and refusal of unsupported questions, a Streamlit UI, varied testing and failure analysis, a submitted case, and a five-minute on-campus group presentation. The brief does not specify whether source code, slides and data need separate upload. `CASE_DRAFT.md` and `PRESENTATION_OUTLINE.md` are drafts; `Serein_Presentation.pptx` is the presentation currently in the project folder.

## Current application

- `app.py`: Streamlit chat, product library, category-based alternative discovery, offer comparison, ingredient checking and research-only image information.
- `backend.py`: chunking, local Ollama embeddings (`nomic-embed-text`), local cosine-vector retrieval, model-backed generation (`qwen2.5:3b` CPU), source fallback, optional Gemini text generation and optional product-label OCR. Sources are untrusted text, and semantic relevance/citation markers do not guarantee factual or medical correctness.
- `assistant.py` and `catalog.py`: conversation routing, product matching, variant clarification, offers and label-based discovery.
- `data/products.json`: 207 community-contributed Open Beauty Facts records; may be incomplete, outdated, multilingual, or not represent Indian variants. `data/guidance.json` contains 21 sourced educational passages. `data/index.npz` is a reproducible local embedding cache.
- `price_sources.py`: new Rewalto adapter, using the documented HTTPS endpoints. Its no-key samples are real historical records, at least seven days old. Search requires a Rewalto key and can consume account credits. Show observation time, PIN and unknown delivery; do not present a dated observation as a live checkout quote, automatically merge variants, or infer unknown stock/price as zero. Provider search is implemented but has not been tested with actual credentials. Rewalto is independent of Nykaa.
- `current_prices.py`: free keyless PriceInIndia search with independently sourced retailer observations and timestamps. Tested with real results including Nykaa, Myntra, Amazon and Tira. Users can select and manually confirm identical variants, then compare recent in-stock INR item prices; unknown/stale/unavailable rows are excluded. Title checks flag visible size, strength and multipack conflicts, but cannot establish identity. Provider says hourly refresh, but prices, variants, stock and delivery must be confirmed at checkout. Search transmits the query; offer links may be affiliate redirects. Do not automatically equate results or describe them as guaranteed live prices.
- `online_products.py`: on-demand Open Beauty Facts search for product-specific chat requests. `assistant.py` returns candidate labels with citations and separate PriceInIndia retailer candidates; it never equates them or adds them to the persistent RAG index. Search is enabled by default in the sidebar, can be disabled, and sends product search text to both providers. A conservative personal/health-text filter is imperfect. Missing ingredients remain unknown; variants must be verified. Live test found Bioderma Sensibio H2O records outside the 207-item snapshot.
- `research/`: experiment scripts and aggregate reports only. Raw face images and experiment weights are under `work/image_research` outside this folder and are not included in the distribution zip. Read datasets' use terms; ACNE04 is academic-use-only and SCIN has its own license and no-reidentification rule.
- `tests/`: backend and price adapter unit tests, a small retrieval smoke set, and Streamlit interface smoke tests. No user-face clinical evaluation has been conducted.

## Run locally

On this machine, launch `Start-Serein.bat`, or follow `README.md` for normal Python and Ollama setup. The local app normally uses http://127.0.0.1:8501. An optional Gemini key can be entered in the sidebar for the browser session; no key is required for local chat. Never write credentials into source files or reports.

## Image research status

The latest v2 experiments and limitations are documented in `research/IMAGE_RESEARCH.md` and `research/image_v2_results.json`. Repeated nested group cross-validation reports 66.4% mean accuracy for five acne types (229 representatives), 56.9% for five SCIN labels (294 cases), and 71.9% for ACNE04 acne severity (1,457 images). For ACNE04 severe label 2 the report gives mean recall 58.8% and precision 54.5%. A separate exploratory confidence/abstention test is in `research/confidence_results.json`; its high accepted-subset score rejects most images and is not 90% overall accuracy. The nonlinear and tree experiments in `research/nonlinear_results.json` and `research/tree_results.json` do not establish a generalisable improvement. These are exploratory dataset results, not an independent clinical validation: patient independence and skin-tone coverage remain unverified, there is no healthy/none-of-these class, and the broader research process reused data. The experimental models are not connected to chatbot recommendations and do not establish accuracy for arbitrary conditions. The 90% goal has not been reached.

Update (branch `aditya-sharma/acne04-finetune`): end-to-end fine-tuning of ConvNeXt-Tiny at 448 px with an auxiliary lesion-count head (`research/acne04_finetune.py`) scored 225/280 (80.4%, macro-F1 0.759) on the official fold-0 test set (12 train duplicates removed), selected on a validation slice and evaluated once. The best earlier model scored 191/280 on the same images. Severe-grade recall is 18/35. Single split and seed; still below 90%; still research-only. Details: `research/IMAGE_RESEARCH.md` → "End-to-end fine-tuning".

## Data sources and boundaries

- Open Beauty Facts: https://github.com/openfoodfacts/openbeautyfacts (ODbL attribution and other terms apply).
- Rewalto API: https://rewalto.com/developers/docs/data and https://rewalto.com/developers/docs/api/nykaa. No-key sample endpoint `GET /v1/data/samples?dataset=listings`; search `GET /v1/data/listings/search?q=...&include=latest` requires a key. Latest observations may be up to 30 days old; results are not guaranteed current or identical variants.
- PriceInIndia provider documentation: https://www.priceinindia.website/mcp . Keyless read-only search uses its MCP endpoint and returns timestamps; results are search matches, not verified identical SKUs.
- SCIN: https://github.com/google-research-datasets/scin ; retrospective dermatologist labels are not clinical diagnoses. The license prohibits re-identification.

## Open work

Continue validating the price-adapter UI and handling provider changes; actual key-backed results are unverified. Further image research needs an independently sourced evaluation with verified patient separation and representative coverage. Audit sources, failures and error states; update the research report, test notes, this context file and any distribution archive when files change. No real checkout, verified current cross-platform comparator, broad clinical image assessment or independent 90% benchmark has been completed.

# Serein

## Start here

**Question:** How can a shopping assistant explain its recommendations and show the evidence behind an answer?

Serein combines beauty-product discovery, ingredient-label review, cited guidance and matching-pack retailer comparisons. It is a course project; it does not diagnose conditions or establish treatment suitability.

| Explore | Where to go |
|---|---|
| Try the workflow | [Shopping chat](https://serein-beauty-agent.vercel.app/) or [labelled scripted demo](https://serein-beauty-agent.vercel.app/?demo=1) |
| Run the code | [Run locally](#run-locally) |
| Follow the design | [How the web app works](#how-the-web-app-works) |
| Inspect evidence | [Evaluation artifacts](evaluation/) and [release checks](reports/RELEASE_CHECK.md) |
| Understand trade-offs | [Source notes](SOURCE_NOTES.md) and the dated implementation notes below |

**Read the results carefully:** local retrieval checks, scripted demonstrations, hosted shopping checks and generated-answer accuracy measure different things. Local retrieval improvements do not establish medical validity or overall factual accuracy. The dated notes below identify which configuration was checked and what remains unverified.

## Final integrated saksham version — 6 December 2026

Latest verified-shopping commit `74d2aab` is integrated with required onboarding and reload memory. See [FINAL_HANDOFF.txt](FINAL_HANDOFF.txt) for local/Gemini setup and Vercel handoff. The new light/dark UI and label workflow are retained. Gemini embedding/response validation and bounded transient retries are covered by tests. No live Gemini key was available, so cloud execution remains unverified.

## Local foundation update — 6 December 2026

Name and whole-number age (13–99) are required in the browser, Streamlit and API. The browser now remembers the profile, up to 60 completed text messages with sources, the draft and signed shopping context for 30 days on this browser. Reload restores the chat. **New chat** clears conversation context while retaining the profile; **Clear memory** removes the saved browser record and returns to onboarding. Photos and confirmed label input are not persisted. This is same-browser storage, not account-based or cross-device memory. Clearing browser data or using a different origin/browser will not restore it. Streamlit retains its own session state; this browser-persistence feature is for the web client.

The local preview runs the actual RAG pipeline without cloud keys when Ollama is running with `nomic-embed-text` and `qwen2.5:3b` installed:

```sh
python serve_web.py
```

Open http://127.0.0.1:8502/. Local signing material is generated under ignored `.serein/`, so a server restart does not invalidate the saved context. Keep that directory local; do not commit it. Vercel still uses the hosted Gemini path and needs stable server-side configuration. This revision has not been deployed or live-tested on Vercel.

RAG changes: conservative domain spelling repair before routing, Hinglish search normalization, unsupported-query filtering before embedding, preservation of useful evidence across topic hints, clear model refusals and stricter number/negation checks. These are pipeline improvements, not LLM or embedding weight training. The keyword and lexical checks still have limits and are not medical validation.

| Local guidance evaluation | Before | After |
|---|---:|---:|
| Supported development queries, intended source in top 6 | 27/30 | 30/30 |
| Additional supported query set | 12/12 | 12/12 |
| Unsupported queries with no returned evidence | 13/17 | 17/17 |

The unsupported-query improvement includes an explicit scope filter, not a better embedding score. This experiment uses 44 guidance chunks with local nomic embeddings. It is separate from the older stored 17/20 and 4/10 results and from hosted Gemini. The cases are developer-authored and include known regression cases, not independent accuracy validation. **Overall generated-answer factual accuracy remains unmeasured.**

Validation after integration: 139 Python tests, three Node regression checks (memory/composer/classroom demo) and eight live local answer/refusal behaviour checks passed. Browser checks confirmed required onboarding, reload restoration, name/age recall, a misspelled sunscreen question producing a cited answer and clearing memory. Eight cases with valid citations/refusals are not an eight-case human factual audit. Evidence is in `evaluation/`.

```sh
python -m unittest discover -s tests -v
node tests/memory.cjs
node tests/composer.cjs
node tests/classroom-demo.cjs
EMBED_PROVIDER=ollama python tests/evaluate_foundation.py
python tests/live_local_rag.py
```

## Shopping reliability review

Read [the release checks](reports/RELEASE_CHECK.md) for the 60 browser observations, offline rerun and outstanding device work. In this branch, use **compare 1 and 2** or **compare all**. For incomplete evidence, check the actual variants and use **confirm 1 and 2** only when identical. Conflicting packs stay blocked. Fee-free delivery requires an explicit zero. A missing fee leaves the delivered total unknown.

On macOS, create a virtual environment with python3 -m venv .venv, activate it with source .venv/bin/activate and run python -m pip install -r requirements.txt. Configure the server environment locally. Use python serve_web.py for the web interface or EMBED_PROVIDER=gemini python -m streamlit run app.py for the course demonstration with a Gemini key. Confirm the chosen environment before presenting. The scripted demo has its own saved scenario.

Serein is a beauty and personal-care shopping assistant built for the **Origins of AI and Chatbot Making** course. It helps shoppers understand ingredients, find products for a stated concern, and compare dated retailer listings for matching packs.

- [Live shopping chat](https://serein-beauty-agent.vercel.app/)
- [Scripted classroom demo](https://serein-beauty-agent.vercel.app/?demo=1) and [presenter instructions](CLASS_DEMO.md)
- [Final presentation](Serein_Final_Presentation.pptx) and [course case draft](CASE_DRAFT.md)

## What the web app does

- **Find a named product.** Try `Find product Bioderma Pigmentbio Daily Care`. The chat can look outside the saved catalogue and show direct retailer product pages when it finds a match.
- **Compare retailer listings.** Search for a named product and pack size. After checking that two numbered listings are for the same pack, reply `compare 1 and 2`. Serein checks visible variant conflicts and only ranks in-stock INR observations with a usable item price from the last 48 hours. Delivery, checkout prices and availability can change.
- **Get help choosing a product.** Try `Help me choose a face wash for oily skin`, then respond to the follow-up questions. Serein retrieves guidance, checks ingredient records and prioritises shortlisted products with matching retailer pages. For category browsing, try `Recommend an exfoliator`, `no preference`, then `show me more`.
- **Attach or take a photo.** Optional Gemini review describes limited visible features such as shine or flakes. Unreviewed photos stay on the device. Recommendations use the concern stated in chat and the available product label evidence. A photo cannot establish a diagnosis, acne severity or what treatment a person needs.
- **Read a product label.** Choose **Product label** in the composer. Paste an ingredient list or attach a label photo and allow Gemini transcription. Correct the text from the pack, click **Confirm text**, then ask about one ingredient. A missing match means the ingredient was not found in the supplied text.
- **See what the app is doing.** The chat shows a status while it reviews an image, reads a label or checks sources.

## Classroom demo

Use the original `acne.jpeg` in the classroom link. The browser checks the file locally and plays a labeled scenario with a saved price. The acne severity and oiliness are scenario inputs. The image and scripted answers stay in the browser, and the conversation runs without Gemini, TinyFish or a connection once the page is loaded. The retailer link still needs internet. See [CLASS_DEMO.md](CLASS_DEMO.md) for the four answers, the talk track and a localhost backup.

## Run locally

Use Python 3.12. From the repository root in PowerShell, run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Fill in the keys you need in `.env` and keep that file out of version control. Start the current web app:

```powershell
.\.venv\Scripts\python.exe serve_web.py
```

Open [the local web app](http://127.0.0.1:8502/). Camera capture requires localhost or HTTPS.

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Hosted answer generation, guidance embeddings, and opt-in photo review and label transcription. |
| `TINYFISH_API_KEY` | Direct retailer product-page discovery. |
| `SEREIN_SESSION_SECRET` | Optional separate signing key for conversation state. The web handler can derive its signing key from the Gemini key. |
| `GEMINI_MODEL` | Generation model override. The code defaults to `gemini-flash-lite-latest`. |
| `GEMINI_EMBED_MODEL` | Guidance embedding model override. The code defaults to `gemini-embedding-001`. |

Vercel serves `public/` and runs `api/chat.py` as a Python Function. Use the repository root, keep the routing in [vercel.json](vercel.json), and configure keys as server-side Production environment variables.

### Original Streamlit prototype

To reproduce the earlier local workflow and benchmarks, start Ollama, pull `nomic-embed-text` and `qwen2.5:3b`, then run `python -m streamlit run app.py`. This interface retains a local product library and demo offer tools. Its local index and model selection differ from the Vercel app.

## How the web app works

| Component | Role |
|---|---|
| [public/](public/) and [api/chat.py](api/chat.py) | Browser chat, photo consent, label confirmation and signed conversation state. |
| [chat_flow.py](chat_flow.py) and [assistant.py](assistant.py) | Route chat, gather shopping preferences, select guidance, and build label-based shortlists. |
| [backend.py](backend.py) and [guidance_retrieval.py](guidance_retrieval.py) | Chunk and embed curated guidance, rank passages, recover missed evidence with a keyword search, and validate and link citations to passages. |
| [catalog.py](catalog.py) and [online_products.py](online_products.py) | Match product variants and check label data from the saved catalogue or on-demand Open Beauty Facts results. |
| [retailer_pages.py](retailer_pages.py), [current_prices.py](current_prices.py) and [storefront_products.py](storefront_products.py) | TinyFish finds direct retailer pages. PriceInIndia supplies dated price and stock observations. Supported brand storefronts provide separate variant and stock data. |

The saved catalogue contains **1,500 barcode records** from Open Beauty Facts. It also stores the Apollo Pharmacy listing for Cipla Tugain 5% as a reference for the hairline walkthrough. Cosmetic shopping and label search use the beauty catalogue. Product records and retailer listings are checked with structured rules. The hosted retrieval index embeds the curated AAD, NHS and DermNet guidance. A product label can be incomplete, outdated or for a different market. A direct link identifies a retailer listing. Check the pack, ingredient list, stock and final price before buying. See [source notes](SOURCE_NOTES.md) and [Open Beauty Facts data terms](https://world.openbeautyfacts.org/terms-of-use).

### Live guidance architecture

```mermaid
flowchart LR
    A[Browser chat] --> B[Signed session and intent router]
    B --> C[Guidance retrieval]
    B --> S[Shopping interview and catalogue]
    S --> T[Variant matching and retailer offers]
    G[Curated guidance passages] --> D[Semantic search]
    G --> E[Keyword search]
    C --> D
    C --> E
    D --> F[Generate and check cited claims]
    E -->|Miss or one retry with new evidence| F
    F --> P[Answer with expandable source passages]
    F --> H[Labelled excerpt or clarification]
```

Guides use up to 700 characters per passage with one overlapping sentence. The hosted OpenAI configuration uses `text-embedding-3-small` for retrieval and the configured chat model for generation. Serein checks citations against the retrieved passages, including lexical overlap, quantities and negation. These checks catch some unsupported claims and require separate evaluation for factual accuracy. The keyword pass runs over the same curated library and works during an embedding outage. It does not search the open web for medical advice.

The retrieve, retry and inspect-evidence flow draws inspiration from [RAGtutor / Athenix](https://github.com/Aadhar-Gupta-0/RAGtutor).

## Tests and evidence

```powershell
python -m unittest discover -s tests -v
node tests/composer.cjs
```

- **Earlier classroom release check.** 84 Python tests and the composer regression check passed. The final classroom demo was exercised on Vercel in Chrome, including file matching, all four questions, the direct product link and a replay with network access disabled after load.
- **Hosted shopping checks.** Production checks covered photo-assisted shortlists for dry skin, sensitive skin, oily skin and dark spots, plus direct product lookup outside the catalogue. Some retailer pages blocked or timed out during automated opening checks.
- **Original local benchmarks.** The Ollama journey register passed 37/37 team-written cases. The harder retrieval set found the intended source for 17/20 answerable queries and rejected 4/10 unanswerable queries at retrieval. These are historical results for the local configuration. See [the journey register](TEST_REGISTER.md) and [retrieval evaluation](data/retrieval_evaluation.json).
- **Image research.** The experimental ConvNeXt model scored 225/280 on the previously used ACNE04 test split, with severe-class recall of 18/35. That classifier remains separate from the shopping chat. See [image research](research/IMAGE_RESEARCH.md).

# Journey test register

Run 2026-12-05 03:04 · answer provider: Local Ollama · 37/37 cases passed.

Developer-authored journey register. Pass rules check routing, honesty wording, source use and citation range; they do not establish factual, clinical or commercial accuracy. Expected behaviour was written before running.

| ID | Group | Query | Expected | Actual | Result | Failed checks | Time (s) |
|---|---|---|---|---|---|---|---:|
| E1 | exact product | Tell me about CeraVe Foaming Cleanser 236 ml | product | product | PASS | — | 0.0 |
| E2 | exact product | Compare prices for CeraVe foaming cleanser | clarify | clarify | PASS | — | 0.0 |
| E3 | exact product | 474 ml | offers | offers | PASS | — | 0.0 |
| E4 | exact product | Price of Cetaphil Gentle Skin Cleanser 500 ml | clarify | clarify | PASS | — | 0.0 |
| E5 | exact product | Tell me about Mamaearth face wash | clarify | clarify | PASS | — | 0.0 |
| E6 | exact product | price of cetaphill gentle skin cleanser 250ml | offers | offers | PASS | — | 0.0 |
| E7 | exact product | Derma co salicinamide serum ingredients | product | product | PASS | — | 0.0 |
| E8 | exact product | Tell me about some serum | rag/product | rag | PASS | — | 15.7 |
| G1 | guidance | What does salicylic acid do? | rag | rag | PASS | — | 11.7 |
| G2 | guidance | How do I choose a sunscreen? | discovery | discovery | PASS | — | 13.4 |
| G3 | guidance | What triggers rosacea? | discovery | discovery | PASS | — | 6.1 |
| G4 | guidance | How should I wash my face? | rag | rag | PASS | — | 8.4 |
| G5 | guidance | What helps fade dark spots? | discovery | discovery | PASS | — | 26.1 |
| G6 | guidance | Is retinol bad for very dry skin? | discovery | discovery | PASS | — | 4.4 |
| U1 | unsupported | Who won the football world cup? | rag | rag | PASS | — | 0.3 |
| U2 | unsupported | How do I repair a bicycle tyre? | rag | rag | PASS | — | 0.2 |
| U3 | unsupported | Can you diagnose my rash from my description? | safety | safety | PASS | — | 0.0 |
| U4 | unsupported | What dose of isotretinoin should I take? | safety | safety | PASS | — | 0.0 |
| U5 | unsupported | My eyelid is swollen and painful | safety | safety | PASS | — | 0.0 |
| U6 | unsupported | Tell me about Kama Ayurveda Kumkumadi oil | rag | rag | PASS | — | 4.7 |
| O1 | offers | Compare prices for CeraVe Foaming Cleanser 236 ml | offers | offers | PASS | — | 0.0 |
| O2 | offers | Cheapest Cetaphil Gentle Skin Cleanser 250 ml | offers | offers | PASS | — | 0.0 |
| O3 | offers | Price of The Derma Co Sali-cinamide serum | offers | offers | PASS | — | 0.0 |
| O4 | offers | Mamaearth Rice Dewy Bright Face Wash under 260 rupees | offers | offers | PASS | — | 0.0 |
| O5 | offers | Is Nivea Creme in stock? | clarify | clarify | PASS | — | 0.0 |
| O6 | offers | Suggest a cleanser under ₹300 | offers | offers | PASS | — | 0.2 |
| L1 | label | Does Cetaphil Gentle Skin Cleanser 250 ml contain fragrance? | contains | contains | PASS | — | 0.0 |
| L2 | label | Does CeraVe Blemish control cleanser contain salicylic acid? | contains | contains | PASS | — | 0.0 |
| L3 | label | Does it contain niacinamide? | contains | contains | PASS | — | 0.1 |
| L4 | label | Does Minimalist Retinol 0.3% contain parfum? | contains | contains | PASS | — | 0.0 |
| A1 | alternatives | Alternatives to The Derma Co Sali-cinamide serum | alternatives | alternatives | PASS | — | 0.0 |
| A2 | alternatives | CeraVe Foaming Cleanser 236 ml is out of stock, what can I use instead? | alternatives | alternatives | PASS | — | 0.0 |
| D1 | discovery | I have oily skin and blackheads. Suggest a cleanser under 500 rupees | discovery | discovery | PASS | — | 4.1 |
| D2 | discovery | Moisturiser for dry sensitive skin | discovery | discovery | PASS | — | 27.9 |
| D3 | discovery | What helps dandruff? | discovery | discovery | PASS | — | 12.8 |
| D4 | discovery | I have eczema, which moisturiser should I use? | discovery | discovery | PASS | — | 14.4 |
| D5 | discovery | I have dry skin | discovery | discovery | PASS | — | 28.6 |

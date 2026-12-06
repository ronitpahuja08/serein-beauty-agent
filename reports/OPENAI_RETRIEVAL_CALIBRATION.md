# OpenAI guidance retrieval calibration

On 7 December 2026, we embedded the saved guidance chunks and the 59 developer-authored queries in `evaluation/query-set.json` with `text-embedding-3-small`. We compared the same vectors at multiple cosine floors, with the existing lexical rescue and unsupported-question filter. We chose 0.45 on the 30 development queries and checked the 12 additional supported queries and 17 unsupported queries.

| Embedding floor | Development source hits | Additional source hits | Unsupported queries with no retrieval result after policy filtering |
| --- | ---: | ---: | ---: |
| 0.65 | 7/30 | 2/12 | 17/17 |
| 0.45 | 30/30 | 12/12 | 17/17 |

A source hit means that at least one expected guidance source appeared in the top six. At 0.45, one unsupported query had a raw match that the existing unsupported-question filter blocked. The benchmark measures retrieval on the saved queries. It does not establish clinical accuracy or generalisation to new questions.

The hosted code tested locally with real OpenAI calls returned cited, generated answers to five smoke-test questions and declined an unsupported sunscreen substitution question. The API's existing per-turn metrics now distinguish retrieval errors, empty retrieval, generation errors and citation-support fallbacks without recording the prompt, answer or credentials.

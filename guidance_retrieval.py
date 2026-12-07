"""Find and present evidence for guidance questions in the web chat."""
import os
import re
from collections import Counter

import requests

import backend
from shopping_rules import UNSUPPORTED, normalize
from turn_metrics import guidance_fallback

RECOVERABLE = (requests.RequestException, RuntimeError, ValueError, KeyError,
               IndexError, TypeError, AttributeError, OSError)
MISSING = 'The retrieved sources do not answer that question directly.'
CLARIFY = 'I couldn’t verify that detail. Which ingredient or label claim should I check?'
QUERY_FILLER = {'expla', 'gener', 'infor', 'guide', 'guida', 'using', 'treat', 'recom',
                'manag', 'help', 'care', 'skin', 'work', 'works', 'batai', 'chahi', 'kaise', 'karna', 'mujhe'}


def _terms(text):
    return (backend._stems(text) - QUERY_FILLER) | set(re.findall(r'\b(?:spf|uva|uvb)\b', text.lower()))


def keyword_evidence(query, docs, limit=4):
    """Rank exact word roots in curated passages, weighting uncommon terms."""
    query = normalize(query)
    if UNSUPPORTED.search(query):
        return []
    terms = _terms(query)
    rows = [(doc, _terms(doc['text']), _terms(doc['title'] + ' ' + doc.get('topic', '')))
            for doc in docs]
    frequency = Counter(term for _, body, heading in rows for term in (body | heading) & terms)
    candidates = []
    for doc, body, heading in rows:
        matched = terms & body
        if len(matched) < min(2, len(terms)) or not matched or (len(matched) == 1 and not matched & heading):
            continue
        score = sum((1.5 if term in heading else 1) / frequency[term] for term in matched)
        candidates.append((score, doc))
    candidates.sort(key=lambda row: -row[0])
    return [doc for _, doc in candidates[:limit]]


def _cited_reply(text, evidence):
    cited = {int(n) for n in re.findall(r'\[(\d+)\]', text)}
    selected = [(i, doc) for i, doc in enumerate(evidence, 1) if i in cited]
    indices = {old: new for new, (old, _) in enumerate(selected, 1)}
    text = re.sub(r'\[(\d+)\]', lambda match: f"[{indices[int(match[1])]}]"
                  if int(match[1]) in indices else '', text)
    return {'text':text, 'sources':[doc for _, doc in selected]}


def guidance_reply(message, guide, get_index, key):
    documents = backend.make_documents(include_products=False)
    topic = [doc for doc in documents if doc['id'].rsplit('-', 1)[0] == guide]
    if not topic or UNSUPPORTED.search(message):
        return {'text':CLARIFY, 'sources':[]}
    if re.search(r'(?i)\buva\b.*\buvb\b|\buvb\b.*\buva\b', message):
        passage = next((doc for doc in topic if re.search(r'(?i)\buva\b.*\buvb\b', doc['text'])), None)
        if passage:
            return _cited_reply('The source explains that broad spectrum covers both UVA and UVB [1]. It does not explain how the two types of rays differ.', [passage])

    partial_acne = bool(re.search(r'\bacne\b', message, re.I) and
                        re.search(r'\b(?:grade|marks?|intervals?|i have|should i|for me)\b', message, re.I))
    search = 'General acne self-care and acne marks dark spots sun protection' if partial_acne else message
    question = ('Explain general acne self-care and care for post-acne dark spots supported by these sources. Include only explicitly documented general frequencies. Do not select individual treatments, confirm an acne grade or prescribe intervals.' if partial_acne else message)
    boundary = ('I can share general care information, but I can’t confirm an acne grade or set a personalised treatment schedule. A dermatologist should assess your acne and treatment intervals.\n\n' if partial_acne else '')
    try:
        indexed, vectors = get_index()
        indices = [i for i, doc in enumerate(indexed) if doc.get('kind') == 'guidance']
        dense = backend.retrieve(search, [indexed[i] for i in indices], vectors[indices],
                                 prefer='guidance') if indices else []
        reason = 'provider_unavailable' if dense else 'no_retrieval_match'
    except RECOVERABLE:
        dense, reason = [], 'retrieval_error'

    keyword = keyword_evidence(search, documents)
    candidates = dense or keyword
    if not candidates:
        guidance_fallback(reason)
        return {'text':boundary+CLARIFY, 'sources':[]}

    if key or os.getenv('SEREIN_LOCAL_MODE') == '1':
        provider = 'OpenAI' if backend.openai_provider.enabled() else 'Gemini' if key else 'Local Ollama'
        try:
            answer = backend.generate(question, candidates, provider, gemini_key=key,
                                      allow_excerpt=False)
            if not answer or answer == MISSING:
                known = {doc['id'] for doc in candidates}
                extra = [doc for doc in keyword if doc['id'] not in known]
                if extra:
                    candidates = extra + candidates[:2]
                    answer = backend.generate(question, candidates, provider, gemini_key=key,
                                              allow_excerpt=False)
            if answer and answer != MISSING and re.search(r'\[\d+\]', answer):
                return _cited_reply(boundary+answer, candidates)
            if answer == MISSING and not partial_acne:
                return {'text':CLARIFY, 'sources':[]}
            reason = 'partial_answer' if answer == MISSING else 'source_support'
        except RECOVERABLE:
            reason = 'generation_error' if dense else reason

    guidance_fallback(reason)
    if keyword:
        return _cited_reply(boundary+'Here is the closest source excerpt. It may not fully answer your question [1].\n\n'+keyword[0]['text'], keyword[:1])
    return {'text':boundary+CLARIFY, 'sources':[]}

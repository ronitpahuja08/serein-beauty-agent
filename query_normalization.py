"""Conservative spelling repair for general skincare language, not product IDs.

No numbers, strengths, shades or arbitrary brand names are rewritten.
"""
import difflib
import re

WORDS = ('sunscreen','moisturiser','moisturizer','sensitive','sensitivity','cleanser',
         'cleansing','fragrance','ingredients','ingredient','dandruff','treatment',
         'blackheads','whiteheads','pigmentation','scrubbing','exfoliation')
EXACT = {'suncreen':'sunscreen','sunscren':'sunscreen','sunscrn':'sunscreen',
         'moisturrizer':'moisturiser','moisturizr':'moisturiser','sensitve':'sensitive',
         'acen':'acne','salicilic':'salicylic','treatmnt':'treatment','fragnance':'fragrance'}


def normalize_spelling(text):
    def replace(match):
        word=match.group(0); lower=word.casefold()
        if lower in EXACT:
            return EXACT[lower]
        if lower in WORDS or len(lower)<6:
            return word
        candidates=[w for w in WORDS if w[0]==lower[0] and abs(len(w)-len(lower))<=2]
        found=difflib.get_close_matches(lower,candidates,n=2,cutoff=.88)
        # Do not guess when two different concepts have comparable scores.
        if not found:
            return word
        if len(found)>1 and found[0] not in ('moisturiser','moisturizer'):
            a=difflib.SequenceMatcher(None,lower,found[0]).ratio()
            b=difflib.SequenceMatcher(None,lower,found[1]).ratio()
            if a-b<.04:
                return word
        return found[0]
    return re.sub(r'\b[A-Za-z]+\b',replace,text)

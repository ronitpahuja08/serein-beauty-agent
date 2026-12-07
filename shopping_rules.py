"""Scope boundaries and shopping preferences shared by both entry points."""
import re
from query_normalization import normalize_spelling

UNSUPPORTED = re.compile(
    r'\b(?:pregnan\w*|breastfeed\w*|hair (?:loss|fall)|tattoo removal|remove a tattoo|share price|stock price|'
    r'laser treatment|dermatologists? (?:near|in)|toothpaste|microneedling|prescription dose|'
    r'chemical peel at home|skin cancer screening|botox|vitamin d dose)\b'
    r'|(?:coconut oil|olive oil|ghee|aloe vera).*(?:sunscreen|spf)|(?:spf|sunscreen).*(?:coconut oil|olive oil|ghee|aloe vera)',re.I)
PRIVATE = re.compile(r'@|https?://|\d{7,}|\b(?:phone|e-?mail|address|live in|name is|age|medic\w*|allerg\w*|pregnan\w*|rash|symptoms?|diagnos\w*|eczema|my|mera|meri|mujhe|i|me)\b',re.I)
BUDGET = re.compile(r'(?:₹|inr\s*|rs\.?\s*|under\s+|below\s+|budget\s*(?:is|of|:)?\s*|actually\s+|ab\s+)(\d{2,6})|^(\d{2,6})(?:\s*(?:tak|rupees))?$',re.I)
GROUPS = [('matte','glossy','satin','sheer'),('red','pink','brown','berry','mauve','plum','peach','rose','black','nude'),
          ('floral','woody','fresh','unscented','fragrance-free','scented'),('full coverage','light coverage')]


def normalize(message):
    message=normalize_spelling(message)
    product_request = bool(re.search(r'\b(?:face ?wash|cleanser|moisturi[sz]er|serum|sunscreen|shampoo)\b',message,re.I))
    message=re.sub(r'\b(?:chahiye|chahie)\b','recommend' if product_request else '',message,flags=re.I)
    message=re.sub(r'(?<=\d),(?=\d{3}\b)','',message)
    for pattern, word in [(r'\bsunscrn\b','sunscreen'),(r'\bacen\b','acne'),(r'\bsalicilic\b','salicylic'),
                          (r'\btreatmnt\b','treatment'),(r'\b(?:batao|suggest karo|dikhao)\b','recommend'),
                          (r'\b(?:muhase|pimples?|daane)\b','acne'), (r'\b(?:rukhi|sukhi) (?:skin|twacha)\b','dry skin'),
                          (r'\b(?:teliya skin|chipchipi skin|(?:super )?shiny by afternoon)\b','oily skin'),
                          (r'\b(?:baalon mein rusi|rusi|white flakes.*?hair)\b','dandruff'),
                          (r'\b(?:daag dhabbe|kaale daag)\b','dark spots')]:
        message=re.sub(pattern,word,message,flags=re.I)
    if re.search(r'\bke liye\b',message,re.I) and re.search(r'\b(?:face ?wash|cleanser|moisturi[sz]er|serum|sunscreen|shampoo)\b',message,re.I) and not re.search('recommend',message,re.I):
        message='recommend '+message
    return message


def preferences(old, new):
    retain=[x for x in old if not any(x in g and set(new).intersection(g) for g in GROUPS)]
    return list(dict.fromkeys(retain+new))


def page_key(title):
    return ' '.join(sorted(re.findall(r'[a-z0-9]+',title.lower(),re.ASCII)))

# Topic hints select a relevant source for an explicitly labelled fallback.
# Never infer a condition from a symptom, or use the hint as a retrieval score.
GUIDES = [
    (r'uva|uvb|\bspf\b|sunscr(?:ee)?n', 'sunscreen-selection-aad'),
    (r'unscented', 'sensitive'),
    (r'patch test|small area', 'patch'),
    (r'eczema', 'atopic-eczema-nhs'),
    (r'earring|jewellery|contact dermatitis', 'contact-dermatitis-nhs'),
    (r'rosacea|spicy food|facial redness', 'rosacea-nhs'),
    (r'dandruff|flakes.*scalp|flaky scalp', 'dandruff-nhs'),
    (r'dark spots|brown marks|pigmentation', 'dark-spots-darker-skin-aad'),
    (r'oily skin|shiny t.zone|oil off|shine', 'oily-skin-aad'),
    (r'dry skin|shower|flaky skin', 'dry-skin-relief-aad'),
    (r'sensitive skin|skin sensitive', 'sensitive-skin-dermnet'),
    (r'blackheads?|whiteheads?|acne|salicylic', 'acne-nhs'),
]


def guide_for(text):
    for pattern, key in GUIDES:
        if re.search(pattern,text,re.I):
            return 'guide-'+key
    return None

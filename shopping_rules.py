"""Scope boundaries and shopping preferences shared by both entry points."""
import re

UNSUPPORTED = re.compile(
    r'\b(?:pregnan\w*|breastfeed\w*|hair (?:loss|fall)|tattoo removal|remove a tattoo|share price|stock price|'
    r'laser treatment|dermatologists? (?:near|in)|toothpaste|microneedling|prescription dose|'
    r'chemical peel at home|skin cancer screening|botox|vitamin d dose)\b'
    r'|(?:coconut oil|olive oil|ghee|aloe vera).*(?:sunscreen|spf)|(?:spf|sunscreen).*(?:coconut oil|olive oil|ghee|aloe vera)',re.I)
PRIVATE = re.compile(r'@|https?://|\d{7,}|\b(?:phone|e-?mail|address|live in|name is|age|medic\w*|allerg\w*|pregnan\w*|rash|symptoms?|diagnos\w*|eczema|my|mera|meri|mujhe|i|me)\b',re.I)
BUDGET = re.compile(r'(?:₹|inr\s*|rs\.?\s*|under\s+|below\s+|budget\s*(?:is|of|:)?\s*|actually\s+|ab\s+)(\d{2,6})|^(\d{2,6})(?:\s*(?:tak|rupees))?$',re.I)
GROUPS = [('matte','glossy','satin','sheer'),('red','pink','brown','berry','mauve','plum','peach','rose','black','nude'),
          ('floral','woody','fresh','unscented','fragrance-free'),('full coverage','light coverage')]


def normalize(message):
    message=re.sub(r'(?<=\d),(?=\d{3}\b)','',message)
    for pattern, word in [(r'\b(?:chahiye|chahie|batao|suggest karo|dikhao)\b','recommend'),
                          (r'\b(?:muhase|pimples?|daane)\b','acne'), (r'\b(?:rukhi|sukhi) (?:skin|twacha)\b','dry skin'),
                          (r'\b(?:teliya skin|chipchipi skin|shiny by afternoon)\b','oily skin'),
                          (r'\b(?:baalon mein rusi|rusi|white flakes.*?hair)\b','dandruff'),
                          (r'\b(?:daag dhabbe|kaale daag)\b','dark spots')]:
        message=re.sub(pattern,word,message,flags=re.I)
    if re.search(r'\b(?:ke liye|kya karu|kya karna|kaise)\b',message,re.I) and not re.search('recommend',message,re.I):
        message='recommend '+message
    return message


def preferences(old, new):
    retain=[x for x in old if not any(x in g and set(new).intersection(g) for g in GROUPS)]
    return list(dict.fromkeys(retain+new))


def page_key(title):
    return ' '.join(sorted(re.findall(r'[a-z0-9]+',title.lower(),re.ASCII)))

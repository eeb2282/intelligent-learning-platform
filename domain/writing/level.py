"""Writing-level estimate and Writing Development Profile (deterministic, offline, standard library only).

Founder-approved deviation from Charter §12 ("no grade-level equivalence"): children aged 10-11 see an
*estimated* writing level, in the spirit of the readability statistics Microsoft Word used to show. To stay
honest about what is measured, this module keeps three things apart:

1. **Text complexity (readability).** Published formulas, implemented exactly (see ``flesch_reading_ease``
   and friends). They measure how hard a text is to read (long sentences, long words), NOT how well it is
   written. A run-on sentence raises them. They are shown separately and never feed the writing level.
2. **Writing maturity measures.** Clause structure (approximate T-units), sentence-length variety, opening
   variety, lexical diversity (MTLD), academic/precise vocabulary, cohesion, paragraphing and mechanics.
3. **Writing Development Profile.** Six traits (Ideas & development, Organisation, Sentence fluency &
   structure, Word choice, Conventions, Voice/style), each placed on a developmental scale
   ``Grade 3-4 · Grade 5-6 · Grade 7-8 · Grade 9-10 · Grade 11-12 · College`` by explicit, documented
   criteria (``TRAIT_RULES`` below; the same numbers produce the "what moves you up" lines). The overall
   estimate is conservative: the median of the six traits, capped at one band above the weaker of
   Conventions and Organisation.

Rules that keep the estimate honest
-----------------------------------
* Nothing is estimated under ``MIN_WORDS`` (100) words: "write more to get a level" (Charter §12: never a
  level for one sentence). The level-check page asks for at least ``CHECK_MIN_WORDS`` (150).
* Every result says "estimate, not a test result". It is not validated against independently scored
  samples; it was only checked against an original reference set written at intended levels
  (tests_domain/test_writing_level.py), which shows the ordering is sensible, nothing more.
* Long sentences alone cannot raise the level: sentence maturity is measured per *main clause* (a run-on
  "and then ... and ..." is split into its main clauses), run-ons count against Conventions, and the
  Conventions/Organisation cap stops one inflated measure from lifting the whole estimate.
* No generative AI, no network, no randomness: the same text always gives the same result.

Approximate scale anchors for main-clause length and clauses per main clause follow the classic
developmental T-unit findings (Hunt, 1965: roughly 9 words per T-unit in grade 4, 11.5 in grade 8, 14.4 in
grade 12 and about 20 for skilled adults); other anchors were set on the reference set and are provisional.
"""
import math
import re
import statistics

from . import analyzer as A
from . import sentences as S

VERSION = "ILP-WRITE-level-provisional-1"
MIN_WORDS = 100
CHECK_MIN_WORDS = 150
SMOG_MIN_SENTENCES = 30
BANDS = ("Grade 3–4", "Grade 5–6", "Grade 7–8", "Grade 9–10", "Grade 11–12", "College")
NOT_A_TEST = "Estimate, not a test result"
CAVEAT = ("This is an automatic estimate from countable features of the writing (sentence structure, vocabulary, "
          "linking words, paragraphs, punctuation). It is not a test score and has not been checked against "
          "independently marked samples. Text complexity (readability) measures how hard a text is to read, "
          "not how good it is.")

# ---------------------------------------------------------------------------------------------------------------
# Words, sentences, syllables
# ---------------------------------------------------------------------------------------------------------------

_TOKEN = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")
_ALPHA = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)*")


def _norm(text):
    return (text or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", " — ")


def tokens(text):
    """Words as Microsoft-Word-style readability counts them: letters/digits, keeping contractions together."""
    return _TOKEN.findall(_norm(text))


def _lw(text):
    return [w.lower() for w in _ALPHA.findall(_norm(text))]


# Words the rules below get wrong. Counts follow dictionary syllabification (Merriam-Webster style).
SYLLABLE_EXCEPTIONS = {
    "the": 1, "people": 2, "business": 2, "businesses": 3, "wednesday": 2, "evening": 2, "evenings": 2,
    "area": 3, "areas": 3, "idea": 3, "ideas": 3, "ideal": 3, "create": 2, "creates": 2, "created": 3,
    "creating": 3, "creation": 3, "creations": 3, "creative": 3, "creativity": 5, "react": 2, "reacts": 2,
    "reacted": 3, "reacting": 3, "reaction": 3, "reactions": 3, "reality": 4, "realistic": 4, "realise": 3,
    "realize": 3, "realised": 3, "realized": 3, "realising": 4, "realizing": 4, "science": 2, "sciences": 3,
    "scientist": 3, "scientists": 3, "scientific": 4, "poem": 2, "poems": 2, "poet": 2, "poets": 2, "poetry": 3,
    "poetic": 3, "museum": 3, "museums": 3, "leopard": 2, "leopards": 2, "recipe": 3, "recipes": 3,
    "simile": 3, "similes": 3, "apostrophe": 4, "catastrophe": 4, "karate": 3, "coyote": 3, "goodbye": 2,
    "familiar": 3, "peculiar": 3, "brilliant": 2, "italian": 3, "persuade": 2, "persuades": 2, "persuaded": 3,
    "tuesday": 2, "blueberry": 3, "blueberries": 3, "argue": 2, "argues": 2, "argued": 2, "soldier": 2,
    "soldiers": 2, "frontier": 2, "frontiers": 2, "cashier": 2, "glacier": 2, "glaciers": 2, "pier": 1,
    "piers": 1, "tier": 1, "tiers": 1, "element": 3, "elements": 3, "implement": 3, "implements": 3,
    "supplement": 3, "complement": 3, "cement": 2, "cooperate": 4, "cooperation": 5, "coordinate": 4,
    "coordination": 5, "geography": 4, "geometry": 4, "geology": 4, "naive": 2, "being": 2, "beings": 2,
    "patient": 2, "patients": 2, "ancient": 2, "efficient": 3, "sufficient": 3, "conscience": 2,
    "shoelace": 2, "someone": 2, "something": 2, "sometimes": 2, "somewhere": 2, "somehow": 2, "somebody": 3,
    "therefore": 2, "whereas": 2, "whenever": 3, "homework": 2, "lifetime": 2, "timeline": 2, "statement": 2,
    "every": 3, "everyone": 3, "everything": 3, "everywhere": 3, "everybody": 4, "lion": 2, "lions": 2,
    "quiet": 2, "quietly": 3, "diet": 2, "client": 2, "clients": 2, "audience": 3, "experience": 4,
    "experiences": 5, "experienced": 4, "ingredient": 4, "ingredients": 4, "obedient": 4, "convenient": 4,
    "really": 2, "real": 1, "fire": 1, "hour": 1, "hours": 1, "our": 1, "ours": 1, "every's": 3,
    "naturally": 4, "chocolate": 3, "different": 3, "favourite": 3, "favorite": 3, "vegetable": 4,
    "vegetables": 4, "interesting": 4, "comfortable": 4, "camera": 3, "temperature": 4, "temperatures": 4,
}

_VOWELS = set("aeiouy")


def _vowel_mask(w):
    """'y' is a consonant at the start and between a vowel and a following vowel (beyond, player)."""
    mask = []
    for i, c in enumerate(w):
        if c in "aeiou":
            mask.append(True)
        elif c == "y":
            prev_v = i > 0 and w[i - 1] in "aeiou"
            next_v = i + 1 < len(w) and w[i + 1] in "aeiou"
            mask.append(not (i == 0 or (prev_v and next_v)))
        else:
            mask.append(False)
    return mask


def _syllables_word(w):
    if w in SYLLABLE_EXCEPTIONS:
        return SYLLABLE_EXCEPTIONS[w]
    if w.endswith("'s") and w[:-2] in SYLLABLE_EXCEPTIONS:
        return SYLLABLE_EXCEPTIONS[w[:-2]]
    w = w.replace("'", "")
    if not w:
        return 0
    mask = _vowel_mask(w)
    groups = sum(1 for i, v in enumerate(mask) if v and (i == 0 or not mask[i - 1]))
    n = groups
    cons = lambda i: 0 <= i < len(w) and not mask[i]  # noqa: E731
    L = len(w)
    # silent final -e (make, the) but not -le after a consonant (table) or consonant+re (centre)
    if L > 2 and w.endswith("e") and cons(L - 2) and not w.endswith("le"):
        if not (w.endswith("re") and L > 3 and w[-3] in "bcdgkpt"):
            n -= 1
    elif L > 3 and w.endswith("le") and not cons(L - 3):
        n -= 1                                                        # whole, smile
    elif L > 3 and w.endswith("le") and w[-3] == "l":
        n -= 1
    # -es / -ed endings that add no syllable
    if L > 3 and w.endswith("es") and cons(L - 3):
        if not (w[-3] in "sxzcg" or w.endswith(("ches", "shes")) or
                (w[-3] == "l" and cons(L - 4) and w[-4] != "l") or
                (w[-3] == "r" and L > 4 and w[-4] in "bcdgkpt")):
            n -= 1
    elif L > 3 and w.endswith("ed") and cons(L - 3) and w[-3] not in "td":
        if not (w[-3] == "l" and cons(L - 4) and w[-4] not in "lrw"):
            n -= 1
    # silent e before a suffix (lovely, careful, hopeless, movement, closeness)
    if re.search(r"[aeiou][^aeiouy]e(ly|ful|fully|less|lessly|ness|ment|ments|some)$", w):
        n -= 1
    # -que / -gue (unique, league)
    if re.search(r"[qg]ue$", w) and L > 4:
        n -= 1
    # vowel pairs that are two syllables
    for pat in (r"[^ctsgln]ia|[^ctsg]lia(?!n)|[^ctgl]ian", r"(?<![tscgxln])io|(?<!l)lio", r"(?<![gp])eo(?!u)", r"(?<![qg])ua",
                r"(?<![qg])ue(?![sd]?$)", r"iet", r"[^ct]ien[ct]", r"ium$", r"uou", r"[^gc]eous", r"ism$", r"asm$", r"iasm", r"ier$",
                r"iest$"):
        n += len(re.findall(pat, w))
    if re.search(r"ing$|ings$", w):
        k = w.rfind("ing")
        if k > 0 and mask[k - 1]:
            n += 1                                                   # going, seeing, flying
    return max(1, n)


def syllables(word):
    """Syllables in one word (rules + exceptions; hyphenated words count each part; digits count one each)."""
    word = _norm(word).lower().strip()
    if not word:
        return 0
    if word.isdigit():
        return min(len(word), 6)
    parts = [p for p in re.split(r"[-\s]+", word) if p]
    total = 0
    for p in parts:
        p = re.sub(r"[^a-z']", "", p)
        if p:
            total += _syllables_word(p)
    return total


def split_sentences(text):
    """Sentence segments that contain at least one word (uses the academy's sentence splitter)."""
    return [seg["norm"] for seg in S.split(text or "") if _TOKEN.search(seg["norm"])]


def split_paragraphs(text):
    t = _norm(text).strip()
    if not t:
        return []
    blocks = [b.strip() for b in re.split(r"\n\s*\n", t) if b.strip()]
    if len(blocks) == 1:
        blocks = [b.strip() for b in t.splitlines() if b.strip()]
    return blocks


# ---------------------------------------------------------------------------------------------------------------
# 1. Readability formulas (exact published constants)
# ---------------------------------------------------------------------------------------------------------------

def flesch_reading_ease(words, sentences, syllables_):
    """Flesch (1948): 206.835 - 1.015 (words/sentences) - 84.6 (syllables/words)."""
    return 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables_ / words)


def flesch_kincaid_grade(words, sentences, syllables_):
    """Kincaid et al. (1975), the grade formula in Microsoft Word: 0.39 (W/S) + 11.8 (Syl/W) - 15.59."""
    return 0.39 * (words / sentences) + 11.8 * (syllables_ / words) - 15.59


def coleman_liau(words, sentences, letters):
    """Coleman & Liau (1975): 0.0588 L - 0.296 S - 15.8; L = letters per 100 words, S = sentences per 100 words."""
    return 0.0588 * (letters / words * 100) - 0.296 * (sentences / words * 100) - 15.8


def automated_readability_index(words, sentences, characters):
    """Smith & Senter (1967): 4.71 (characters/words) + 0.5 (words/sentences) - 21.43."""
    return 4.71 * (characters / words) + 0.5 * (words / sentences) - 21.43


def smog(sentences, polysyllables):
    """McLaughlin (1969): 1.0430 sqrt(polysyllables x 30 / sentences) + 3.1291 (valid for 30+ sentences)."""
    return 1.0430 * math.sqrt(polysyllables * 30 / sentences) + 3.1291


def grade_band_label(grade):
    """Readability consensus as a band: 'about Grade 6', 'Grades 9–10', 'Grades 11–12', 'college'."""
    g = round(grade)
    if g <= 2:
        return "Grade 2 or below"
    if g <= 8:
        return f"about Grade {g}"
    if g <= 10:
        return "Grades 9–10"
    if g <= 12:
        return "Grades 11–12"
    return "college"


def readability(text):
    toks = tokens(text)
    sents = split_sentences(text)
    w, s = len(toks), max(1, len(sents))
    if not w:
        return None
    syl = [syllables(t) for t in toks]
    letters = sum(sum(ch.isalnum() for ch in t) for t in toks)
    sy = sum(syl)
    poly = sum(1 for x in syl if x >= 3)
    out = {
        "words": w, "sentences": len(sents), "syllables": sy, "letters": letters, "polysyllables": poly,
        "words_per_sentence": round(w / s, 1), "syllables_per_word": round(sy / w, 2),
        "flesch_reading_ease": round(flesch_reading_ease(w, s, sy), 1),
        "flesch_kincaid_grade": round(flesch_kincaid_grade(w, s, sy), 1),
        "coleman_liau": round(coleman_liau(w, s, letters), 1),
        "ari": round(automated_readability_index(w, s, letters), 1),
        "smog": None, "smog_note": f"needs more text ({SMOG_MIN_SENTENCES}+ sentences)",
    }
    grades = [out["flesch_kincaid_grade"], out["coleman_liau"], out["ari"]]
    if len(sents) >= SMOG_MIN_SENTENCES:
        out["smog"] = round(smog(len(sents), poly), 1)
        out["smog_note"] = ""
        grades.append(out["smog"])
    consensus = statistics.median(grades)
    out["consensus_grade"] = round(consensus, 1)
    out["band"] = grade_band_label(consensus)
    out["label"] = "Text complexity"
    return out


# ---------------------------------------------------------------------------------------------------------------
# 2. Writing maturity measures
# ---------------------------------------------------------------------------------------------------------------

def _forms(words_):
    out = set()
    for h in words_.split():
        out |= {h, h + "s", h + "es", h + "ed", h + "d", h + "ing", h + "ly", h + "al", h + "ally"}
        if h.endswith("e"):
            out |= {h[:-1] + "ing", h[:-1] + "ion", h[:-1] + "ions", h[:-1] + "y"}
        if h.endswith("y"):
            out |= {h[:-1] + "ies", h[:-1] + "ied", h[:-1] + "ily"}
        if h.endswith("t"):
            out |= {h + "ion", h + "ions"}
        if h.endswith(("is",)):
            out.add(h[:-2] + "es")
    return out


# An original list of ~600 Tier-2 / academic words (headwords; inflections are generated). Chosen for
# usefulness across subjects at Grades 5-12; very common words (important, different, problem) are left out.
ACADEMIC_HEADWORDS = """
abandon abstract abundant accelerate access accessible accommodate accompany accomplish accountability accumulate
accurate achieve acknowledge acquaint acquire adapt adaptation adequate adjacent adjust adverse adversity advocate
affect affirm aggregate allege alleviate allocate allude alter alternative alternatively ambiguous ambition
ambitious amend ample analogy analyse analyze analysis anticipate anxious apparent apprehensive approach
appropriate approximate approximately arbitrary archaeology argument arguably articulate artefact artifact aspect
aspiration aspire assemble assert assess assign assimilate assist assume assumption assure astonish atmosphere
attain attitude attribute augment authentic authority autonomy available barrier beneficial benefit benevolent bias
biodiversity brief candid capable capacity category cautious cease challenge characteristic chronicle
circumstance cite citizen civic civilisation civilization clarify classify coherent cohesive coincide collaborate
collapse collective colony commemorate commence commend comment commit commodity communicate community compassion
compatible compel compelling compensate competent compile complement complex comply component comprehend
comprehensive comprise compute conceive concede concentrate concept conclude concise concurrent condone conduct
confer confine confirm conflict conform confront conscious consensus consent consequence consequently conservation
conserve considerable considerably consist consistent conspicuous constant constitute constrain construct consult
consume consumption contemplate contemporary contend context contradict contrary contrast contribute controversy
convene convention conventional conversely convert convey convict convince cooperate coordinate core correlate
correlation correspond counterargument credible crucial cultivate culminate cumulative curious curtail cycle
cynical data daunting debate decade decisive decline dedicate deduce deficient deficit define definite deliberate
deliberately democracy demonstrate denote denounce deny deplete depict deprive derive designate desolate despite
detect deter deteriorate detrimental determine devise devote diligent dilemma dilute dimension diminish discern
disclose discourse discrepancy discriminate discrimination dismay disparity disperse displace display dispose
disrupt dissent distinct distinctive distinguish distort distribute diverse diversity divert document domain
dominant drawback dubious durable duration dwindle dynamic dynasty economy ecosystem efficient elaborate element
elicit eliminate eloquent embody emerge eminent emission emphasis emphasise emphasize empathy empirical empower
enable encounter endeavour endeavor endorse endure enhance enormous enrich ensure entirely entity enumerate
envision epoch equate equitable equity equivalent era eradicate erode erosion erratic escalate essential
essentially establish estimate ethic ethical evaluate eventual evident evidence evolve evolution exceed exclude
exemplify exert exhaustive exhibit expand expertise explicit exploit expose exquisite external extract facilitate
factor fallacy feasible feature finite flawed flourish fluctuate focus formulate foster foundation fragile fragment
framework frequently frustrate function fundamental furthermore futile generate generation generous genuine global
gradually grant guarantee habitat hence heritage hesitate hierarchy highlight hinder holistic hostile hypothesis
hypothetical identical identify ideology illustrate immense immerse impact impartial impede imperative implement
implication implicit imply impose inadequate incentive incidence inclusive incompatible inconsistent incorporate
increasingly indicate indispensable individual induce inequality inevitable inevitably infer inference influence
influential influx infrastructure ingenious inhabit inherent inherit inhibit initial initially initiate initiative
innate innovate innovation innovative insight inspect instance integral integrate integrity intense interact
intermediate internal interpret interval intervene intricate intrinsic intuitive invaluable invest investigate
invoke irony ironic irrelevant irrigation isolate jeopardise jeopardize justify largely legislation legitimate
likewise limitation linger logic lucid magnitude maintain mandate manipulate manuscript margin marginal mature
maximise maximize mechanism mediate melancholy merely metaphor meticulous migrate minimal minimise minimize
mitigate mobilise mobilize moderate modify monitor moreover motive mutual narrative negate network neutral
nevertheless nonetheless norm nostalgia nostalgic notable notably notion notorious nuance nurture objective
obligation obscure observe obsolete obtain obvious occupy occur ominous omit ongoing optimal optimistic option
orient outcome overall overlap paradigm paradox paramount parallel parameter partially participate passive
perceive perpetuate persevere persist perspective pertinent pervasive pessimistic phase phenomenon philosophy
plausible policy ponder portion pose potential pragmatic precede precedent precise predecessor predict predominant
predominantly prejudice preliminary presumably presume prevalent previous primarily primary prime principal
principle prior priority privilege proceed process proficient profound prohibit prolific prolong prominent promote
proponent proportion prospect prosper protocol provoke prudent psychology pursue qualitative quantitative radical
random range ratio rational rebuttal reconcile redundant refine refute regardless regime region regulate regulation
reinforce reiterate reject relatively relevant reliable reluctant reluctance rely remarkable remedy render
renewable replicate reside resilient resilience resolve resource respond restore restrain restrict retain
retrospect reveal revenue reverse revise revolution rigid rigorous robust scarce scarcity scenario scheme scope
scrutinise scrutinize scrutiny sector secure seek sequence serene shift significance significant similar
simultaneous simultaneously skeptical sceptical solely solemn somewhat sophisticated source specific specifically
specify speculate sphere spontaneous stable stagnant statistic status stimulate strategy structure subjective
subordinate subsequent subsequently substantial substantiate substitute subtle succinct sufficient summary
superficial supersede supplement surplus survey susceptible suspend sustain sustainable symbol symbolise symbolize
tangible technique tedious temporary tentative terminate theme theory thereby thesis thorough thrive thus tolerate
trace tradition tranquil transfer transform transient transition transmit transparent trend trigger trivial
ubiquitous ultimate ultimately undergo underlie undermine undertake undoubtedly unprecedented uphold urban utilise
utilize valid vast verify viable viewpoint vigilant violate virtually visible vision vital vivid volume voluntary
vulnerable warrant welfare whereas whereby widespread yield
"""
ACADEMIC_LIST = sorted(set(ACADEMIC_HEADWORDS.split()))
ACADEMIC_FORMS = _forms(" ".join(ACADEMIC_LIST))

# Cohesion: linking words grouped by the relationship they signal. "basic" ones appear early in development.
TRANSITIONS = {
    "addition": ("also", "in addition", "furthermore", "moreover", "additionally", "besides", "not only", "as well as"),
    "sequence": ("first", "firstly", "secondly", "next", "then", "after that", "afterwards", "finally", "lastly",
                 "meanwhile", "later", "eventually", "at first", "subsequently", "initially", "before long"),
    "time shift": ("that night", "that morning", "the next day", "a week later", "years later", "by the end",
                   "for the first time", "as a child", "only after", "at that moment", "for a moment", "by then",
                   "until then", "in the end", "the following", "decades ago", "for generations", "throughout",
                   "since then", "from then on", "at last"),
    "contrast": ("however", "but", "yet", "on the other hand", "in contrast", "instead", "whereas", "nevertheless",
                 "nonetheless", "conversely", "rather than", "unlike", "by contrast"),
    "cause": ("because", "therefore", "as a result", "consequently", "thus", "hence", "due to", "in turn", "this means",
              "which means", "for this reason", "accordingly", "so that", "since"),
    "example": ("for example", "for instance", "such as", "in particular", "specifically", "to illustrate", "namely",
                "including"),
    "emphasis": ("indeed", "in fact", "above all", "most importantly", "notably", "undoubtedly", "especially"),
    "comparison": ("similarly", "likewise", "in the same way", "just as", "compared with", "compared to", "equally"),
    "conclusion": ("in conclusion", "overall", "in summary", "to sum up", "ultimately", "in short", "all in all",
                   "to conclude", "in the end"),
    "condition": ("if", "unless", "otherwise", "provided that", "as long as", "in that case", "only if"),
    "concession": ("admittedly", "although", "even though", "though", "despite", "in spite of", "even so", "granted",
                   "of course", "it is true that"),
}
BASIC_LINKS = {"also", "first", "firstly", "next", "then", "after that", "finally", "lastly", "later", "but", "that night",
               "the next day", "that morning",
               "because", "since", "so that", "such as", "in the end", "at first", "especially", "of course"}

SUBJECT_PRONOUNS = {"i", "he", "she", "it", "we", "they", "you", "there", "this", "that", "these", "those", "who",
                    "one", "someone", "everyone", "nobody", "people"}
DETERMINERS = {"the", "a", "an", "my", "your", "his", "her", "its", "our", "their", "this", "that", "these",
               "those", "some", "many", "most", "each", "every", "no", "any", "several", "few", "all", "both",
               "such", "another", "other", "much", "more"}
AUXILIARIES = {"am", "is", "are", "was", "were", "be", "been", "being", "has", "have", "had", "do", "does", "did",
               "can", "could", "will", "would", "shall", "should", "may", "might", "must", "isn't", "wasn't",
               "aren't", "weren't", "don't", "doesn't", "didn't", "can't", "couldn't", "won't", "wouldn't",
               "shouldn't", "hasn't", "haven't", "hadn't"}
_EXTRA_VERB_HEADS = """
argue suggest show reveal depend require allow provide become remain seem appear include involve affect cause create
increase reduce protect consider believe claim prove explain describe mean matter lead offer contain help support
rely assume persuade influence determine encourage prevent ensure produce develop maintain achieve observe notice
replace struggle survive spread rise fall flow reach serve risk fear expect hope recognise recognize treat teach
learn grow change continue lose leave meet depend face remember forget wonder imagine decide refuse resign examine
play stand sit hold bring turn begin keep tell ask feel find give know think take make say see come go get look
want use work call try need put let set seems lies lay lie sat stood held brought told felt found gave knew thought
took made said saw came went got
"""
VERBISH = (set(A.VERBS) | set(getattr(S, "PRECISE", ())) | set(getattr(S, "EXTRA_VERBS", ()))
           | set(getattr(A, "PAST_IRREGULAR", ())) | AUXILIARIES | _forms(_EXTRA_VERB_HEADS)
           | {w for w in ACADEMIC_FORMS if w.endswith(("ed", "es")) and len(w) > 4})
_NOT_VERB = {"need", "needs", "red", "bed", "hundred", "seed", "speed", "feed", "shed", "weed", "sled", "indeed",
             "kind", "ones", "times", "lives", "things", "series", "species", "news", "glasses", "clothes", "yes",
             "united", "sacred", "naked", "wicked", "ragged", "beloved", "aged", "learned", "crooked"}


def _verbish(w):
    if w in _NOT_VERB:
        return False
    return w in VERBISH or (len(w) >= 5 and w.endswith("ed")) or w.endswith(("n't", "'re", "'ve", "'ll", "'m", "'d"))


SUBORD_STRONG = ("although", "because", "unless", "whereas", "whenever", "wherever", "whether", "though", "if")
SUBORD_WEAK = ("when", "after", "before", "since", "until", "till", "once", "while", "as", "where")
RELATIVES = ("who", "whom", "whose", "which")
PREPOSITIONS = {"in", "on", "at", "after", "before", "during", "with", "without", "despite", "across", "through",
                "under", "over", "behind", "beside", "near", "inside", "outside", "above", "below", "between",
                "around", "beyond", "throughout", "within", "among", "along", "against", "toward", "towards", "from",
                "by", "for", "of", "into", "onto", "upon", "like", "unlike", "except", "since", "until"}
OPENING_ADVERBIALS = {"suddenly", "however", "therefore", "meanwhile", "eventually", "finally", "later",
                      "yesterday", "today", "tomorrow", "sometimes", "often", "once", "still", "instead", "yet",
                      "nevertheless", "consequently", "moreover", "furthermore", "first", "second", "next", "then",
                      "afterwards", "now", "soon", "perhaps", "admittedly", "indeed", "thus", "hence", "rather",
                      "similarly", "likewise", "overall", "ultimately", "certainly", "clearly", "only", "few",
                      "even", "here", "never", "always", "already", "lying", "standing", "walking", "to"}


def _clause_profile(sent):
    """Approximate clause analysis of one sentence (documented heuristics, not a parser).

    * main clauses (T-units): 1, plus each 'and/but/so/or/yet' or ';' that starts a new subject + verb after a
      clause that already has a verb, plus a comma splice (', it was ...');
    * subordinate clauses: strong subordinators (because, although, if, whether ...) always; weak ones (when,
      after, before, since, until, as, where, while) only when a verb follows within six words before a comma;
      relative pronouns (who, which, whose, whom) after the first word; 'that' + subject or verb;
    * reduced clauses (counted as half): an -ing/-ed participial opening followed by a comma, or ', -ing ...'.
    """
    s = _norm(sent)
    ws = _lw(s)
    n = len(ws)
    is_q = s.rstrip().rstrip("\"')").endswith("?")
    tunits, subs, reduced, appos = 1, 0.0, 0.0, 0
    toks = re.findall(r"[a-z]+(?:'[a-z]+)*|[,;:.!?]", s.lower())
    wpos = [k for k, tk in enumerate(toks) if tk[0].isalpha()]
    has_verb_since = False
    for i, w in enumerate(ws):
        nxt = ws[i + 1] if i + 1 < n else ""
        if _verbish(w):
            has_verb_since = True
        if w in ("and", "but", "so", "or", "yet") and i > 0 and has_verb_since and nxt:
            ahead = ws[i + 1:i + 5]
            starts_clause = (nxt in SUBJECT_PRONOUNS - {"that", "who"} and len(ahead) > 1 and
                             (_verbish(ahead[1]) or (len(ahead) > 2 and _verbish(ahead[2])))) or \
                            (nxt in ("then", "suddenly", "later") and len(ahead) > 2 and ahead[1] in SUBJECT_PRONOUNS)
            if not starts_clause and nxt in DETERMINERS and len(ahead) >= 3:
                starts_clause = (_verbish(ahead[2]) and ahead[2] not in DETERMINERS) or (len(ahead) > 3 and _verbish(ahead[3]) and not _verbish(ahead[2]))
            if starts_clause:
                tunits += 1
                has_verb_since = False
        if w in SUBORD_STRONG:
            subs += 1                                    # because, although, (even) though, if, whether …
        elif w in SUBORD_WEAK and not (is_q and i == 0 and w in ("when", "where")):
            if w == "as":
                if nxt in SUBJECT_PRONOUNS - {"that", "who", "this"} and any(_verbish(x) for x in ws[i + 2:i + 4]):
                    subs += 1
                elif nxt in ("if", "though"):
                    pass
            elif w == "while" and i > 0 and ws[i - 1] in ("a", "the", "worth"):
                pass
            elif i < len(wpos):
                upto = []                                # words after it, up to the next punctuation mark
                for tk in toks[wpos[i] + 1:]:
                    if not tk[0].isalpha():
                        break
                    upto.append(tk)
                if any(_verbish(x) for x in upto[:6]):
                    subs += 1
        elif w in RELATIVES and i > 0 and not (is_q and i == 0):
            subs += 1
        elif w == "that" and 0 < i < n - 1 and ws[i - 1] not in ("so", "now", "such", "in", "like", "all"):
            if nxt in SUBJECT_PRONOUNS - {"that"} or nxt in DETERMINERS - {"that"} or (_verbish(nxt) and nxt not in ("is", "was")):
                subs += 1
            elif nxt in ("is", "was", "are", "were", "has", "had", "can", "could", "will", "would", "might", "may"):
                subs += 1
    # participial openings ("Turning the corner, ..."; "Exhausted by the climb, ...")
    first = ws[0] if ws else ""
    head = s.split(",")[0] if "," in s else ""
    if head and len(_lw(head)) <= 10 and (first.endswith("ing") and len(first) > 4 and first not in ("during", "nothing", "something", "everything", "morning", "evening", "being")
                                         or (first.endswith(("ed", "en")) and len(first) > 4 and first not in ("when", "then", "often", "even"))):
        reduced += 1
    reduced += len(re.findall(r", (?!and |but |or |so |nothing|something|everything|morning|evening|during|being)[a-z]+ing\b", s.lower()))
    # appositives: ", a/an/the ... ," between commas, or a capitalised name after ", "
    appos += len(re.findall(r", (?:a|an|the|one of|my|his|her|their|its|our) [a-z' -]{2,40}?,", s.lower()))
    # semicolons that join two clauses; comma splices
    for part in s.split(";")[1:]:
        if len(_lw(part)) >= 3:
            tunits += 1
    splice = comma_splice(s)
    if splice:
        tunits += 1
    return {"words": n, "tunits": tunits, "subs": subs, "reduced": reduced, "appositives": appos, "question": is_q,
            "splice": splice}


_CLAUSE_LEAD = set(SUBORD_STRONG) | set(SUBORD_WEAK) | {"and", "but", "so", "or", "yet", "then", "which", "who",
                                                         "that", "even", "instead", "rather", "not"} | PREPOSITIONS


def comma_splice(sent):
    """Two complete sentences joined only by a comma ('We had cake, it was chocolate.').

    Counted only when the part before the comma is itself a clause with a subject and a verb and does not
    begin with a joining word, a preposition or an -ing/-ed phrase ('Three moves later, I had …' and
    'Walking home, I replayed …' are correct and are not counted)."""
    s = _norm(sent)
    low = re.sub(r'"[^"]*"', " ", s.lower())
    if re.match(r"\W*(when|if|although|because|after|before|while|as|since|though|once|until|unless|whenever)\b", low):
        return None
    for m in re.finditer(r",\s+(then\s+)?(i|he|she|it|we|they|there|you)\s+([a-z']+)", low):
        if not _verbish(m.group(3)):
            continue
        left = re.split(r"[,;:]", low[:m.start()])[-1]
        lw = _lw(left)
        if len(lw) < 3 or lw[0] in _CLAUSE_LEAD or lw[0].endswith("ing") or (lw[0].endswith("ed") and len(lw[0]) > 4):
            continue
        subj = next((k for k, w in enumerate(lw) if w in SUBJECT_PRONOUNS - {"that", "who"} or w in DETERMINERS), None)
        if subj is None or not any(_verbish(w) for w in lw[subj + 1:subj + 5]):
            continue
        if low.count(",") >= 2 and re.search(r",\s*(and|or)\b", low[m.end():]):
            continue
        return (lw[-1] + ", " + m.group(2) + " " + m.group(3))
    return None


def _opening_kind(sent):
    ws = _lw(sent)
    if not ws:
        return "none"
    f = ws[0]
    s = _norm(sent).lstrip()
    if s.startswith('"'):
        return "dialogue"
    if f in SUBORD_STRONG or (f in ("when", "after", "before", "since", "until", "once", "while", "as") and len(ws) > 2):
        return "clause"
    if f in PREPOSITIONS and f not in ("like", "for", "of", "by"):
        return "phrase"
    if f.endswith("ly") and len(f) > 4 and f not in ("only", "family", "early", "likely", "lonely", "holy", "ugly", "rally"):
        return "adverb"
    if f in OPENING_ADVERBIALS:
        return "adverb"
    if (f.endswith("ing") or f.endswith("ed")) and len(f) > 4 and "," in " ".join(s.split()[:8]):
        return "participle"
    if any(s.lower().startswith(t + " ") or s.lower().startswith(t + ",") for t in
           ("for example", "for instance", "in addition", "as a result", "on the other hand", "in contrast",
            "by contrast", "in conclusion", "in fact", "of course", "at first", "in the end", "after that")):
        return "adverb"
    return "subject"


def mtld(words, threshold=0.72):
    """Measure of Textual Lexical Diversity (McCarthy & Jarvis, 2010): mean of forward and backward passes.

    A factor ends each time the running type-token ratio falls to the threshold (0.72); the remainder
    counts as a partial factor (1 - TTR) / (1 - 0.72). MTLD = tokens / factors."""
    def one(seq):
        factors, types, count = 0.0, set(), 0
        for t in seq:
            count += 1
            types.add(t)
            if len(types) / count <= threshold:
                factors += 1
                types, count = set(), 0
        if count:
            factors += (1 - len(types) / count) / (1 - threshold)
        return len(seq) / factors if factors else float(len(seq))
    if not words:
        return 0.0
    return (one(words) + one(list(reversed(words)))) / 2


FILLER = {"very", "really", "stuff", "things", "thing", "nice", "good", "bad", "awesome", "cool", "super", "totally",
          "basically", "lot", "lots", "fun", "great", "amazing"}
# Stance: hedges, boosters and attitude words that show a writer weighing a claim (Hyland's metadiscourse
# categories, simplified). "I think / I believe" is the early form.
STANCE_ADVANCED = ("arguably", "admittedly", "perhaps", "surely", "undeniably", "ironically", "paradoxically",
                   "presumably", "evidently", "notably", "crucially", "remarkably", "strikingly", "to some extent",
                   "to a degree", "in some ways", "in part", "it seems", "i would argue", "in my view", "it is tempting",
                   "precisely", "deliberately", "of course", "likely", "largely", "partly", "appears to", "tend to",
                   "tends to", "certainly", "genuinely", "merely", "simply", "indeed", "in fact", "clearly",
                   "unfortunately", "fortunately", "surprisingly", "interestingly", "importantly", "inevitably",
                   "essentially", "possibly", "apparently", "seemingly", "undoubtedly", "more or less", "almost")
STANCE_BASIC = ("i think", "i believe", "in my opinion", "i feel", "i hope", "i learned", "i realised", "i realized")
REFLECTION = ("i realised", "i realized", "i learned", "i understood", "i understand", "i wondered", "i knew", "i tried to imagine",
              "i have come to", "for the first time", "it meant", "seemed", "as if", "as though", "i noticed")
REASONING = ("because", "since", "therefore", "so that", "as a result", "which means", "this means", "this shows",
             "this suggests", "that is why", "this is why", "for this reason", "in other words", "evidence",
             "suggests that", "shows that", "demonstrates", "indicates", "reveals", "due to", "leads to",
             "consequently", "thus", "the reason", "explains why", "in turn", "implies", "depends on", "so")
EXAMPLES = ("for example", "for instance", "such as", "to illustrate", "including", "according to", "studies",
            "research", "evidence")
NUANCE = ("although", "though", "however", "on the other hand", "some people", "some argue", "critics", "admittedly",
          "perhaps", "might", "likely", "probably", "arguably", "to some extent", "in some cases", "not always",
          "not necessarily", "rather than", "whether", "unless", "largely", "partly", "in part", "tend to",
          "tends to", "nevertheless", "yet", "while", "despite", "may", "less", "not simply", "not only",
          "more than", "by contrast", "whereas")
_ABSTRACT_SUFFIX = re.compile(r"^[a-z]{4,}(tion|sion|ment|ness|ity|ance|ence|ism|ship|hood|ology|ure)s?$")
_ABSTRACT_NOT = {"station", "stations", "apartment", "department", "mention", "question", "questions", "nation",
                 "lotion", "potion", "picture", "pictures", "furniture", "nature", "future", "adventure",
                 "adventures", "treasure", "creature", "creatures", "temperature", "moment", "moments", "business",
                 "city", "cities", "sentence", "sentences", "fence", "science", "audience", "kindness", "darkness",
                 "minute", "mixture", "pressure", "sure", "pure", "cure"}


def _phrase_hits(t, phrases):
    return [p for p in phrases if f" {p} " in t]


def _count_phrase(t, p):
    return t.count(f" {p} ")


def measures(text):
    """Every countable feature used by the profile, as plain numbers (JSON-friendly)."""
    text = _norm(text)
    sents = split_sentences(text)
    paras = split_paragraphs(text)
    words = _lw(text)
    nw = len(words)
    ns = max(1, len(sents))
    t = " " + " ".join(words) + " "
    raw_low = " " + re.sub(r"\s+", " ", text.lower()) + " "
    ann = S.annotate(text)
    prof = ann["profile"]
    rows = ann["sentences"]

    clauses = [_clause_profile(s) for s in sents]
    tunits = sum(c["tunits"] for c in clauses) or 1
    subs = sum(c["subs"] for c in clauses)
    reduced = sum(c["reduced"] for c in clauses)
    appos = sum(c["appositives"] for c in clauses)
    lengths = [c["words"] for c in clauses]
    runon_idx = {k for k, r in enumerate(rows) if "run_on" in r.get("all_codes", ())}
    clean_lengths = [x for k, x in enumerate(lengths) if k not in runon_idx] or lengths
    openings = [_opening_kind(s) for s in sents]
    firsts = [(_lw(s) or [""])[0] for s in sents]

    # cohesion
    cats, advanced = set(), set()
    tl = t.replace(" as if ", " as_if ").replace(" even if ", " even_if ")  # 'as if' is a comparison, not a condition
    for cat, links in TRANSITIONS.items():
        for lk in links:
            if f" {lk} " in tl:
                cats.add(cat)
                if lk not in BASIC_LINKS:
                    advanced.add(lk)
    if re.search(r"(^|[.;,]\s*)so\b", text.lower()):
        cats.add("cause")

    # paragraphs
    para_words = [len(_lw(p)) for p in paras] or [nw]
    topic_hits, multi, purposeful = 0, 0, 0
    for p in paras:
        ps = split_sentences(p)
        if len(ps) < 3:
            continue
        multi += 1
        first = set(x for x in _lw(ps[0]) if len(x) > 3 and x not in _STOP)
        rest = [set(x for x in _lw(r) if len(x) > 3 and x not in _STOP) for r in ps[1:]]
        stems = {x[:5] for x in first}
        overlap = sum(1 for r in rest if stems & {x[:5] for x in r})
        f0 = (_lw(ps[0]) or [""])[0]
        is_topic = overlap >= 1 and f0 not in ("then", "next", "after", "suddenly") and not ps[0].lstrip().startswith('"') and 5 <= len(_lw(ps[0])) <= 45
        if is_topic:
            topic_hits += 1
        # a purposeful start: a topic sentence, a linking/time opening, a short framing sentence or a
        # summarising reference back ('This distinction…', 'Such a reading…')
        if is_topic or _opening_kind(ps[0]) in ("clause", "phrase", "adverb", "participle") or len(_lw(ps[0])) <= 12 \
                or re.search(r"\b(this|these|such|that) [a-z]+", ps[0].lower()):
            purposeful += 1
    # reference cohesion: 'this distinction', 'such a reading', 'these factors' sum up an earlier idea
    refs = sum(1 for w in re.findall(r"\b(?:this|these|such|those) (?:a |an )?([a-z]+)", text.lower())
               if (not _verbish(w) or w.endswith(("ion", "ment", "ness", "ity", "ence", "ance"))) and w not in _STOP)
    last = (sents[-1] if sents else "").lower()
    ending = bool(re.search(r"\b(in conclusion|overall|ultimately|in short|for these reasons|therefore|thus|that night|"
                            r"for the first time|i realised|i realized|i learned|i understood|from then on|in the end)\b", last)) \
        or (len(paras) >= 3 and len(_lw(paras[-1])) <= 0.6 * statistics.mean(para_words))
    balance = 1.0
    if len(para_words) >= 2:
        balance = max(0.0, 1 - statistics.pstdev(para_words) / max(1, statistics.mean(para_words)))

    # mechanics, from the academy's sentence checks
    problems = prof.get("problems", {})
    certain = sum(problems.get(c, 0) for c in S.CERTAIN)
    # The academy's sentence notes are tuned for short drafts; for whole compositions only these count:
    # run-ons (S.annotate), comma splices (comma_splice above, which accepts introductory phrases),
    # fragments and speech punctuation (weighted lower, as they are "possible" problems).
    runon_rows = [r for r in rows if "run_on" in r.get("all_codes", ())]
    splices = sum(1 for c in clauses if c["splice"])
    soft = sum(problems.get(c, 0) for c in ("fragment", "sub_fragment", "speech_punct"))
    run_ons = len(runon_rows) + splices
    runon_words = sum(r["words"] for r in runon_rows)
    possible = soft
    punct = set()
    low_sents = [s.lower() for s in sents]
    for s, kind in zip(low_sents, openings):
        if kind in ("clause", "phrase", "adverb", "participle") and "," in " ".join(s.split()[:14]):
            punct.add("introductory comma")
    if appos or re.search(r", (who|which|whose|whereby|while|including|having|whose) [^,.;]{3,90}[,.;]", raw_low) or \
            re.search(r", (however|therefore|for instance|for example|by contrast|in turn|of course|then|in other words|as [a-z ]{3,30}),", raw_low):
        punct.add("commas around extra information")
    if re.search(r'"[^"]{2,40}"', text) and not prof.get("dialogue"):
        punct.add("quotation marks")
    if re.search(r"[a-z]{2,}[^;]{8,};\s+[a-z]", raw_low):
        punct.add("semicolon")
    if re.search(r"[a-z]{3,}: [a-z\"]", raw_low):
        punct.add("colon")
    if re.search(r" — | – | - [a-z]", raw_low):
        punct.add("dash")
    if prof.get("dialogue"):
        punct.add("speech punctuation")
    if re.search(r"[a-z]+'s\b|[a-z]s' ", raw_low.replace("it's", "").replace("that's", "").replace("there's", "").replace("let's", "").replace("he's", "").replace("she's", "").replace("what's", "")):
        punct.add("possessive apostrophe")
    if re.search(r"\([^)]{3,}\)", text):
        punct.add("parentheses")

    # vocabulary
    content = [w for w in words if w not in _STOP]
    academic = [w for w in words if w in ACADEMIC_FORMS]
    precise = [w for w in words if w in getattr(S, "PRECISE", set())]
    specific = list(prof.get("specific", []))
    sensory = sum(len(v) for v in prof.get("senses", {}).values())
    filler = sum(1 for w in words if w in FILLER) + _count_phrase(t, "a lot")
    abstract = [w for w in words if _ABSTRACT_SUFFIX.match(w) and w not in _ABSTRACT_NOT]
    numbers = len(re.findall(r"\b\d[\d,.]*\b", text)) + sum(1 for w in words if w in _NUMBER_WORDS)

    # voice devices
    devices = set()
    if any(c["question"] and not s.lstrip().startswith('"') and '"' not in s for c, s in zip(clauses, sents)):
        devices.add("question to the reader")
    if prof.get("figurative") or re.search(r"\b(as if|as though)\b", raw_low):
        devices.add("comparison or image")
    if clean_lengths and statistics.mean(clean_lengths) >= 11 and any(x <= 6 for x in clean_lengths):
        devices.add("short sentence for emphasis")
    if re.search(r"\bnot only\b.{3,80}\bbut\b|\bneither\b.{2,60}\bnor\b|\bnot [a-z]+(?: [a-z]+){0,6},? but\b|\bless [a-z]+(?: [a-z]+){0,5} than\b|\brather than\b", raw_low):
        devices.add("balanced contrast")
    if re.search(r"[a-z]+(?: [a-z']+){1,6}, [a-z]+(?: [a-z']+){1,6},? (and|or) [a-z]+(?: [a-z']+){1,6}", raw_low):
        devices.add("list of three phrases")
    if re.search(r"[a-z]{3,}: [a-z]| — ", raw_low):
        devices.add("colon or dash for effect")
    if prof.get("dialogue"):
        devices.add("dialogue")
    stance_adv = _phrase_hits(t, STANCE_ADVANCED)
    stance_basic = _phrase_hits(t, STANCE_BASIC)

    reasoning = sum(_count_phrase(t, p) for p in REASONING) + sum(_count_phrase(t, p) for p in REFLECTION)
    examples = sum(_count_phrase(t, p) for p in EXAMPLES)
    nuance = len(_phrase_hits(t, NUANCE))

    per100 = lambda x: 100.0 * x / max(1, nw)  # noqa: E731
    return {
        "words": nw, "sentences": len(sents), "paragraphs": len(paras),
        "mean_sentence_length": round(statistics.mean(lengths), 1) if lengths else 0.0,
        "sentence_length_sd": round(statistics.pstdev(clean_lengths), 1) if len(clean_lengths) > 1 else 0.0,
        "main_clauses": tunits, "subordinate_clauses": round(subs, 1), "reduced_clauses": round(reduced, 1),
        "appositives": appos,
        "words_per_main_clause": round(nw / tunits, 1),
        "clauses_per_main_clause": round((tunits + subs + 0.5 * reduced) / tunits, 2),
        "words_per_clause": round(nw / (tunits + subs + 0.5 * reduced), 1),
        "subordinate_per_sentence": round((subs + 0.5 * reduced) / ns, 2),
        "structures_per_sentence": round((appos + reduced + subs * 0.5) / ns, 2),
        "non_subject_openings": round(sum(1 for o in openings if o not in ("subject", "dialogue", "none")) / ns, 2),
        "distinct_first_words": round(len(set(firsts)) / ns, 2),
        "mtld": round(mtld(words), 1),
        "academic_words": sorted(set(academic))[:12], "academic_per100": round(per100(len(academic)), 2),
        "precise_per100": round(per100(len(precise) + len(specific) + sensory), 2),
        "filler_per100": round(per100(filler), 2),
        "abstract_per100": round(per100(len(abstract)), 2),
        "transition_categories": sorted(cats), "advanced_links": sorted(advanced),
        "reasoning_per100": round(per100(reasoning), 2), "examples": examples, "nuance_markers": nuance,
        "specific_details_per100": round(per100(len(specific) + numbers), 2),
        "reasoning_per_sentence": round(reasoning / ns, 2),
        "detail_per_sentence": round((len(precise) + len(specific) + sensory + numbers + 2 * examples + len(prof.get("figurative", []))) / ns, 2),
        "detail_per100": round(per100(len(precise) + len(specific) + sensory + numbers + 2 * examples + len(prof.get("figurative", []))), 2),
        "topic_sentences": topic_hits, "developed_paragraphs": multi, "paragraph_balance": round(balance, 2),
        "purposeful_starts": purposeful, "reference_links": refs, "reference_per100": round(per100(refs), 2),
        "clear_ending": ending,
        "certain_errors": certain, "possible_errors": possible,
        "errors_per10": round(10.0 * (certain + run_ons + 0.5 * possible) / ns, 2),
        "run_ons": run_ons, "run_on_word_share": round(runon_words / max(1, nw), 2),
        "punctuation_range": sorted(punct),
        "devices": sorted(devices), "stance_advanced": stance_adv, "stance_basic": stance_basic,
        "content_ratio": round(len(content) / max(1, nw), 2),
    }


_STOP = set("""
a an the and or but so to of in on at for with from by as is are was were be been being it its this that these those
i me my we our you your he him his she her they them their there here then than not no yes do does did have has had
will would can could should may might must just very really also too all any some one two up down out over into
about after before when while if because what which who whom whose how why where very more most such only own same
other each every both few many much again further once off under until again
""".split())
_NUMBER_WORDS = {"three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "twenty",
                 "thirty", "forty", "fifty", "hundred", "hundreds", "thousand", "thousands", "million", "millions",
                 "half", "third", "quarter", "percent", "tenfold"}

# ---------------------------------------------------------------------------------------------------------------
# 3. Writing Development Profile: explicit criteria per trait
# ---------------------------------------------------------------------------------------------------------------
# Each criterion: (measure key, label for the child, anchors, weight). Anchors are the typical values at the
# middle of each band, from Grade 3-4 to College; a value between two anchors is placed proportionally and the
# trait score is the weighted mean of its criteria (0 = start of Grade 3-4, 6 = top of College). A weight of
# GATE means the criterion does not add to the mean but caps the trait one band above where it sits.
# Anchors: main-clause length and clauses per main clause sit between Hunt's (1965) T-unit norms and the
# reference set; the others were set from the medians of the original reference set (provisional).

GATE = None

TRAITS = (
    ("ideas", "Ideas & development"),
    ("organisation", "Organisation"),
    ("fluency", "Sentence fluency & structure"),
    ("word_choice", "Word choice"),
    ("conventions", "Conventions"),
    ("voice", "Voice & style"),
)
TRAIT_NAMES = dict(TRAITS)

TRAIT_RULES = {
    "fluency": [
        ("words_per_main_clause", "words per main clause (a main clause is a group of words that could stand as a sentence)",
         (7.5, 10.0, 12.5, 14.0, 15.8, 19.5), 1.0),
        ("clauses_per_main_clause", "clauses per main clause (ideas joined with because, although, which, who…)",
         (1.12, 1.3, 1.45, 1.57, 1.7, 1.85), 1.0),
        ("structures_per_sentence", "advanced structures per sentence (appositives, -ing phrases, embedded clauses)",
         (0.05, 0.2, 0.35, 0.47, 0.57, 0.65), 0.8),
        ("non_subject_openings", "share of sentences that open with something other than the subject",
         (0.1, 0.2, 0.28, 0.33, 0.37, 0.4), 0.3),
    ],
    "word_choice": [
        ("mtld", "word variety (MTLD: how many words you write before words start repeating; higher = more varied)",
         (45, 70, 95, 120, 150, 180), 1.0),
        ("academic_per100", "precise academic words per 100 words (analyse, significant, perspective…)",
         (0.3, 1.0, 2.5, 5.0, 8.0, 12.0), 1.0),
        ("abstract_per100", "idea words per 100 words (responsibility, evidence, development…)",
         (0.2, 0.8, 1.5, 3.0, 5.5, 8.5), 0.6),
    ],
    "organisation": [
        ("transition_count", "kinds of linking words (addition, contrast, cause, example, time, concession…)",
         (1, 2.5, 3.2, 3.6, 3.9, 4.2), 0.5),
        ("advanced_link_count", "different linking words beyond and/then/but/because",
         (0, 1.5, 2.5, 3.5, 4.5, 5.5), 1.0),
        ("reference_per100", "links back to an earlier idea per 100 words (this finding, such a view, these factors…)",
         (0, 0.1, 0.25, 0.45, 0.65, 0.9), 0.8),
        ("paragraphing", "paragraphing: one idea per paragraph, a purposeful start to each and a clear ending",
         (0.3, 1.5, 2.4, 2.8, 3.0, 3.2), GATE),
    ],
    "ideas": [
        ("support", "support in each sentence: reasons and reflection (because, this shows, I realised…) or precise detail (names, numbers, sensory words, examples)",
         (0.5, 1.5, 2.5, 3.5, 4.5, 5.5), 1.0),
        ("nuance_markers", "kinds of qualifying or other-side words (although, however, perhaps, rather than…)",
         (0, 1, 2.5, 3.5, 4.5, 5.5), 1.0),
        ("abstract_per100", "ideas named in abstract words per 100 words (evidence, responsibility…)",
         (0.2, 0.8, 1.5, 3.0, 5.5, 8.5), 0.8),
    ],
    "conventions": [
        ("punctuation_count", "kinds of punctuation used with control (introductory commas, semicolons, colons, dashes…)",
         (0, 1, 2, 3, 3.5, 4), 1.0),
    ],
    "voice": [
        ("sentence_length_sd", "variety in sentence length (standard deviation, in words)",
         (2.5, 4.5, 5.5, 7.0, 8.0, 9.5), 1.0),
        ("device_count", "kinds of deliberate style choices (images, short sentences for emphasis, balanced contrast, lists of three…)",
         (0, 1, 1.7, 2.5, 3, 3.5), 1.0),
        ("stance", "words that weigh a claim: I think → admittedly, perhaps, largely, arguably…",
         (0, 0.7, 1.0, 1.8, 3.0, 4.2), 0.8),
    ],
}

DESCRIPTORS = {
    "ideas": (
        "Shares ideas mostly as a list; few reasons or details.",
        "Gives reasons with 'because' and some examples.",
        "Develops each point with examples and explains some of them.",
        "Explains how evidence supports the point; begins to consider another side.",
        "Weighs other views and qualifies claims; ideas build on one another.",
        "Sustained, nuanced reasoning; claims are qualified, evidence is interpreted.",
    ),
    "organisation": (
        "Ideas in time order, linked mostly with 'and' and 'then'.",
        "Beginning, middle and end; uses first, next, finally, because.",
        "Paragraphs with topic sentences; links such as however and for example.",
        "Each paragraph develops one idea; transitions show logic (as a result, in contrast).",
        "Structure follows the argument; paragraphs build and link back to the main idea.",
        "Purposeful structure that anticipates the reader; seamless logical progression.",
    ),
    "fluency": (
        "Mostly short, simple sentences, often starting the same way.",
        "Some compound and complex sentences (and, but, because, when).",
        "Regular complex sentences; openings vary (After…, When…, Although…).",
        "Embedded clauses, appositives and phrases add detail in controlled sentences.",
        "Sentences combine several ideas with precise control and varied structure.",
        "Syntax is varied, dense and controlled to serve meaning.",
    ),
    "word_choice": (
        "Everyday words, often repeated (good, nice, went, got).",
        "Some precise and topic words; fewer repeats.",
        "Specific nouns and verbs; some academic words used correctly.",
        "Varied, precise vocabulary including academic words.",
        "Exact word choice with shades of meaning; little repetition.",
        "Precise, concise academic register used naturally.",
    ),
    "conventions": (
        "Capitals and end marks are still developing; some run-ons.",
        "Mostly correct capitals and end marks; occasional run-ons.",
        "Sentence boundaries secure; commas after openings.",
        "Commas around extra information, semicolons or colons used correctly.",
        "A full range of punctuation controlled in complex sentences.",
        "Error-free control of complex punctuation for effect.",
    ),
    "voice": (
        "Writing sounds like speech; sentences similar in length.",
        "Some feeling or opinion shows; a little sentence variety.",
        "A clear voice; mixes sentence lengths and uses some style choices.",
        "Deliberate style: emphasis, images or balanced sentences suit the purpose.",
        "Confident, consistent tone with nuance (admittedly, arguably, perhaps).",
        "Distinctive, controlled voice appropriate to an academic or literary purpose.",
    ),
}


def _place(x, anchors):
    """Piecewise-linear placement: anchors[i] is the typical value at the middle of band i (score i + 0.5)."""
    a = anchors
    if x <= a[0]:
        slope = (a[1] - a[0]) or 1.0
        return max(0.0, 0.5 - (a[0] - x) / slope)
    for i in range(len(a) - 1):
        if x <= a[i + 1]:
            span = (a[i + 1] - a[i]) or 1.0
            return i + 0.5 + (x - a[i]) / span
    slope = (a[-1] - a[-2]) or 1.0
    return min(5.99, len(a) - 0.5 + (x - a[-1]) / slope * 0.5)


def _value_for(m, key):
    """Derived measures used by the criteria."""
    if key == "transition_count":
        return float(len(m["transition_categories"]))
    if key == "advanced_link_count":
        return float(len(m["advanced_links"]))
    if key == "punctuation_count":
        return float(len(m["punctuation_range"]))
    if key == "device_count":
        return float(len(m["devices"]))
    if key == "stance":
        return min(7.0, len(m["stance_advanced"]) * 1.0 + (0.7 if m["stance_basic"] else 0.0))
    if key == "support":
        # per sentence: mature writers pack more support into each sentence
        reasons = _place(m["reasoning_per_sentence"], (0.04, 0.12, 0.2, 0.26, 0.31, 0.37))
        detail = _place(m["detail_per_sentence"], (0.15, 0.4, 0.6, 0.85, 1.05, 1.25))
        return round(max(reasons, detail), 2)
    if key == "paragraphing":
        # 0: one block for a long text; up to ~3.4 for several developed paragraphs with topic sentences
        if m["words"] < 160 and m["paragraphs"] <= 1:
            return None  # short piece: one paragraph is fine, not judged
        expected = max(2, round(m["words"] / 110))
        have = min(m["paragraphs"], expected) / expected
        starts = m["purposeful_starts"] / max(1, m["developed_paragraphs"]) if m["developed_paragraphs"] else 0.0
        return round(3.4 * (0.4 * have + 0.3 * starts + 0.15 * m["paragraph_balance"] + 0.15 * m["clear_ending"]), 2)
    return float(m[key])


def _trait_score(key, m):
    rows, total, wsum, gate = [], 0.0, 0.0, 6.0
    for mkey, label, anchors, weight in TRAIT_RULES[key]:
        v = _value_for(m, mkey)
        if v is None:
            continue
        sc = _place(v, anchors)
        if weight is GATE:
            gate = min(gate, sc + 1.0)
        else:
            total += sc * weight
            wsum += weight
        rows.append({"measure": mkey, "label": label, "value": round(v, 2), "score": round(sc, 2), "anchors": anchors})
    score = min(total / wsum if wsum else 0.0, gate)
    notes = []
    if gate < 6.0 and total / max(wsum, 1e-9) > gate:
        notes.append("paragraphing holds this trait back: give each main idea its own paragraph")
    if key == "fluency":
        # run-ons and comma splices pull fluency down: long is not the same as fluent
        pen = min(1.5, 0.5 * m["run_ons"] * 10 / max(1, m["sentences"]))
        if pen:
            notes.append(f"{m['run_ons']} possible run-on or comma-splice sentence(s) lower this trait")
        score -= pen
    if key == "word_choice":
        pen = max(0.0, (m["filler_per100"] - 1.5) * 0.35)
        if pen:
            notes.append(f"general words (very, really, good, nice, things…) about {m['filler_per100']:.0f} per 100 words")
        score -= min(1.5, pen)
    if key == "conventions":
        # accuracy ceiling: errors per 10 sentences (certain errors count 1, possible ones 0.6)
        acc = 5.99 - 1.8 * m["errors_per10"] - 4.0 * m["run_on_word_share"]
        range_score = score
        score = min(acc, range_score + 1.0)
        rows.insert(0, {"measure": "errors_per10", "label": "errors per 10 sentences (capitals, end marks, run-ons, fragments)",
                        "value": m["errors_per10"], "score": round(max(0.0, acc), 2), "anchors": (3.0, 2.4, 1.8, 1.2, 0.6, 0.0)})
    if key == "voice":
        score -= min(1.0, max(0.0, (m["filler_per100"] - 2.5) * 0.25))
    if key == "ideas" and m["words"] < 140:
        score = min(score, 4.0)  # a short piece cannot show sustained development
    return max(0.0, min(5.99, score)), rows, notes


def _band(score):
    return max(0, min(5, int(score)))


def _band_label(score, overall=False):
    b = _band(score)
    if overall and b == 0 and score < 0.4:
        return "Grade 3–4 or earlier"
    return BANDS[b]


_COUNT_MEASURES = {"transition_count", "advanced_link_count", "nuance_markers", "punctuation_count", "device_count"}


def _move_up(key, rows, band):
    """'What moves you up': for each criterion below the next band's typical value, the target and yours."""
    if band >= 5:
        return ["You are at the top of this scale. Keep reading and writing widely."]
    out = []
    for r in rows:
        anchors = r["anchors"]
        target = anchors[band + 1]
        if r["measure"] == "errors_per10":
            if r["value"] > 0:
                out.append(f"Fewer slips: about {target:g} or fewer per 10 sentences (yours: {r['value']:g}).")
            continue
        if r["measure"] in _COUNT_MEASURES:
            target = math.ceil(target)
        if r["value"] < target:
            out.append(f"{r['label'][0].upper()}{r['label'][1:]}: about {target:g} (yours: {r['value']:g}).")
    if not out:
        out.append("Your measures already match the next band here; the other traits are holding the estimate back.")
    return out[:3]


def _cells(score):
    b = _band(score)
    return [{"label": lab, "state": "done" if i < b else ("current" if i == b else "future")} for i, lab in enumerate(BANDS)]


# ---------------------------------------------------------------------------------------------------------------
# 4. Next-level guidance: ONE trait, ONE technique, an original model at the next band on another topic
# ---------------------------------------------------------------------------------------------------------------
# GUIDANCE[trait][target_band] = (technique, how, ((topic keywords, model), (topic keywords, model)))
GUIDANCE = {
    "fluency": {
        1: ("Join ideas with because, when or although",
            "Find two short sentences about the same thing and join them with a joining word that shows how they connect.",
            (("bees hive flowers", "When a bee finds a field of flowers, it dances in the hive so that the other bees know where to fly."),
             ("lighthouse ships sea", "The lighthouse flashed all night because the fishing boats were still out at sea."))),
        2: ("Open with a clause or a phrase, then a comma",
            "Start one sentence in three with a 'when/after/although' clause or a phrase, and put a comma after it.",
            (("storm fishermen boats", "After the storm had passed, the fishermen dragged their boats back onto the sand. Although the sky was clearing, nobody wanted to sail again that day."),
             ("train station platform", "As the last train pulled away, the platform fell silent. Without the crowd, the station looked much larger."))),
        3: ("Add an appositive: a naming phrase between commas",
            "After a noun, add a short phrase that renames it, with a comma on each side: 'My aunt, a nurse at the city hospital, …'.",
            (("lighthouse keeper island", "The lighthouse keeper, a quiet woman who had lived on the island for forty years, recorded every ship that passed in a leather notebook."),
             ("bridge engineers river", "The old stone bridge, the only crossing for fifty kilometres, was repaired by engineers who studied drawings made two centuries earlier."))),
        4: ("Embed detail with an -ing phrase and a 'which/who' clause",
            "Combine three short sentences into one: put the action in an -ing phrase at the start and the extra fact in a which/who clause.",
            (("keeper telescope ships", "Scanning the horizon with a brass telescope, the keeper noted each ship that passed, a habit which later helped historians trace the island's trade."),
             ("glacier scientists ice", "Drilling deep into the glacier, the scientists recovered ice that had formed before the first cities were built, which allowed them to measure the air of an ancient world."))),
        5: ("Hold several ideas in one controlled sentence with parallel structure",
            "Use one main clause and balance the rest: a concession first, then a colon and three parallel parts.",
            (("lighthouse town tourism", "Although the lighthouse no longer guides ships, it still shapes the town: it anchors its tourism, frames its festivals and reminds residents of the dangers their grandparents faced."),
             ("railway towns trade", "While the railway was built to move grain, it reorganised everything it touched: it redrew the boundaries of towns, redirected the flow of trade and redefined what it meant to live far away."))),
    },
    "organisation": {
        1: ("Put ideas in order with first, next and finally",
            "Plan three points, give each one its own sentence or two, and signal the order with first, next and finally.",
            (("seeds plant garden", "First, we soaked the seeds overnight. Next, we pressed them into small pots of soil. Finally, we watered them every morning until green shoots appeared."),
             ("bread baking kitchen", "First, mix the flour, water and yeast. Next, knead the dough until it is smooth. Finally, bake it until the crust is golden."))),
        2: ("Topic sentence, details, closing sentence",
            "Begin each paragraph with one sentence that states its main idea, add two or three details that support it, and finish with a sentence that sums it up.",
            (("camels desert", "Camels are perfectly suited to life in the desert. Their wide, padded feet stop them sinking into soft sand. They can drink over a hundred litres of water in a few minutes and then go for days without more. Thanks to these features, camels can travel where most animals could not survive."),
             ("owls night hunting", "Owls are skilled night hunters. Their huge eyes gather what little light there is, and their soft feathers let them fly almost silently. They can even hear a mouse moving under snow. Because of these abilities, few animals escape an owl once it has chosen its target."))),
        3: ("Build a paragraph: claim → evidence → explanation → link",
            "State your point (claim), give a fact or example (evidence), explain what it shows (explanation), and connect it back to your main idea (link).",
            (("trees streets cities", "Planting trees is one of the cheapest ways to cool a city. For example, streets with full tree cover can be several degrees cooler in summer than streets without shade. This shows that trees do more than decorate a neighbourhood; they protect residents from dangerous heat. For this reason, tree planting should be part of every city's plan for hotter summers."),
             ("museums free entry", "Museums should be free for children. In cities where entry is free, school visits often rise sharply. This suggests that cost, not interest, keeps many families away. Removing the fee would therefore open the doors of history and science to every child, not only to those who can pay."))),
        4: ("Link paragraphs by logic, not by list",
            "Start each new paragraph with a transition that shows how it relates to the last (however, as a result, in contrast), and end it by linking back to your main claim.",
            (("solar energy villages", "As a result of falling prices, solar panels are now within reach of remote villages. In contrast to diesel generators, they need no fuel deliveries, which matters most where roads are poor. Cheap power alone, however, does not guarantee lasting change; villages also need local technicians who can repair the systems, which is why training must be part of every project."),
             ("chess clubs schools", "In contrast to many school activities, chess rewards patience more than speed. As a result, students who struggle in fast-paced classes sometimes discover a strength they did not know they had. However, these benefits depend on how clubs are run: a club that celebrates only winners loses the very students who could gain the most."))),
        5: ("Answer the other side inside your structure",
            "Give a paragraph to the strongest opposing view, answer it fairly, and show how that answer strengthens your argument.",
            (("high-speed rail cost", "Critics of high-speed rail point to its enormous cost, and the objection deserves a serious answer. Yet the comparison is usually made with the price of a single new line rather than with the motorway and airport expansions it would make unnecessary. Seen in that light, the question is not whether a country can afford fast trains, but which form of expensive infrastructure it chooses to build."),
             ("libraries digital books", "It is often argued that digital books have made public libraries obsolete. The argument assumes, however, that a library's main function is to store books, when its more lasting role may be to offer free, shared space in towns that have few others. If that is so, the rise of digital reading strengthens the case for libraries rather than weakening it."))),
    },
    "ideas": {
        1: ("Give a reason and an example",
            "After each idea, add 'because …' and then one example that shows it.",
            (("parks cities", "Every neighbourhood needs a park because children need safe places to play. For example, the small park near our school is full of families every afternoon."),
             ("reading books", "Reading every day helps you learn new words because you meet them in stories. For example, I learned the word 'gigantic' from a book about dinosaurs."))),
        2: ("Add specific details: names, numbers and examples",
            "Replace one general statement with a specific one: who, how many, which one, where.",
            (("rivers pollution", "Many rivers are polluted. → In 2019, volunteers removed more than two tonnes of plastic from a single eight-kilometre stretch of the river near our town."),
             ("space station astronauts", "Astronauts live in space. → On the International Space Station, six astronauts share a space about the size of a six-bedroom house while orbiting Earth sixteen times a day."))),
        3: ("Explain your evidence",
            "After each example, add a sentence that starts 'This shows…' or 'This matters because…'.",
            (("recycling plastic oceans", "Only a small share of plastic is ever recycled. This shows that recycling alone cannot solve the problem; we also need to use less plastic in the first place."),
             ("sleep teenagers school", "Students who sleep less than eight hours often score lower on memory tests. This matters because a later school start could improve learning without any extra lessons."))),
        4: ("Consider the other side, then answer it",
            "Add one sentence that gives a fair opposing view ('Some people argue…') and one that answers it ('However…').",
            (("electric cars batteries", "Some people argue that electric cars simply move pollution from the road to the power station. However, as more electricity comes from wind and solar power, the advantage of electric cars grows every year."),
             ("uniforms schools freedom", "Some people argue that uniforms stop students from expressing themselves. However, expression depends far more on what students say and create than on what they wear."))),
        5: ("Qualify your claim",
            "Show where your claim holds and where it does not: 'to some extent', 'in most cases', 'unless', 'largely'.",
            (("tourism heritage sites", "Tourism largely protects heritage sites by paying for their upkeep, although, beyond a certain number of visitors, the same crowds begin to wear away the stones they came to admire."),
             ("technology classrooms tablets", "Tablets can improve learning in most classrooms, but only to the extent that teachers use them to deepen discussion rather than to replace it."))),
    },
    "word_choice": {
        1: ("Swap a general word for a precise one",
            "Find words like good, nice, went, got or said and choose a word that shows exactly what you mean.",
            (("market food stall", "The food was good. → The falafel was crisp outside and soft and steaming inside."),
             ("wind trees storm", "The wind went through the trees. → The wind howled through the pine trees and rattled the shutters."))),
        2: ("Use specific nouns instead of 'things' and 'stuff'",
            "Replace each 'thing', 'stuff' or 'a lot of' with the exact name or amount.",
            (("museum fossils", "We saw a lot of old stuff. → We examined fossils, clay tablets and a bronze helmet older than the city itself."),
             ("kitchen tools baking", "She got some things for baking. → She gathered a whisk, two mixing bowls and a bag of almond flour."))),
        3: ("Use academic verbs for thinking",
            "When you explain, use verbs such as suggests, reveals, compares, influences, depends on.",
            (("graph temperature", "The graph reveals that average temperatures have risen steadily, which suggests that the change is not a single unusual year."),
             ("survey students", "The survey indicates that most students prefer group projects, although the results depend on the subject."))),
        4: ("Choose the exact shade of meaning",
            "Replace 'very + adjective' with one exact word, and avoid repeating the same key word: vary it with a precise synonym.",
            (("drought farmers", "It was very dry and the farmers were very worried. → The drought had parched the fields, and the farmers grew anxious as the reservoir dwindled."),
             ("debate speakers", "The speaker was very good at arguing. → The speaker was persuasive, anticipating each objection before her opponent could raise it."))),
        5: ("Write concise, precise academic prose",
            "Name processes with precise nouns where it helps (the decline of…, the expansion of…), cut empty words, and hedge exactly (largely, rarely, partly).",
            (("rivers dams ecology", "The construction of large dams has largely transformed river ecology, reducing the seasonal floods on which many fish species depend."),
             ("cities migration growth", "The rapid expansion of cities partly reflects rural migration, although natural population growth now accounts for an increasing share."))),
    },
    "conventions": {
        1: ("Capital letters and end marks on every sentence",
            "Read your writing aloud. Wherever your voice stops, check for a full stop, and make the next word start with a capital. 'I' is always a capital.",
            (("zoo animals", "We went to the zoo. I saw a giraffe eating leaves from a tall tree. My sister liked the penguins best."),
             ("rain puddles", "It rained all morning. I jumped in every puddle on the way home. My boots were full of water!"))),
        2: ("Fix run-ons: one idea per sentence, or a comma + joining word",
            "Find sentences joined by many 'and's. End one idea with a full stop, or join two with ', and', ', but' or ', so'.",
            (("football match", "We scored a goal and then they scored and then it rained. → We scored a goal, but they scored soon after. Then it started to rain."),
             ("picnic ants", "We had a picnic and the ants came and we ran away. → We had a picnic. When the ants arrived, we packed up and ran."))),
        3: ("Comma after an opening clause or phrase",
            "When a sentence starts with when, after, although, because or a phrase like 'In the morning', put a comma where the main sentence begins.",
            (("volcano eruption", "When the volcano erupted, ash fell on villages forty kilometres away. Within a week, farmers had begun to clear their fields."),
             ("library exam", "Although the library was crowded, we found a quiet table. After an hour of revision, we felt ready for the exam."))),
        4: ("Commas around extra information; semicolons between linked sentences",
            "Put commas on both sides of information the sentence could live without, and use a semicolon to join two complete sentences that are closely linked.",
            (("mountains climbers", "Everest, the highest mountain on Earth, attracts hundreds of climbers each year; many of them never reach the summit."),
             ("orchestra concert", "The conductor, who had rehearsed the piece for months, raised her baton; the hall fell silent."))),
        5: ("Use colons and dashes deliberately",
            "Use a colon to introduce an explanation or list, and a pair of dashes to add an emphatic aside, keeping every complex sentence error-free.",
            (("explorers maps", "The explorers carried only what mattered: a compass, a map and enough water for three days. Their maps — drawn from rumours rather than surveys — proved dangerously wrong."),
             ("vaccines history", "The discovery solved one problem and revealed another: vaccines worked, but only if they reached people in time — and distance, not science, became the obstacle."))),
    },
    "voice": {
        1: ("Mix short and long sentences, and say what you think",
            "Add one very short sentence after a long one, and one sentence that gives your own opinion or feeling.",
            (("snow morning", "When I opened the curtains, the whole street was covered in thick, silent snow. I gasped. It was the best surprise of the winter."),
             ("old house attic", "We climbed the creaking stairs to the attic, where dusty boxes were piled to the ceiling. Then the light went out. I have never moved so fast."))),
        2: ("Use a comparison or a question to the reader",
            "Add one simile ('as … as', 'like …') or ask the reader a question to pull them in.",
            (("ocean waves", "Have you ever stood at the edge of the sea during a storm? The waves rose like grey walls and crashed down with a sound like thunder."),
             ("city night lights", "From the hill, the city lights glittered like a jewellery box left open. Who could sleep with a view like that?"))),
        3: ("Short sentence for emphasis after a long one",
            "Write a long sentence that builds up detail, then follow it with a very short one that lands the point.",
            (("marathon runner", "For twenty-six miles she had ignored the burning in her legs, the shouting crowds and the clock above the finish line. Then she stopped. She had won."),
             ("exam results waiting", "We waited in the corridor while the teacher read through the list, slowly, name by name, as if she enjoyed our suspense. Silence. Then my name."))),
        4: ("Parallel structure for effect",
            "Repeat a grammatical pattern three times to give rhythm and weight: 'to learn…, to question…, to build…'.",
            (("libraries purpose", "A library offers something no app can match: a place to wander without a plan, to read without being tracked, and to think without being interrupted."),
             ("science curiosity", "Science begins with a question, grows through patient testing and survives only by admitting what it does not yet know."))),
        5: ("Control tone and stance with nuance",
            "Show your position clearly but fairly, using words that signal judgement: admittedly, arguably, perhaps, it is tempting to….",
            (("space exploration cost", "It is tempting to dismiss space exploration as an expensive luxury. Admittedly, the costs are vast; yet many of the technologies we now take for granted, from weather satellites to water filters, began as solutions to problems in orbit."),
             ("homework debate", "Homework is arguably less a tool for learning than a habit inherited from another era. Perhaps the real question is not how much homework students should do, but what kind of thinking it actually asks of them."))),
    },
}

_PRIORITY = ("conventions", "organisation", "fluency", "ideas", "word_choice", "voice")


def _pick_model(models, text_words):
    words = set(text_words)
    for keys, model in models:
        if not (set(keys.split()) & words) and not any(k[:5] in {w[:5] for w in words if len(w) > 4} for k in keys.split() if len(k) > 4):
            return keys, model
    return models[-1]


def next_step(traits, overall_score, cap_trait, text_words):
    """The single most valuable trait to grow next: the trait that caps the estimate if there is one, otherwise
    the lowest trait (ties broken by Conventions → Organisation → Fluency → Ideas → Word choice → Voice)."""
    scores = {t["key"]: t["score"] for t in traits}
    if cap_trait:
        key = cap_trait
    else:
        key = min(_PRIORITY, key=lambda k: (scores[k], _PRIORITY.index(k)))
    band = _band(scores[key])
    if band >= 5:
        return {"trait": key, "trait_name": TRAIT_NAMES[key], "technique": "Keep stretching",
                "how": "This trait is already at the top of the scale. Read widely and try a new genre.", "model": "",
                "target": BANDS[5]}
    technique, how, models = GUIDANCE[key][band + 1]
    topic, model = _pick_model(models, text_words)
    return {"trait": key, "trait_name": TRAIT_NAMES[key], "technique": technique, "how": how, "model": model,
            "model_topic": topic.split()[0], "target": BANDS[band + 1],
            "note": "The model is on a different topic from yours, so you can borrow the technique, not the words."}


# ---------------------------------------------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------------------------------------------

def estimate(text, min_words=MIN_WORDS):
    """Writing level estimate + development profile + readability for ``text`` (JSON-serialisable dict)."""
    text = text or ""
    n = len(_lw(text))
    base = {"version": VERSION, "label": NOT_A_TEST, "caveat": CAVEAT, "words": n, "min_words": min_words}
    if n < min_words:
        base.update({"ok": False, "message": f"Write more to get a level: the estimate needs at least {min_words} words "
                                             f"(you have {n}). One sentence or a short paragraph can't show a writing level."})
        return base
    m = measures(text)
    traits = []
    for key, name in TRAITS:
        score, rows, notes = _trait_score(key, m)
        b = _band(score)
        traits.append({"key": key, "name": name, "score": round(score, 2), "band": b, "level": BANDS[b],
                       "descriptor": DESCRIPTORS[key][b], "evidence": [f"{r['label']}: {r['value']:g}" for r in rows] + notes,
                       "move_up": _move_up(key, rows, b), "cells": _cells(score)})
    scores = {t["key"]: t["score"] for t in traits}
    median = statistics.median(scores.values())
    weakest = min(("conventions", "organisation"), key=lambda k: (scores[k], k != "conventions"))
    cap = scores[weakest] + 1.0
    capped = median > cap
    overall = min(median, cap)
    ov = {"score": round(overall, 2), "band": _band(overall), "level": _band_label(overall, overall=True),
          "median": round(median, 2), "capped_by": TRAIT_NAMES[weakest] if capped else None,
          "rule": "Median of the six traits, capped at one band above the weaker of Conventions and Organisation.",
          "cells": _cells(overall)}
    base.update({"ok": True, "overall": ov, "traits": traits, "readability": readability(text),
                 "measures": {k: v for k, v in m.items() if not isinstance(v, list) or k in
                              ("transition_categories", "advanced_links", "punctuation_range", "devices", "academic_words")},
                 "next": next_step(traits, overall, weakest if capped else None, _lw(text)),
                 "short_sample": n < CHECK_MIN_WORDS})
    if base["short_sample"]:
        base["sample_note"] = "Short sample: the estimate is less reliable under 150 words."
    return base

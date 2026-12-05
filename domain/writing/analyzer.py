"""Deterministic, narrow sentence-level writing checks.

Design rules (Charter §12):
* each check reports ``met``, ``not_yet`` or ``unsure``; when a heuristic cannot
  decide it says ``unsure`` instead of inventing a judgement;
* checks report the exact words they matched as evidence;
* no grade-level equivalence, no essay generation, nothing rewritten for the child.
"""
import re
from dataclasses import dataclass, field

WORD = re.compile(r"[A-Za-z']+")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")

_BASE_VERBS = """
be have do go get make say see look come take give find think know want like love play run walk jump eat drink
sleep read write sing swim fly climb throw catch kick ride build draw paint watch listen hear smell taste touch feel
help open close push pull sit stand fall grow shine rain snow blow carry hold drop pick put cut break fix cook bake
wash clean laugh cry smile shout whisper call ask answer tell show learn teach try start stop finish win lose leave
arrive stay live move turn bring buy sell send keep begin hide seek search explore discover dash race stroll wander
crawl creep tiptoe sprint gallop hop skip roar bark howl growl chirp buzz hum rumble crash bang tap knock splash
sparkle glow flicker gleam glitter shimmer twinkle drift float sink soar zoom glide slide slip trip tumble stumble
grab snatch clutch grip squeeze hug wave point nod shake shiver tremble freeze melt burn boil pour fill spill
wonder worry hope wish dream remember forget imagine decide believe notice realise realize understand
need seem become appear happen change rise wake hurry rush chase follow lead meet visit enjoy hate prefer
""".split()
_IRREGULAR = """
am is are was were been being has had does did done went gone got gotten made said saw seen came took taken gave
given found thought knew known ran ate eaten drank slept wrote written sang swam flew flown threw thrown caught rode
built drew drawn heard felt held fell fallen grew grown shone blew blown brought bought sold sent kept began begun
hid hidden sat stood broke broken told taught won lost left stayed meant met rose woke woken led sank froze frozen
can could will would shall should may might must
""".split()
WEAK_VERBS = {"went", "go", "goes", "got", "get", "gets", "said", "say", "says", "looked", "look", "looks",
              "made", "make", "makes", "did", "do", "does", "put", "puts", "was", "were", "is", "are", "moved", "move"}
SENSORY = set("""
loud quiet silent whisper whispered whispering roar roared rumble rumbled crash crashed bang banged buzz buzzed hum hummed
creak creaked creaking crunch crunched crunchy splash splashed sizzle sizzled chirp chirped thunder echo echoed hiss hissed
smell smelled smelt smells scent stink stinky fragrant smoky fresh sweet sour bitter salty spicy tasty delicious taste tasted
soft rough smooth sticky slimy fluffy prickly cold icy freezing warm hot burning damp wet dry sharp bumpy silky gritty
bright dark dim shiny glowing glittering sparkling sparkled gleaming flickering shadow shadows golden silver grey gray
crimson scarlet blue green purple pale misty foggy glistening twinkling shimmering
""".split())
CONJUNCTIONS = {"because", "but", "so", "although", "though", "when", "while", "and", "until", "unless", "since", "after", "before", "if"}
TRANSITIONS = {"first", "then", "next", "after", "finally", "however", "meanwhile", "suddenly", "later", "afterwards",
               "eventually", "also", "furthermore", "therefore", "instead", "although", "because", "soon", "lastly",
               "moreover", "similarly", "consequently", "for example", "in addition", "as a result", "on the other hand",
               "in the end", "at first", "after that", "in conclusion"}
PLACE_TIME = {"in", "on", "at", "under", "behind", "beside", "near", "inside", "outside", "across", "through", "over",
              "above", "below", "between", "around", "during", "after", "before", "every", "yesterday", "today",
              "tonight", "morning", "evening", "night", "afternoon", "when", "while"}
TOLD_FEELINGS = {"happy", "sad", "angry", "scared", "afraid", "nervous", "excited", "tired", "bored", "worried",
                 "upset", "frightened", "mad", "glad", "lonely", "proud", "surprised", "embarrassed", "jealous"}


def _inflect(v):
    forms = {v, v + "s", v + "ed", v + "ing"}
    if v.endswith("e"):
        forms |= {v + "d", v[:-1] + "ing"}
    if v.endswith("y") and len(v) > 2 and v[-2] not in "aeiou":
        forms |= {v[:-1] + "ies", v[:-1] + "ied"}
    if re.fullmatch(r"[^aeiou]*[aeiou][^aeiouwy]", v):  # hop -> hopped, hopping
        forms |= {v + v[-1] + "ed", v + v[-1] + "ing"}
    if v.endswith(("sh", "ch", "x", "s", "z", "o")):
        forms.add(v + "es")
    return forms


VERBS = set(_IRREGULAR)
for _v in _BASE_VERBS:
    VERBS |= _inflect(_v)


@dataclass
class Observation:
    check: str
    status: str  # met | not_yet | unsure
    evidence: list = field(default_factory=list)
    note: str = ""


def words(text):
    return [w.lower() for w in WORD.findall(text)]


def sentences(text):
    text = text.strip()
    if not text:
        return []
    return [s for s in SENT_SPLIT.split(text) if s.strip()]


def check_capital_start(text):
    s = text.strip()
    if not s:
        return Observation("capital_start", "not_yet")
    first = next((c for c in s if c.isalpha()), "")
    bad_i = re.findall(r"\bi\b", s)
    if first.isupper() and not bad_i:
        return Observation("capital_start", "met", [s.split()[0]])
    note = "Start each sentence with a capital letter." if not first.isupper() else "Use a capital for the word 'I'."
    return Observation("capital_start", "not_yet", bad_i or [s.split()[0]], note)


def check_end_punctuation(text):
    sents = sentences(text)
    if not sents:
        return Observation("end_punctuation", "not_yet")
    missing = [s for s in sents if not s.rstrip().endswith((".", "!", "?", '."', '!"', '?"'))]
    if missing:
        return Observation("end_punctuation", "not_yet", [missing[-1][-20:]], "End each sentence with . ! or ?")
    return Observation("end_punctuation", "met", [sents[-1].strip()[-1]])


def check_has_verb(text):
    ws = words(text)
    found = [w for w in ws if w in VERBS]
    if len(ws) < 3:
        return Observation("complete_sentence", "not_yet", ws, "A sentence needs someone or something AND what they do.")
    if found:
        return Observation("complete_sentence", "met", found[:2])
    # unknown vocabulary: be honest rather than wrong
    if any(w.endswith(("ed", "es")) for w in ws):
        return Observation("complete_sentence", "unsure", [], "I couldn't find the action word for certain.")
    return Observation("complete_sentence", "not_yet", [], "Who is doing something, and what are they doing?")


def check_run_on(text):
    for s in sentences(text):
        ws = words(s)
        if len(ws) > 30 and "," not in s and not (set(ws) & CONJUNCTIONS):
            return Observation("sentence_boundaries", "not_yet", [s[:40] + "..."], "This sentence is very long. Could it be two sentences?")
        ands = ws.count("and")
        if ands >= 3:
            return Observation("sentence_boundaries", "not_yet", ["and"] * ands, "Lots of 'and's. Try ending one sentence and starting a new one.")
    return Observation("sentence_boundaries", "met")


def check_detail(text, base=None):
    ws = words(text)
    found = [w for w in ws if w in PLACE_TIME]
    longer = base is None or len(ws) >= len(words(base)) + 3
    if found and longer:
        return Observation("detail_where_when", "met", found[:3])
    return Observation("detail_where_when", "not_yet", found[:3], "Add where or when it happens (for example: under the bridge, every morning).")


def check_precise_verbs(text):
    ws = words(text)
    weak = [w for w in ws if w in WEAK_VERBS]
    strong = [w for w in ws if w in VERBS and w not in WEAK_VERBS and w not in _IRREGULAR]
    if strong and len(weak) <= 1:
        return Observation("precise_verbs", "met", strong[:3])
    if weak:
        return Observation("precise_verbs", "not_yet", weak[:3], f"'{weak[0]}' is a general verb. Choose a verb that shows exactly how.")
    return Observation("precise_verbs", "unsure", [], "I couldn't find the verb clearly. Check it shows exactly what happens.")


def check_sensory(text):
    found = [w for w in words(text) if w in SENSORY]
    if found:
        return Observation("sensory_detail", "met", found[:3])
    return Observation("sensory_detail", "not_yet", [], "Add something we could hear, smell, touch, taste or see.")


def check_simile(text):
    t = text.lower()
    m = re.search(r"\blike an? \w+|\blike the \w+|\bas \w+ as an? \w+|\bas \w+ as \w+", t)
    if m:
        return Observation("simile", "met", [m.group(0)])
    return Observation("simile", "not_yet", [], "Compare two things using 'like' or 'as ... as'.")


def check_conjunction(text):
    ws = words(text)
    found = [w for w in ws if w in CONJUNCTIONS - {"and"}] or [w for w in ws if w == "and"]
    sents = sentences(text)
    if found and len(sents) == 1:
        return Observation("combined_sentence", "met", found[:2])
    if len(sents) > 1:
        return Observation("combined_sentence", "not_yet", [], "Join the ideas into ONE sentence with a joining word.")
    return Observation("combined_sentence", "not_yet", [], "Use a joining word such as because, but, so, when or although.")


def check_show_not_tell(text, banned=()):
    ws = words(text)
    told = [w for w in ws if w in TOLD_FEELINGS or w in banned]
    if told:
        return Observation("show_not_tell", "not_yet", told[:2], f"You told us the feeling ('{told[0]}'). Show it through actions, body language or what the character says.")
    if len(ws) < 8:
        return Observation("show_not_tell", "not_yet", [], "Add an action or detail that shows the feeling.")
    actions = [w for w in ws if w in VERBS]
    if actions:
        return Observation("show_not_tell", "met", actions[:3])
    return Observation("show_not_tell", "unsure", [], "I couldn't find an action word for certain.")


def check_varied_openings(text):
    sents = sentences(text)
    firsts = [words(s)[0] for s in sents if words(s)]
    if len(firsts) < 3:
        return Observation("varied_openings", "not_yet", firsts, "Write at least three sentences.")
    if len(set(firsts)) == len(firsts):
        return Observation("varied_openings", "met", firsts)
    dup = next(w for w in firsts if firsts.count(w) > 1)
    return Observation("varied_openings", "not_yet", [dup], f"More than one sentence starts with '{dup}'. Try a different opening.")


def check_transitions(text):
    t = " " + " ".join(words(text)) + " "
    found = [tr for tr in TRANSITIONS if f" {tr} " in t]
    if found:
        return Observation("transitions", "met", sorted(found)[:3])
    return Observation("transitions", "not_yet", [], "Use a transition word to link ideas (first, then, however, as a result...).")


def check_paragraph(text):
    n = len(sentences(text))
    if 4 <= n <= 8:
        return Observation("paragraph_shape", "met", [f"{n} sentences"])
    return Observation("paragraph_shape", "not_yet", [f"{n} sentences"], "A paragraph here should have 4 to 8 sentences: a topic sentence, details and an ending.")


CHECKS = {
    "capital_start": check_capital_start,
    "end_punctuation": check_end_punctuation,
    "complete_sentence": check_has_verb,
    "sentence_boundaries": check_run_on,
    "detail_where_when": check_detail,
    "precise_verbs": check_precise_verbs,
    "sensory_detail": check_sensory,
    "simile": check_simile,
    "combined_sentence": check_conjunction,
    "show_not_tell": check_show_not_tell,
    "varied_openings": check_varied_openings,
    "transitions": check_transitions,
    "paragraph_shape": check_paragraph,
}
LABELS = {
    "capital_start": "Capital letters", "end_punctuation": "End punctuation", "complete_sentence": "Complete sentence",
    "sentence_boundaries": "Sentence boundaries", "detail_where_when": "Detail: where/when", "precise_verbs": "Precise verbs",
    "sensory_detail": "Sensory detail", "simile": "Simile", "combined_sentence": "Combining ideas",
    "show_not_tell": "Showing, not telling", "varied_openings": "Varied sentence openings", "transitions": "Transitions",
    "paragraph_shape": "Paragraph structure",
}


def run(check, text, **kw):
    fn = CHECKS[check]
    try:
        return fn(text, **kw) if kw else fn(text)
    except TypeError:
        return fn(text)


# ---------------------------------------------------------------------------
# Grade 1-6 grammar and genre checks (added for ILP-WRITE-content-0.3).
# Same rules as above: deterministic, evidence-based, and conservative. When a
# heuristic cannot decide it says ``unsure``; a clear "not yet" is only given
# for a pattern that is plainly missing or plainly wrong for the lesson goal.
# ---------------------------------------------------------------------------

def _norm(text):
    """Straighten curly quotes and apostrophes so one set of patterns works."""
    return (text or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')


def _phrase_text(text):
    return " " + " ".join(words(_norm(text))) + " "


def _has_phrase(t, phrases):
    return [p for p in phrases if f" {p} " in t]


def paragraphs(text):
    """Blocks separated by a blank line; if there is none, single lines count as paragraphs."""
    t = _norm(text).strip()
    if not t:
        return []
    blocks = [b.strip() for b in re.split(r"\n\s*\n", t) if b.strip()]
    if len(blocks) == 1:
        blocks = [b.strip() for b in t.splitlines() if b.strip()]
    return blocks


def _strip_speech(text):
    return re.sub(r'"[^"]*"', " ", _norm(text))


# --- Grade 1-2 -------------------------------------------------------------

PROPER_WORDS = set("""
ali omar sara sarah lina huda yusuf yousef maryam mariam ahmad ahmed khalid layla leila rami rania nour noor zaid
zayd hana hamza fatima aisha adam yasmin jana kareem karim sami salma tariq dana reem faris majd tala laith amira
ibrahim mohammad muhammad hassan hussein mona rashid samir nadia jamal bilal ziad zainab maya emma leo noah lucas
mia anna tom ben sam sophie amir yara malak saleh waleed iman ruba dima hadi ayman firas lara sana ola
amman jordan petra aqaba jerash irbid zarqa madaba karak ajloun salt wadi london paris cairo
monday tuesday wednesday thursday friday saturday sunday january february april june july september october
november december ramadan eid arabic english
""".split())
_TITLES = {"mr", "mrs", "miss", "ms", "dr"}


def check_capital_names_I(text):
    t = _norm(text)
    if len(words(t)) < 2:
        return Observation("capital_names_I", "not_yet", [], "Write a sentence about someone, using their name or the word 'I'.")
    small_i = re.findall(r"(?<![A-Za-z'])i(?![A-Za-z])", t)
    small_names = [w for w in WORD.findall(t) if w.islower() and (w in PROPER_WORDS or w in _TITLES)]
    if small_i or small_names:
        bad = (small_i[:1] + small_names)[:3]
        if small_i:
            return Observation("capital_names_I", "not_yet", bad, "The word 'I' is always a capital letter.")
        return Observation("capital_names_I", "not_yet", bad, f"Names of people, places and days need a capital letter: '{small_names[0].capitalize()}'.")
    found = []
    for s in sentences(t):
        toks = re.findall(r"\"?[A-Za-z']+", s)
        for i, tok in enumerate(toks):
            w = tok.lstrip('"')
            if w == "I" or w.startswith("I'"):
                found.append(w)
            elif w[:1].isupper() and (w.lower() in PROPER_WORDS or w.lower() in _TITLES or (i > 0 and not tok.startswith('"'))):
                found.append(w)
    if found:
        return Observation("capital_names_I", "met", list(dict.fromkeys(found))[:3])
    return Observation("capital_names_I", "unsure", [], "I couldn't find a name or the word 'I'. Did you write about someone by name?")


_Q_AUX = {"do", "does", "did", "can", "could", "will", "would", "is", "are", "was", "were", "have", "has", "shall", "should", "may"}
_Q_WH = {"who", "what", "where", "why", "how", "which", "whose", "when"}
_Q_SUBJ = {"you", "i", "we", "they", "he", "she", "it", "there"}


def check_question_mark(text):
    sents = sentences(_norm(text))
    asked = [s.strip() for s in sents if "?" in s]
    missed = []
    for s in sents:
        if "?" in s or "!" in s:
            continue
        ws = words(s)
        if len(ws) >= 2 and ((ws[0] in _Q_AUX and ws[1] in _Q_SUBJ) or (ws[0] in _Q_WH - {"when"} and ws[1] in _Q_AUX)):
            missed.append(s.strip())
    if missed:
        return Observation("question_mark", "not_yet", [missed[0][-25:]], "This sentence asks something, so it ends with a question mark (?).")
    if asked:
        return Observation("question_mark", "met", [asked[0][-25:]])
    return Observation("question_mark", "not_yet", [], "Write a question: a sentence that asks something and ends with ?")


def check_and_join(text):
    for s in sentences(_norm(text)):
        ws = words(s)
        if "and" in ws:
            i = ws.index("and")
            if i >= 2 and len(ws) - i - 1 >= 1:
                return Observation("and_join", "met", [" ".join(ws[max(0, i - 2):i + 2])])
    return Observation("and_join", "not_yet", [], "Join two ideas into one sentence with the word 'and'.")


ADJECTIVES = set("""
red blue green yellow orange purple pink brown black white grey gray golden silver
big small little tiny huge giant tall short long wide narrow fat thin enormous massive
soft hard rough smooth fluffy furry sticky wet dry cold hot warm cool icy
happy sad kind brave clever funny friendly gentle shy proud busy quiet loud noisy calm sleepy hungry thirsty
lazy old new young beautiful pretty lovely nice good bad great delicious tasty sweet sour salty spicy bitter fresh
juicy crunchy crispy creamy shiny bright dark dim sparkly colourful colorful dusty sandy rocky muddy sunny rainy windy
cloudy stormy snowy foggy misty heavy light fast slow quick strong weak round square flat sharp empty full clean dirty
messy neat tidy smart wise wild fierce strange curious careful helpful cheerful playful peaceful wonderful delightful
spotty stripy striped spotted rich deep shallow high low steep ancient modern famous favourite favorite special cosy
cozy ripe huge fat chubby tired excited glad cross grumpy patient polite honest silly tasty hot fizzy smelly
""".split()) | SENSORY - {"whisper", "whispered", "whispering", "roar", "roared", "rumble", "rumbled", "crash", "crashed",
                           "bang", "banged", "buzz", "buzzed", "hum", "hummed", "creak", "creaked", "creaking", "crunch",
                           "crunched", "splash", "splashed", "sizzle", "sizzled", "chirp", "chirped", "thunder", "echo",
                           "echoed", "hiss", "hissed", "smell", "smelled", "smelt", "smells", "scent", "taste", "tasted",
                           "shadow", "shadows", "sparkled"}
_ADJ_SUFFIX = re.compile(r"^[a-z]{3,}(ful|ous|ish|ive|less|able|ible|y)$")


def check_adjectives(text):
    ws = words(_norm(text))
    found = list(dict.fromkeys(w for w in ws if w in ADJECTIVES))
    maybe = [w for w in ws if w not in ADJECTIVES and _ADJ_SUFFIX.match(w) and w not in VERBS]
    if len(found) >= 2:
        return Observation("adjectives", "met", found[:3])
    if len(found) == 1 and maybe:
        return Observation("adjectives", "met", found + maybe[:1])
    if len(found) == 1:
        return Observation("adjectives", "not_yet", found, f"Good: '{found[0]}' is a describing word. Add one more describing word.")
    if len(maybe) >= 2:
        return Observation("adjectives", "unsure", maybe[:2], "I couldn't tell for certain which words are describing words.")
    return Observation("adjectives", "not_yet", [], "Add describing words (adjectives) such as big, soft, red or sweet.")


IRREGULAR_PLURALS = {"children", "mice", "feet", "teeth", "men", "women", "people", "geese", "sheep", "fish", "oxen"}
_IRREG_SINGULAR = {"child": "children", "mouse": "mice", "foot": "feet", "tooth": "teeth", "man": "men",
                   "woman": "women", "person": "people", "goose": "geese"}
BAD_PLURALS = {"childs": "children", "childrens": "children", "mouses": "mice", "foots": "feet", "tooths": "teeth",
               "mans": "men", "womans": "women", "sheeps": "sheep", "peoples": "people", "gooses": "geese"}
NOUNS = set("""
cat dog bird box bus fox dish brush watch glass dress lunch baby lady city story cherry berry puppy party pony
apple ball book bag cup pen pencil car toy boy girl friend tree flower house door window chair table bed egg
date olive camel horse goat sheep cow duck hen chick lemon orange banana grape kite star cloud rock shell
sandwich peach match bench beach bush wish class kiss family fly butterfly library dictionary
""".split())
_QUANT = {"two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "many", "some", "several",
          "lots", "few", "both", "all", "twenty", "hundred"}


def _plural_of(n):
    if n in _IRREG_SINGULAR:
        return _IRREG_SINGULAR[n]
    if n == "sheep":
        return "sheep"
    if re.search(r"[^aeiou]y$", n):
        return n[:-1] + "ies"
    if n.endswith(("s", "x", "z", "ch", "sh")):
        return n + "es"
    return n + "s"


def check_plurals(text):
    ws = words(_norm(text))
    errors = []
    for i, w in enumerate(ws):
        if w in BAD_PLURALS:
            errors.append((w, BAD_PLURALS[w]))
        elif re.fullmatch(r"[a-z]+[^aeiou]ys", w) and w[:-1] in NOUNS:
            errors.append((w, w[:-2] + "ies"))
        elif re.fullmatch(r"[a-z]+(x|ch|sh|ss)s", w) and w[:-1] in NOUNS:
            errors.append((w, w[:-1] + "es"))
        if w in _QUANT and i + 1 < len(ws):
            j = i + 1
            if ws[j] == "of" and j + 1 < len(ws):
                j += 1
            if ws[j] in ("the", "my", "our", "your", "his", "her", "their") and j + 1 < len(ws):
                j += 1
            if ws[j] in ADJECTIVES and j + 1 < len(ws):
                j += 1
            n = ws[j]
            if (n in NOUNS or n in _IRREG_SINGULAR) and n != "sheep" and n != "fish":
                errors.append((n, _plural_of(n)))
    if errors:
        w, fix = errors[0]
        return Observation("plurals", "not_yet", [w], f"For more than one, write '{fix}' instead of '{w}'.")
    good = [w for w in ws if w in IRREGULAR_PLURALS
            or (w.endswith("s") and (w[:-1] in NOUNS or w[:-2] in NOUNS or (w.endswith("ies") and w[:-3] + "y" in NOUNS)))]
    for i, w in enumerate(ws[:-1]):
        if w in _QUANT and ws[i + 1].endswith("s") and len(ws[i + 1]) > 3:
            good.append(ws[i + 1])
    if good:
        return Observation("plurals", "met", list(dict.fromkeys(good))[:3])
    if any(len(w) > 3 and w.endswith("s") for w in ws):
        return Observation("plurals", "unsure", [], "I couldn't tell for certain which words are plurals.")
    return Observation("plurals", "not_yet", [], "Write about more than one thing, for example 'two cats' or 'three boxes'.")


WRONG_PAST = {"goed": "went", "runned": "ran", "eated": "ate", "catched": "caught", "buyed": "bought",
              "thinked": "thought", "swimmed": "swam", "comed": "came", "maked": "made", "taked": "took",
              "sitted": "sat", "writed": "wrote", "drinked": "drank", "sleeped": "slept", "falled": "fell",
              "bringed": "brought", "teached": "taught", "holded": "held", "finded": "found", "gived": "gave",
              "telled": "told", "knowed": "knew", "growed": "grew", "throwed": "threw", "flyed": "flew",
              "drawed": "drew", "speaked": "spoke", "breaked": "broke", "choosed": "chose", "feeled": "felt",
              "keeped": "kept", "leaved": "left", "meeted": "met", "rided": "rode", "stealed": "stole",
              "sweeped": "swept", "weared": "wore", "winned": "won", "hided": "hid", "standed": "stood",
              "forgetted": "forgot", "getted": "got", "cutted": "cut", "hitted": "hit", "digged": "dug",
              "shaked": "shook", "losed": "lost", "sayed": "said", "seed": None, "singed": None}
WRONG_PAST = {k: v for k, v in WRONG_PAST.items() if v}
PAST_IRREGULAR = set("""
was were had did went came saw ate drank ran swam sang rang began gave took made said told found thought brought
bought caught taught fought felt kept slept left meant met sat stood understood got forgot won lost held heard knew
grew threw flew drew blew wrote rode drove rose woke spoke broke chose froze stole wore tore fell built sent spent
lent bent lit hid bit slid fed led sped fled hung swung stung dug spun stuck struck shook forgave laid paid sold
became shone sank sprang shrank sent swept wept crept knelt dealt
""".split())
_ED_NOT_PAST = {"bed", "red", "shed", "sled", "hundred", "sacred", "naked", "wicked", "ragged", "shred", "embed",
                "kindred", "rugged", "jagged", "crooked", "beloved", "wed", "fed", "led", "sped", "fled", "bred"}
_PRESENT_EXTRA = {"am", "is", "are", "do", "does", "has", "have"}
_NO_TENSE_BEFORE = {"to", "can", "could", "will", "would", "should", "must", "did", "didn't", "not", "let", "may",
                    "might", "shall", "won't", "can't", "couldn't", "don't", "doesn't", "help", "make", "made", "let's"}


def _past_words(ws):
    out = []
    for w in ws:
        if w in PAST_IRREGULAR:
            out.append(w)
        elif len(w) >= 4 and w.endswith("ed") and w not in _ED_NOT_PAST and w not in WRONG_PAST and \
                not (w.endswith("eed") and w not in ("agreed", "freed")):
            out.append(w)
    return out


def check_past_tense(text):
    ws = words(_strip_speech(text))
    wrong = [w for w in ws if w in WRONG_PAST]
    wrong += [w for w in ws if re.fullmatch(r"[a-z]*[^aeiouy\W]yed", w) and w not in ("dyed", "eyed")]
    if wrong:
        w = wrong[0]
        fix = WRONG_PAST.get(w) or (w[:-3] + "ied")
        return Observation("past_tense", "not_yet", [w], f"The past tense of this verb is '{fix}', not '{w}'.")
    past = _past_words(ws)
    present = []
    base = set(_BASE_VERBS)
    for i, w in enumerate(ws):
        if i and ws[i - 1] in _NO_TENSE_BEFORE:
            continue
        if w in _PRESENT_EXTRA or w in base or (w.endswith("s") and w[:-1] in base) or (w.endswith("es") and w[:-2] in base):
            present.append(w)
    if len(past) >= 2 and len(present) <= len(past):
        return Observation("past_tense", "met", list(dict.fromkeys(past))[:3])
    if len(past) >= 2:
        return Observation("past_tense", "unsure", present[:2], "Some verbs look like present tense. Check: did it already happen?")
    if present:
        return Observation("past_tense", "not_yet", present[:2], f"It already happened, so change '{present[0]}' to the past tense (for example, play -> played).")
    return Observation("past_tense", "not_yet", past[:1], "Use at least two past tense verbs, such as played, jumped or went.")


_LIST_ITEM = r"[A-Za-z'-]+(?: [A-Za-z'-]+){0,2}"
_LIST_RE = re.compile(rf"{_LIST_ITEM}, {_LIST_ITEM}(?:, {_LIST_ITEM})*,? (?:and|or) [A-Za-z'-]+")


def check_commas_in_list(text):
    t = _norm(text)
    m = _LIST_RE.search(t)
    if m:
        return Observation("commas_in_list", "met", [m.group(0)[-40:]])
    for s in sentences(t):
        ws = words(s)
        if ws.count("and") >= 2 and "," not in s:
            return Observation("commas_in_list", "not_yet", ["and"] * ws.count("and"), "Use commas between the things in your list, and 'and' only before the last one.")
        if s.count(",") >= 2 and not re.search(r"\b(and|or)\b", s):
            return Observation("commas_in_list", "not_yet", [s.strip()[-30:]], "Put 'and' before the last thing in your list.")
    return Observation("commas_in_list", "not_yet", [], "Write a list of three or more things: commas between them and 'and' before the last one.")


def check_exclamation(text):
    t = _norm(text)
    if "!!" in t:
        return Observation("exclamation", "not_yet", ["!!"], "One exclamation mark is enough.")
    ex = [s.strip() for s in sentences(t) if re.search(r"!['\"]?(\s|$)", s)]
    if ex:
        return Observation("exclamation", "met", [ex[0][-25:]])
    return Observation("exclamation", "not_yet", [], "Write a sentence that shows a strong feeling and ends with !")


SEQUENCE_WORDS = ("first", "firstly", "next", "then", "after that", "afterwards", "later", "finally", "lastly",
                  "at last", "in the end", "soon", "second", "secondly", "third", "meanwhile", "after", "before", "now")


def check_sequence_words(text):
    t = _phrase_text(text)
    found = _has_phrase(t, SEQUENCE_WORDS)
    n = len(sentences(_norm(text)))
    if len(found) >= 2 and n >= 3:
        return Observation("sequence_words", "met", found[:3])
    if n < 3:
        return Observation("sequence_words", "not_yet", [f"{n} sentences"], "Write at least three sentences, one for each step.")
    return Observation("sequence_words", "not_yet", found, "Use at least two order words, such as first, next, then or finally.")


# --- Grade 3-4 -------------------------------------------------------------

SUBORDINATORS = ("because", "when", "if", "although", "though", "while", "unless", "until", "whenever", "even though")


def check_conjunction_range(text):
    found = []
    for s in sentences(_norm(text)):
        t = _phrase_text(s)
        is_q = s.rstrip().endswith(("?", '?"'))
        for c in SUBORDINATORS:
            if f" {c} " in t and not (is_q and c == "when"):
                found.append(c)
    found = list(dict.fromkeys(found))
    if "even though" in found and "though" in found:
        found.remove("though")
    if len(found) >= 2:
        return Observation("conjunction_range", "met", found[:3])
    if found:
        return Observation("conjunction_range", "not_yet", found, f"Good use of '{found[0]}'. Now use a different joining word too: because, when, if or although.")
    return Observation("conjunction_range", "not_yet", [], "Join ideas with words like because, when, if or although.")


def check_paragraph_count(text):
    paras = paragraphs(text)
    if len(paras) < 2:
        return Observation("paragraph_count", "not_yet", [f"{len(paras)} paragraph"], "Start a new paragraph when the time, place or idea changes. Leave an empty line between paragraphs.")
    short = [i + 1 for i, p in enumerate(paras) if len(sentences(p)) < 2]
    if short:
        return Observation("paragraph_count", "not_yet", [f"paragraph {short[0]}"], "Each paragraph needs at least two sentences about the same idea.")
    return Observation("paragraph_count", "met", [f"{len(paras)} paragraphs"])


STORY_BEGIN = ("once upon a time", "once", "one day", "one morning", "one afternoon", "one evening", "one night",
               "one summer", "one winter", "one spring", "one autumn", "long ago", "last week", "last year",
               "last summer", "last weekend", "early one", "it was a", "there was", "there lived", "at the start",
               "on the first day", "every morning", "every summer")
STORY_MIDDLE = ("suddenly", "all of a sudden", "just then", "but", "then", "unfortunately", "without warning",
                "to our surprise", "to her surprise", "to his surprise", "however", "luckily", "the problem was")
STORY_END = ("in the end", "finally", "at last", "at the end", "from that day", "since that day", "that night",
             "by the end", "ever since", "the next day", "that evening", "after that day", "from then on")


def check_story_structure(text):
    sents = sentences(_norm(text))
    n = len(sents)
    if n < 3:
        return Observation("story_structure", "not_yet", [f"{n} sentences"], "A story needs a beginning, a middle and an end: write at least three sentences.")
    k = max(1, n // 3)
    begin = _has_phrase(_phrase_text(" ".join(sents[:k])), STORY_BEGIN)
    middle = _has_phrase(_phrase_text(" ".join(sents[1:-1] or sents[1:])), STORY_MIDDLE)
    end = _has_phrase(_phrase_text(" ".join(sents[-k:])), STORY_END)
    if begin and middle and end:
        return Observation("story_structure", "met", [begin[0], middle[0], end[0]])
    if not (begin or middle or end):
        return Observation("story_structure", "unsure", [], "I couldn't find signal words for the beginning, middle and end (One day..., Suddenly..., In the end...).")
    missing = "beginning (One day..., Last summer...)" if not begin else ("middle (Suddenly..., But then...)" if not middle else "ending (In the end..., Finally...)")
    return Observation("story_structure", "not_yet", begin + middle + end, f"Add a signal for the {missing}.")


REPORTING_VERBS = {"said", "asked", "shouted", "whispered", "replied", "called", "cried", "answered", "yelled",
                   "laughed", "explained", "added", "exclaimed", "muttered", "giggled", "begged", "announced", "says", "asks"}


def check_speech_marks(text):
    t = _norm(text)
    if t.count('"') % 2:
        return Observation("speech_marks", "not_yet", ['"'], "Speech marks come in pairs: one before the spoken words and one after.")
    good, bad = [], []
    for m in re.finditer(r'"([^"]+)"', t):
        inner = m.group(1).rstrip()
        after = t[m.end():m.end() + 1]
        near = set(words(t[max(0, m.start() - 25):m.start()])) | set(words(t[m.end():m.end() + 25])[:3])
        if inner.endswith((",", ".", "!", "?")):
            good.append(m.group(0))
        elif after in ",.!?" and after or (near & REPORTING_VERBS):
            bad.append(m.group(0))
    if bad:
        return Observation("speech_marks", "not_yet", [bad[0][:30]], "Put the comma, full stop, ! or ? inside the speech marks, before they close.")
    if good:
        return Observation("speech_marks", "met", [good[0][:30]])
    single = re.findall(r"(?<![A-Za-z])'((?:[^'\n]|(?<=[A-Za-z])'(?=[A-Za-z]))+?[,.!?])'(?![A-Za-z])", t)
    if single:
        return Observation("speech_marks", "met", ["'" + single[0][:28] + "'"])
    if set(words(t)) & REPORTING_VERBS:
        return Observation("speech_marks", "not_yet", sorted(set(words(t)) & REPORTING_VERBS)[:1], "Put speech marks around the exact words someone says.")
    return Observation("speech_marks", "not_yet", [], "Write what a character says, inside speech marks, for example: \"Come and see!\" called Omar.")


MISSING_APOSTROPHE = {"dont": "don't", "cant": "can't", "wont": "won't", "isnt": "isn't", "didnt": "didn't",
                      "doesnt": "doesn't", "wasnt": "wasn't", "werent": "weren't", "couldnt": "couldn't",
                      "shouldnt": "shouldn't", "wouldnt": "wouldn't", "arent": "aren't", "havent": "haven't",
                      "hasnt": "hasn't", "hadnt": "hadn't", "mustnt": "mustn't", "im": "I'm", "ive": "I've",
                      "youre": "you're", "youve": "you've", "youll": "you'll", "theyre": "they're",
                      "theyve": "they've", "theyll": "they'll", "weve": "we've", "shes": "she's", "hes": "he's",
                      "thats": "that's", "whats": "what's", "theres": "there's", "heres": "here's",
                      "wheres": "where's", "whos": "who's"}
_S_CONTRACTS = {"it", "he", "she", "that", "what", "there", "here", "where", "who", "let", "how", "when", "why"}


def _apostrophe_words(t):
    return re.findall(r"[A-Za-z]+'[A-Za-z]+|[A-Za-z]+s'(?=[\s.,!?;:]|$)", t)


def check_apostrophes(text):
    t = _norm(text)
    ws = WORD.findall(t)
    missing = [w for w in ws if w.lower() in MISSING_APOSTROPHE]
    misplaced = re.findall(r"\b[A-Za-z]+'nt\b", t)
    if misplaced:
        w = misplaced[0]
        return Observation("apostrophes", "not_yet", [w], f"The apostrophe goes where the letter is missing: '{w[:-3]}n't'.")
    if missing:
        w = missing[0]
        return Observation("apostrophes", "not_yet", [w], f"'{w}' needs an apostrophe: '{MISSING_APOSTROPHE[w.lower()]}'.")
    used = _apostrophe_words(t)
    if used:
        return Observation("apostrophes", "met", list(dict.fromkeys(used))[:3])
    return Observation("apostrophes", "not_yet", [], "Use an apostrophe in a short form (don't, it's) or to show belonging (Sara's).")


def check_possessive_apostrophe(text):
    t = _norm(text)
    found = [w for w in _apostrophe_words(t)
             if w.endswith("s'") or (w.lower().endswith("'s") and w.lower()[:-2] not in _S_CONTRACTS)]
    if found:
        return Observation("possessive_apostrophe", "met", list(dict.fromkeys(found))[:3])
    return Observation("possessive_apostrophe", "not_yet", [], "Show that something belongs to someone with 's, for example: Sara's bag, the cat's tail.")


_LY_NOT_ADVERB = set("""
only family fly july holy lovely friendly lonely ugly silly jolly curly chilly belly jelly reply supply apply rely
ally bully lily italy sally holly smelly wobbly cuddly prickly bubbly sly hilly woolly costly elderly orderly lively
deadly butterfly dragonfly firefly rally tally folly gully assembly burly surly wily frilly grisly ghastly homely
lowly kingly motherly fatherly brotherly sisterly neighbourly neighborly timely unlikely unfriendly scaly oily
emily kelly billy molly polly dolly imply comply multiply sparkly squiggly wiggly giggly crumbly knobbly bristly
gnarly pearly melancholy anomaly monopoly likely
""".split())
ADVERBS = set("""
fast hard soon often always never sometimes everywhere nearby together again later early late well yesterday today
tomorrow already almost outside inside upstairs downstairs away very quite too
""".split()) - {"very", "quite", "too"}


def check_adverbs(text):
    ws = words(_norm(text))
    ly = [w for w in ws if len(w) >= 5 and w.endswith("ly") and w not in _LY_NOT_ADVERB]
    other = [w for w in ws if w in ADVERBS]
    found = list(dict.fromkeys(ly + other))
    if found:
        return Observation("adverbs", "met", found[:3])
    return Observation("adverbs", "not_yet", [], "Add an adverb that tells how, when or where, such as carefully, quickly or soon.")


PREPOSITIONS = ("in", "on", "under", "over", "behind", "beside", "between", "across", "through", "into", "onto",
                "along", "around", "near", "above", "below", "inside", "outside", "towards", "toward", "past", "up",
                "down", "by", "at", "from", "beneath", "against", "among", "beyond", "opposite", "during", "after",
                "before", "with", "without", "underneath", "next to", "in front of")
_PREP_RE = re.compile(r"\b(" + "|".join(sorted(PREPOSITIONS, key=len, reverse=True)) +
                      r")\s+(the|a|an|my|our|his|her|their|your|its|this|that|these|those|some|every|each|one|two|three)\s+([a-z]+)")


def check_prepositional_phrases(text):
    found = [m.group(0) for m in _PREP_RE.finditer(_norm(text).lower())]
    if found:
        return Observation("prepositional_phrases", "met", found[:3])
    return Observation("prepositional_phrases", "not_yet", [], "Add a phrase that tells where or when, such as 'under the old olive tree' or 'after the storm'.")


IMPERATIVES = set(_BASE_VERBS) | set("""
mix stir add place chop peel measure glue colour color plant water dig cover choose use spread sprinkle fold press
check wait remember collect pour rinse heat cool decorate stick tie mark slice whisk knead fry grate label sort
count repeat switch unplug plug line trace tear bend twist attach join pack prepare set lift lower drain store
share serve roll shape fill don't never always let ask gather tidy wear bring hang lay soak beat crack spoon
""".split())
_STEP_SKIP = {"first", "firstly", "next", "then", "finally", "lastly", "now", "after", "that", "afterwards",
              "second", "secondly", "third", "thirdly", "step", "last", "of", "all", "to", "and",
              "carefully", "gently", "slowly", "quickly", "once"}


def check_instruction_imperatives(text):
    t = _norm(text)
    segs = []
    for line in t.splitlines():
        line = re.sub(r"^\s*(\d+[.):]|[-*•]|step \d+[.:]?)\s*", "", line, flags=re.I)
        segs += [s for s in sentences(line) if words(s)]
    steps, personal = [], []
    for s in segs:
        ws = words(s)
        cand = next((w for w in ws[:6] if w not in _STEP_SKIP), None)
        if cand in ("you", "we", "i"):
            personal.append(cand)
        elif cand in IMPERATIVES:
            steps.append(cand)
    if len(steps) >= 3:
        return Observation("instruction_imperatives", "met", steps[:3])
    if personal:
        return Observation("instruction_imperatives", "not_yet", personal[:1], f"Instructions start with a command (bossy) verb: 'Mix...', not '{personal[0].capitalize()} mix...'.")
    return Observation("instruction_imperatives", "not_yet", steps, "Write at least three steps, each starting with a command verb such as Wash, Mix or Place.")


# --- Grade 5-6 -------------------------------------------------------------

def check_relative_clause(text):
    t = _norm(text)
    for s in sentences(t):
        if s.rstrip().endswith(("?", '?"')):
            continue
        low = s.lower()
        m = re.search(r"\b[a-z]+,? (who|which|whose)\b", low) or re.search(r", (where|when) [a-z]+", low)
        if m:
            return Observation("relative_clause", "met", [m.group(0)])
    for s in sentences(t):
        m = re.search(r"\b(the|a|an|my|our|this)\s+[a-z]+(\s+[a-z]+)?\s+that\s+(i|we|you|he|she|they|my|our|was|is|were|had|has|lives|grows|grew|stands|stood)\b", s.lower())
        if m:
            return Observation("relative_clause", "met", [m.group(0)])
    if " that " in f" {t.lower()} ":
        return Observation("relative_clause", "unsure", ["that"], "I couldn't tell if 'that' starts a relative clause. Try 'who' or 'which'.")
    return Observation("relative_clause", "not_yet", [], "Add extra information with a relative clause: who (people), which (things), whose (belonging) or where (places).")


LETTER_OPENINGS = ("dear", "hello", "hi", "assalamu alaikum", "as salamu alaykum", "salam", "to")
LETTER_CLOSINGS = ("yours sincerely", "yours faithfully", "best wishes", "kind regards", "regards", "love from",
                   "with love", "love", "from", "your friend", "your loving", "your grandson", "your granddaughter",
                   "your student", "your pupil", "many thanks", "thank you", "see you soon", "take care",
                   "warm wishes", "with best wishes", "your cousin", "your nephew", "your niece", "best regards")


def check_letter_format(text):
    t = _norm(text).strip()
    ws = words(t)
    opening = " ".join(ws[:3])
    open_ok = next((o for o in LETTER_OPENINGS if f" {opening} ".startswith(f" {o} ")), None)
    close_ok = None
    low = t.lower()
    for c in LETTER_CLOSINGS:
        # the sign-off must be followed only by a short name (1-4 words) at the very end
        m = re.search(rf"\b{c}\b[,.!]?\s+((?:[^\s]+\s*){{1,4}})$", low)
        if m and not _has_phrase(_phrase_text(m.group(1)), LETTER_CLOSINGS) and not re.search(r"[.!?]\S*\s+\S", m.group(1)):
            close_ok = c
            break
    body = len(sentences(t)) >= 2
    if open_ok and close_ok and body:
        return Observation("letter_format", "met", [open_ok.capitalize(), close_ok.capitalize()])
    if not open_ok:
        return Observation("letter_format", "not_yet", ws[:2], "Begin with a greeting on its own line, such as 'Dear Grandma,'.")
    if not close_ok:
        return Observation("letter_format", "not_yet", [], "End with a sign-off and your name, such as 'Best wishes,' then 'Yusuf'.")
    return Observation("letter_format", "not_yet", [], "Write the main part of your letter: at least two sentences between the greeting and the sign-off.")


INFORMAL_WORDS = {"hey", "hiya", "hi", "gonna", "wanna", "gotta", "kinda", "sorta", "yeah", "yep", "nope", "ok",
                  "okay", "lol", "awesome", "guys", "stuff", "mate", "dude", "cos", "coz", "cuz", "ya", "u", "ur",
                  "btw", "omg", "cheers", "bye", "loads", "super", "cool"}
FORMAL_MARKERS = ("dear", "sincerely", "faithfully", "would", "grateful", "request", "therefore", "furthermore",
                  "however", "regarding", "please", "kindly", "appreciate", "inform", "consider", "propose",
                  "recommend", "suggest", "thank you", "i am writing", "in addition", "unfortunately", "respectfully")
_CONTRACTION_RE = re.compile(r"\b[A-Za-z]+n't\b|\b[A-Za-z]+'(m|re|ve|ll|d)\b|\b(it|he|she|that|what|there|here|where|who|let)'s\b", re.I)


def check_formal_register(text):
    t = _norm(text)
    if len(words(t)) < 4:
        return Observation("formal_register", "not_yet", [], "Write a few formal sentences, for example 'I am writing to ask...'.")
    contractions = [m.group(0) for m in _CONTRACTION_RE.finditer(t)]
    informal = [w for w in words(t) if w in INFORMAL_WORDS]
    if "cool" in informal and re.search(r"\bcool (water|air|breeze|place|room|weather|evening|morning|shade)\b", t.lower()):
        informal = [w for w in informal if w != "cool"]
    bangs = t.count("!")
    if contractions or informal or bangs >= 2:
        ev = (contractions + informal)[:3] or ["!"]
        what = "short forms like '%s'" % contractions[0] if contractions else ("chatty words like '%s'" % informal[0] if informal else "lots of exclamation marks")
        return Observation("formal_register", "not_yet", ev, f"Formal writing avoids {what}. Write the full words and use polite, careful language.")
    found = _has_phrase(_phrase_text(t), FORMAL_MARKERS)
    if found:
        return Observation("formal_register", "met", found[:3])
    return Observation("formal_register", "unsure", [], "I found nothing informal, but also no formal phrases (I am writing to..., I would be grateful...).")


OPINION_PHRASES = ("i believe", "i think", "in my opinion", "we should", "should", "must", "i strongly", "it is important",
                   "we need", "i am sure", "i feel", "ought to", "it is clear", "it would be")
REASON_PHRASES = ("because", "firstly", "first", "secondly", "second", "also", "furthermore", "in addition",
                  "another reason", "moreover", "finally", "as a result", "this means", "therefore", "besides",
                  "for example", "since", "most importantly")


def check_persuasive(text):
    t = _phrase_text(text)
    opinion = _has_phrase(t, OPINION_PHRASES)
    reasons = _has_phrase(t, REASON_PHRASES)
    if opinion and len(reasons) >= 2:
        return Observation("persuasive", "met", [opinion[0]] + reasons[:2])
    if not opinion:
        return Observation("persuasive", "not_yet", reasons[:2], "State your opinion clearly, for example 'I believe...' or 'We should...'.")
    return Observation("persuasive", "not_yet", opinion[:1] + reasons, "Give at least two reasons, linked with words like because, firstly, also or furthermore.")


_PERSON_SUBJ = r"(wind|sun|moon|stars?|trees?|leaves|sea|waves|clouds?|rain|river|house|door|city|mountains?|desert|sky|flowers?|storm|thunder|clock|kettle|car|bus|fire|candle|snow|grass|branches|morning|night|darkness|silence|time|waterfall|stream|old house|olive trees?|lightning|breeze|ocean|hills?|rocks?|street|streets|alarm|engine|pot|pan)"
_PERSON_VERB = r"(whisper|smile|dance|sing|sang|sigh|weep|wept|laugh|groan|grumble|yawn|wave|watch|crept|creep|march|hug|wink|complain|shout|scream|slept|sleep|breathe|frown|stretch|tiptoe|giggle|call|answer|nod|murmur|moan|shiver|greet|invite|beg|howl|woke|wake|blink|guard|hid|hide|chase|race|cry|cried|tickle|kiss|chuckle|mutter|sulk|stare|stood guard|wrap|swallow|gobble|cough|sneeze|grin|snore)(s|es|ed|d|ing)?"
_PERSON_RE = re.compile(rf"\b{_PERSON_SUBJ}\s+(\w+\s+)?{_PERSON_VERB}\b")
_METAPHOR_RE = re.compile(r"\b(a|an)\s+(blanket|carpet|sea|river|ocean|curtain|mountain|wall|army|ribbon|sheet|forest|cloud|flood|wave|tower|crown|necklace|mirror|quilt)\s+of\s+[a-z]+"
                          r"|\b(is|was|are|were)\s+(a|an)\s+(\w+\s+)?(blanket|furnace|oven|fridge|rocket|lion|tortoise|snail|jewel|treasure|maze|zoo|jungle|statue|volcano|rainbow|machine|mirror|diamond|giant|star|river|carpet|prison|playground|beehive|ocean|desert)\b")


def check_figurative(text):
    t = _norm(text).lower()
    kinds = {}
    sm = check_simile(t)
    if sm.status == "met":
        kinds["simile"] = sm.evidence[0]
    else:
        m = re.search(r"\b(?!(?:i|we|you|they|he|she|would|really|also|not|do|don't|did|didn't|to|feel|felt|just|still|always|never|really)\b)([a-z']+) like (?!to\b)([a-z]+)", t)
        if m:
            kinds["simile"] = m.group(0)
    m = _METAPHOR_RE.search(t)
    if m and not re.search(r"\b(like|as)\s+" + re.escape(m.group(0)), t):
        kinds["metaphor"] = m.group(0)
    p = _PERSON_RE.search(t)
    if p:
        kinds["personification"] = p.group(0)
    if len(kinds) >= 2:
        return Observation("figurative", "met", [f"{k}: {v}" for k, v in kinds.items()][:3])
    if len(kinds) == 1:
        k, v = next(iter(kinds.items()))
        return Observation("figurative", "unsure", [f"{k}: {v}"], f"I found a {k}. I couldn't find a second kind for certain (simile, metaphor or personification).")
    return Observation("figurative", "not_yet", [], "Use figurative language: a simile (like/as), a metaphor (the sand was a golden carpet) or personification (the wind whispered).")


_FIRST_PERSON = {"i", "me", "my", "mine", "i'm", "i've", "i'll", "i'd", "myself"}


def check_report_features(text):
    t = _strip_speech(text)
    sents = sentences(t)
    ws = words(t)
    if len(sents) < 4:
        return Observation("report_features", "not_yet", [f"{len(sents)} sentences"], "A report needs an opening sentence and several facts: write at least four sentences.")
    me = [w for w in ws if w in _FIRST_PERSON]
    if me:
        return Observation("report_features", "not_yet", me[:2], "Reports give facts, so leave out 'I', 'me' and 'my'.")
    present = [w for w in ws if w in ("is", "are", "has", "have", "can") or (w.endswith("s") and w in VERBS and w not in _IRREGULAR)]
    if len(present) >= 2:
        return Observation("report_features", "met", list(dict.fromkeys(present))[:3])
    return Observation("report_features", "unsure", present, "Reports usually describe facts in the present tense (is, are, live, grow). Check your verbs.")


_PP_IRREGULAR = ("built|made|written|taken|given|eaten|seen|found|sold|grown|caught|held|kept|sent|brought|bought|"
                 "told|taught|known|shown|drawn|thrown|chosen|broken|stolen|spoken|driven|hidden|worn|torn|sung|won|"
                 "lost|paid|cut|put|set|hit|led|fed|left|met|heard|read|done|begun|blown|flown|frozen|shaken|woken|"
                 "forgotten|swept|spun|hung|dug|laid|struck|bitten|ridden|beaten|spent|lit")
_ED_ADJ = {"tired", "excited", "bored", "scared", "worried", "interested", "pleased", "surprised", "frightened",
           "delighted", "amazed", "annoyed", "confused", "embarrassed", "relaxed", "exhausted", "disappointed",
           "satisfied", "shocked", "terrified", "thrilled", "ashamed", "crowded", "married", "tied", "allowed", "supposed"}
_PASSIVE_RE = re.compile(rf"\b(am|is|are|was|were|be|been|being)\s+(?:\w+ly\s+|not\s+|also\s+|always\s+|often\s+)?(\w{{2,}}ed|{_PP_IRREGULAR})\b")


def check_passive_voice(text):
    t = _norm(text).lower()
    for m in _PASSIVE_RE.finditer(t):
        if m.group(2) in _ED_ADJ:
            continue
        return Observation("passive_voice", "met", [m.group(0)])
    return Observation("passive_voice", "not_yet", [], "Write a passive sentence: put the thing the action happens to first, e.g. 'The bread was baked by Huda.'")


PARAGRAPH_LINKS = tuple(TRANSITIONS) + ("another", "in contrast", "despite this", "because of this", "for this reason",
                                        "as well as this", "on top of this", "secondly", "thirdly", "to begin with",
                                        "in summary", "to sum up", "overall", "the next day", "after this", "even so",
                                        "nevertheless", "in fact", "besides", "likewise", "equally", "by the evening",
                                        "later that day", "as a result", "on the other hand", "most importantly", "then")


def check_paragraph_links(text):
    paras = paragraphs(text)
    if len(paras) < 2:
        return Observation("paragraph_links", "not_yet", [f"{len(paras)} paragraph"], "Write at least two paragraphs, leaving an empty line between them.")
    linked = []
    for p in paras[1:]:
        start = " " + " ".join(words(p)[:5]) + " "
        hit = next((lk for lk in PARAGRAPH_LINKS if start.startswith(f" {lk} ")), None)
        if hit:
            linked.append(hit)
    if linked and len(linked) * 2 >= len(paras) - 1:
        return Observation("paragraph_links", "met", linked[:3])
    return Observation("paragraph_links", "not_yet", linked, "Start each new paragraph with a linking phrase, such as 'In addition,', 'However,' or 'As a result,'.")


_HOMOPHONE_ERRORS = (
    (r"\btheir (is|are|was|were)\b", "there"),
    (r"\bthere (own|house|houses|car|cars|bag|bags|friend|friends|mother|father|parents|teacher|book|books|school|home|homes|toy|toys|name|names|dog|cat|family|food|coats?|shoes)\b", "their"),
    (r"\bthey're (own|house|car|bags?|friends?|mother|father|teacher|books?|school|home|toys?|names?|coats?)\b", "their"),
    (r"\byour (going|coming|welcome|right|not|very|so)\b", "you're"),
    (r"\bto (much|many)\b", "too"),
    (r"\b(could|would|should|must|might) of\b", "have"),
    (r"\balot\b", "a lot"),
    (r"\bits (a|an|the|been|going|raining|time|very|not|so|too|hot|cold|late|early|true|fun|my|your)\b", "it's"),
    (r"\bit's (own|tail|fur|wings?|nest|legs?|eyes?|leaves|roots|shell|feathers)\b", "its"),
    (r"\b(bigger|smaller|taller|shorter|faster|slower|better|worse|older|younger|more|less|rather|higher|lower|longer|stronger|easier|harder|happier) then\b", "than"),
    (r"\btwo (much|many|late|early|big|small|hot|cold)\b", "too"),
)


def check_homophones(text):
    t = _norm(text).lower()
    if len(words(t)) < 3:
        return Observation("homophones", "not_yet", [], "Write a few sentences so they can be checked.")
    for pat, fix in _HOMOPHONE_ERRORS:
        m = re.search(pat, t)
        if m:
            return Observation("homophones", "not_yet", [m.group(0)], f"Check '{m.group(0)}': here it should be '{fix}'.")
    return Observation("homophones", "met", [], "")


CHECKS.update({
    "capital_names_I": check_capital_names_I,
    "question_mark": check_question_mark,
    "and_join": check_and_join,
    "adjectives": check_adjectives,
    "plurals": check_plurals,
    "past_tense": check_past_tense,
    "commas_in_list": check_commas_in_list,
    "exclamation": check_exclamation,
    "sequence_words": check_sequence_words,
    "conjunction_range": check_conjunction_range,
    "paragraph_count": check_paragraph_count,
    "story_structure": check_story_structure,
    "speech_marks": check_speech_marks,
    "apostrophes": check_apostrophes,
    "possessive_apostrophe": check_possessive_apostrophe,
    "adverbs": check_adverbs,
    "prepositional_phrases": check_prepositional_phrases,
    "instruction_imperatives": check_instruction_imperatives,
    "relative_clause": check_relative_clause,
    "letter_format": check_letter_format,
    "formal_register": check_formal_register,
    "persuasive": check_persuasive,
    "figurative": check_figurative,
    "report_features": check_report_features,
    "passive_voice": check_passive_voice,
    "paragraph_links": check_paragraph_links,
    "homophones": check_homophones,
})
LABELS.update({
    "capital_names_I": "Capitals for names and I", "question_mark": "Question marks", "and_join": "Joining with 'and'",
    "adjectives": "Describing words", "plurals": "Plurals", "past_tense": "Past tense", "commas_in_list": "Commas in a list",
    "exclamation": "Exclamation marks", "sequence_words": "Order words", "conjunction_range": "Joining words",
    "paragraph_count": "Paragraphs", "story_structure": "Beginning, middle and end", "speech_marks": "Speech marks",
    "apostrophes": "Apostrophes", "possessive_apostrophe": "Apostrophes for belonging", "adverbs": "Adverbs",
    "prepositional_phrases": "Prepositional phrases", "instruction_imperatives": "Command verbs",
    "relative_clause": "Relative clauses", "letter_format": "Letter layout", "formal_register": "Formal language",
    "persuasive": "Opinion and reasons", "figurative": "Figurative language", "report_features": "Report features",
    "passive_voice": "Passive voice", "paragraph_links": "Linking paragraphs", "homophones": "Sound-alike words",
})

# Feedback wording for the checks above. feedback.py keeps its own PRAISE/GOALS
# tables; these are merged into them (in feedback.py, at import).
PRAISE_EXTRA = {
    "capital_names_I": "You used capital letters for names and 'I' ({ev}).",
    "question_mark": "Your question ends with a question mark ({ev}).",
    "and_join": "You joined your ideas with 'and' ({ev}).",
    "adjectives": "Good describing words ({ev}) help us picture it.",
    "plurals": "Your plurals are spelled correctly ({ev}).",
    "past_tense": "Your past tense verbs ({ev}) show it already happened.",
    "commas_in_list": "Your list uses commas and 'and' correctly ({ev}).",
    "exclamation": "Your exclamation mark shows a strong feeling ({ev}).",
    "sequence_words": "Your order words ({ev}) make the steps easy to follow.",
    "conjunction_range": "You used different joining words ({ev}).",
    "paragraph_count": "Your writing is organised into paragraphs ({ev}).",
    "story_structure": "Your story has a beginning, middle and end ({ev}).",
    "speech_marks": "Your speech marks are in the right places ({ev}).",
    "apostrophes": "Your apostrophes are correct ({ev}).",
    "possessive_apostrophe": "You showed belonging with an apostrophe ({ev}).",
    "adverbs": "Your adverbs ({ev}) tell us how or when.",
    "prepositional_phrases": "Your phrase '{ev}' tells us where or when.",
    "instruction_imperatives": "Your steps start with command verbs ({ev}).",
    "relative_clause": "Your relative clause '{ev}' adds extra information.",
    "letter_format": "Your letter has a greeting and a sign-off ({ev}).",
    "formal_register": "Your language sounds formal and polite ({ev}).",
    "persuasive": "You gave an opinion and linked reasons ({ev}).",
    "figurative": "Your figurative language paints a picture ({ev}).",
    "report_features": "Your report uses facts in the present tense ({ev}).",
    "passive_voice": "You wrote a passive sentence: '{ev}'.",
    "paragraph_links": "Your paragraphs are linked ({ev}).",
    "homophones": "No sound-alike mix-ups found (their/there, its/it's, to/too).",
}
GOALS_EXTRA = {
    "capital_names_I": "Goal: capital letters for names, places, days and 'I'.",
    "question_mark": "Goal: write a question that ends with ?",
    "and_join": "Goal: join two ideas with 'and'.",
    "adjectives": "Goal: use two describing words.",
    "plurals": "Goal: spell plurals correctly (-s, -es, -ies).",
    "past_tense": "Goal: use past tense verbs (-ed, or went, ate, saw).",
    "commas_in_list": "Goal: a list with commas and 'and' before the last item.",
    "exclamation": "Goal: one sentence that ends with !",
    "sequence_words": "Goal: three sentences with order words (first, next, finally).",
    "conjunction_range": "Goal: use two different joining words (because, when, if, although).",
    "paragraph_count": "Goal: two or more paragraphs, with an empty line between them.",
    "story_structure": "Goal: signal the beginning, middle and end.",
    "speech_marks": "Goal: speech marks around spoken words, punctuation inside.",
    "apostrophes": "Goal: put apostrophes in short forms and for belonging.",
    "possessive_apostrophe": "Goal: show belonging with 's (Sara's bag).",
    "adverbs": "Goal: add an adverb that tells how, when or where.",
    "prepositional_phrases": "Goal: add a phrase like 'under the table' or 'after lunch'.",
    "instruction_imperatives": "Goal: three steps, each starting with a command verb.",
    "relative_clause": "Goal: add a clause with who, which, whose or where.",
    "letter_format": "Goal: greeting, two or more sentences, sign-off and name.",
    "formal_register": "Goal: full words, no chatty words, polite phrases.",
    "persuasive": "Goal: one clear opinion and at least two linked reasons.",
    "figurative": "Goal: two kinds of figurative language.",
    "report_features": "Goal: facts in the present tense, without 'I'.",
    "passive_voice": "Goal: one sentence in the passive voice.",
    "paragraph_links": "Goal: begin each new paragraph with a linking phrase.",
    "homophones": "Goal: fix the sound-alike word.",
}

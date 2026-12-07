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


# ---------------------------------------------------------------------------
# Advanced Writing track (Grades 7-13, content 0.4): sentence craft, paragraph
# development, essays, argument, style and academic writing.
# Same rules as above. Every check is deterministic and offline, reports the exact
# words it matched, and is conservative: a clear "not_yet" is only given for a
# pattern that is plainly missing or plainly wrong for the lesson goal, and a
# heuristic that cannot decide says "unsure". Nothing is rewritten for the learner.
# These checks look at whole texts (often several paragraphs) and need enough
# text to judge, so very short input is always "not_yet" with a clear next step.
# ---------------------------------------------------------------------------

_ABBR = re.compile(r"\b(Dr|Mr|Mrs|Ms|Prof|St|vs|etc|al|Fig|No|ca|approx|Jr|Sr|pp?)\.")
_EGIE = re.compile(r"\b(e\.g|i\.e)\.", re.I)
_SPLIT_AFTER = re.compile(r"([.!?]+[\"')\]]*)\s+(?=[\"'(\[]?[A-Z0-9])")


def _sents(text):
    """Sentences that keep closing quotes and survive abbreviations such as Dr. and et al."""
    t = _norm(text).strip()
    if not t:
        return []
    t = _ABBR.sub(lambda m: m.group(1) + "\x00", t)
    t = _EGIE.sub(lambda m: m.group(1) + "\x00", t)
    t = _SPLIT_AFTER.sub("\\1\x01", t)
    return [s.replace("\x00", ".").strip() for s in t.split("\x01") if s.strip()]


_STOPS = set("""a an the and or but of to in on at by for with from as is are was were be been being it its this that these those
he she they we you i my our their his her them not no so if than then too very can will would should could may might must do does
did have has had which who whom whose what when where why how there here also just about into over under more most such some any
each other only own same both one many much""".split())


def _stem(w):
    w = w.lower()
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        w = w[:-1]
    return w[:4] if len(w) >= 5 else w


def _keys(sentence):
    return {_stem(w) for w in words(sentence) if len(w) >= 4 and w not in _STOPS}


def _wc(sentence):
    return len(words(sentence))


def _few(text, minimum, check, note, strip=True):
    """Shared guard: too little text to judge (quoted words count only when strip is False)."""
    if len(words(_strip_speech(text) if strip else _norm(text))) < minimum:
        return Observation(check, "not_yet", [], note)
    return None


_AUX = {"is", "are", "was", "were", "am", "has", "have", "had", "can", "will", "would", "do", "does", "did", "could", "should", "must", "may", "might"}
_FRONT = {"when", "while", "if", "although", "though", "because", "since", "until", "unless", "once", "whenever", "wherever", "where", "whereas",
          "after", "before", "as", "in", "on", "at", "during", "with", "without", "by", "for", "from", "under", "over", "through", "despite",
          "to", "instead", "even", "every", "each", "last", "next", "one", "two", "three", "early", "late", "across", "inside", "outside",
          "between", "beyond", "within", "among", "around", "behind", "near", "along", "upon", "of", "like", "unlike", "given", "according",
          "so", "yes", "no", "well", "now", "today", "tonight", "yesterday", "tomorrow", "however", "therefore", "meanwhile", "finally",
          "first", "second", "then", "later", "soon", "still", "yet", "also", "thus", "hence", "overall", "indeed", "perhaps", "sometimes"}


# --- Sentence craft --------------------------------------------------------

_SUBORD_LIST = ("even though", "even if", "as soon as", "so that", "provided that", "although", "though", "whereas", "while", "because", "since",
                "unless", "until", "whenever", "wherever", "whether", "if", "when", "after", "before")
_SUB_RE = re.compile(r"\b(" + "|".join(_SUBORD_LIST) + r")\b")
_REL_RE = re.compile(r",\s+(?:who|which|whose|where)\b")


def check_sentence_combining(text):
    short = _few(text, 12, "sentence_combining", "Write a sentence of at least twelve words that joins several ideas.")
    if short:
        return short
    for s in _sents(text):
        t = _norm(s).lower()
        if _wc(s) < 12:
            continue
        dev = _SUB_RE.search(t) or _REL_RE.search(t) or re.search(r";|,\s+(?:and|but|so|yet|or)\s", t) or re.search(r"^[a-z]+ing\b[^,]*,", t)
        if dev and t.count(" and ") < 3:
            return Observation("sentence_combining", "met", [dev.group(0).strip(" ,;")] if hasattr(dev, "group") else [])
    return Observation("sentence_combining", "not_yet", [], "Join your short sentences into one longer sentence, using a joining word (because, although, who, which) or a semicolon.")


_OPENER_WORDS = {"however", "therefore", "meanwhile", "finally", "first", "next", "then", "instead", "also", "overall", "yes", "no", "today", "tomorrow",
                 "yesterday", "later", "indeed", "thus", "hence", "moreover", "furthermore", "similarly", "likewise", "consequently", "second", "third", "now"}
_APPO_START = re.compile(r"^(?:a|an|the|one of the|one of my|one of our|my|our|his|her|their|its)\s")
_REL_WORDS = {"who", "which", "that", "whose", "where", "when", "whom", "because", "but", "if"}


_FRONT_CAP = {w.capitalize() for w in _FRONT | _OPENER_WORDS}


def _commas(s):
    return [m.start() for m in re.finditer(r",", s)]


def check_appositive(text):
    short = _few(text, 8, "appositive", "Write a sentence with a noun and a short renaming phrase beside it.")
    if short:
        return short
    loose = None
    for s in _sents(_strip_speech(text)):
        body = s.rstrip(" .!?\"'")
        pos = _commas(body)
        for i, p in enumerate(pos):
            end = pos[i + 1] if i + 1 < len(pos) else None
            cand = body[p + 1:end].strip() if end is not None else body[p + 1:].strip()
            if not _APPO_START.match(cand):
                continue
            cw = words(re.sub(r"\b[\w']+-[\w'-]+\b", " ", cand))
            n = len(words(cand))
            if not 2 <= n <= 12 or set(cw) & _REL_WORDS:
                continue
            head = body[(pos[i - 1] + 1 if i else 0):p].strip()
            hw = words(head)
            if not hw or hw[-1] in _OPENER_WORDS:
                continue
            if i == 0 and hw[0] in _FRONT:
                continue
            lastw = head.split()[-1]
            proper = lastw[:1].isupper() and lastw not in _FRONT_CAP and not (i == 0 and len(hw) == 1 and (hw[0] in VERBS or hw[0] in _AUX))
            if re.match(r"(?:his|her|their|its|our|my)\s", cand, re.I) and not proper:
                continue
            if end is None:
                if not any(w in VERBS or w in _AUX or w in PAST_IRREGULAR for w in words(body[:p])):
                    continue  # a final phrase only counts after a full clause
                if not (proper or (n >= 4 and not re.search(r"\b(and|or)\b", cand))):
                    continue
            else:
                if not (proper or n >= 3):
                    continue
                rest = re.split(r",", body[end + 1:])[0].split()
                if rest and (rest[0].lower() in ("a", "an", "the", "his", "her", "their", "my", "our", "its") and len(rest) <= 4):
                    continue  # the next item of a list
                if rest and rest[0].lower() in ("and", "or") and len(rest) <= 5 and not proper:
                    continue
            if any(w in VERBS or w in _AUX or w in PAST_IRREGULAR for w in cw) or _past_words(cw):
                loose = loose or cand
                continue
            return Observation("appositive", "met", [(lastw if hw else "") + ", " + cand])
    m = re.search(r"[—–]\s*(?:a|an|the|my|our|his|her|their)\s[^—–]{3,60}\s*[—–]", _norm(text))
    if m:
        return Observation("appositive", "met", [m.group(0).strip("—– ")])
    if loose:
        return Observation("appositive", "unsure", [loose], "I found a phrase beside a noun, but I couldn't tell whether it renames it. An appositive is a noun phrase with no verb, set off with commas.")
    return Observation("appositive", "not_yet", [], "Add a short phrase that renames a noun, set off with commas: 'Amman, the capital of Jordan, is a hilly city.'")


_ING_NOT = {"during", "morning", "evening", "spring", "nothing", "anything", "something", "everything", "king", "thing", "things", "ring", "string",
            "wing", "sibling", "ceiling", "according", "regarding", "concerning", "following", "including", "considering", "depending", "meeting",
            "building", "feeling", "reading", "writing", "being", "bring", "sing", "swing", "pudding", "wedding", "clothing", "lightning", "ending"}
_ING_NOT -= {"being"}
_ED_NOT = {"indeed", "need", "seed", "speed", "weed", "feed", "bed", "red", "hundred", "sacred", "naked", "wicked", "ragged", "shed", "sled"}
_PP_START = set("""built written given taken made seen found known shown driven chosen broken frozen hidden worn torn sung spoken woken
grown thrown drawn flown born lost left held kept sent told taught caught brought bought done gone begun won""".split())


def _participle_word(w):
    return (w.endswith("ing") and len(w) > 4 and w not in _ING_NOT) or w in ("having", "being") or \
        (w.endswith("ed") and len(w) > 4 and w not in _ED_NOT) or w in _PP_START


def check_participial_opening(text):
    short = _few(text, 6, "participial_opening", "Write a sentence that opens with a phrase beginning in -ing or -ed.")
    if short:
        return short
    for s in _sents(_strip_speech(text)):
        m = re.match(r"^([A-Za-z'-]+)([^,;.!?]{0,80}),\s+\S", s)
        if not m:
            continue
        w = m.group(1).lower()
        phrase = (m.group(1) + m.group(2)).strip()
        pw = words(phrase)
        if len(pw) > 12 or not _participle_word(w) or (set(pw[1:]) & _AUX) or w in _OPENER_WORDS:
            continue
        return Observation("participial_opening", "met", [phrase])
    for s in _sents(_strip_speech(text)):
        m = re.search(r",\s+([a-z]+ing)\s+(?!and\b|or\b)([a-z]+(?:\s[a-z]+)*)[,.!?;]", _norm(s))
        if m and m.group(1) not in _ING_NOT and len(m.group(1)) > 4 and not (set(words(m.group(2))) & _AUX):
            return Observation("participial_opening", "met", [m.group(1) + " " + m.group(2)])
    return Observation("participial_opening", "not_yet", [], "Open a sentence with an -ing or -ed phrase that describes the subject: 'Racing down the wing, Karim spotted a gap.'")


_ABS_PP = set("""packed finished folded clenched crossed closed locked raised bowed lowered covered filled wrapped tied shut spread done drawn bent
tucked planted loaded set fixed lined pressed stretched gathered signed sealed stacked""".split())
_ABS_TAIL = {"in", "on", "at", "across", "over", "behind", "toward", "towards", "through", "along", "against", "with", "from", "into", "up", "down", "out",
             "away", "slowly", "softly", "quickly", "steadily", "gently", "and", "a", "the", "his", "her", "their", "its", "my", "our", "like", "as", "under", "beside", "around"}


def check_absolute_phrase(text):
    short = _few(text, 8, "absolute_phrase", "Write a sentence with a noun plus an -ing or -ed phrase, such as 'her bag packed, Lina left.'")
    if short:
        return short
    for s in _sents(_strip_speech(text)):
        t = _norm(s).rstrip(".!? ")
        for m in re.finditer(r"(?:^|,\s+|;\s+)", t):
            rest = t[m.end():]
            parts = re.split(r"[,;]", rest, maxsplit=1)
            seg, closed = parts[0], len(parts) > 1
            sw = seg.split()
            low = [w.lower() for w in sw]
            if len(low) < 3 or low[0] not in ("his", "her", "their", "its", "our", "my", "the") or set(low) & _AUX:
                continue
            for k in (2, 3):
                if k >= len(low):
                    continue
                part = low[k]
                if set(low[1:k]) & (PAST_IRREGULAR | _AUX) or _past_words(low[1:k]):
                    continue
                ing = part.endswith("ing") and part not in _ING_NOT and len(part) > 4
                if ing and k + 1 < len(low) and low[k + 1] in _ABS_TAIL and (closed or m.start() > 0):
                    return Observation("absolute_phrase", "met", [" ".join(sw[:k + 3])])
                if ing and k + 1 == len(low) and low[0] != "the" and closed:
                    return Observation("absolute_phrase", "met", [" ".join(sw)])
                if part in _ABS_PP and low[0] != "the" and k + 1 == len(low) and (closed or m.start() > 0):
                    return Observation("absolute_phrase", "met", [" ".join(sw)])
                if part in _ABS_PP and low[0] != "the" and k + 1 < len(low) and low[k + 1] in _ABS_TAIL and (closed or m.start() > 0):
                    return Observation("absolute_phrase", "met", [" ".join(sw[:k + 3])])
    return Observation("absolute_phrase", "not_yet", [], "Try a noun plus a participle, set off by a comma: 'His heart pounding, Omar opened the door.'")


_PAIR_RE = re.compile(r"\b(?:both (.+?) and (.+)|not only (.+?) but also (.+)|either (.+?) or (.+))", re.I)
_REP_OK = {"the", "a", "an", "in", "on", "at", "with", "by", "for", "from", "we", "they", "he", "she", "it", "to", "of", "who", "which", "that", "how",
           "through", "across", "into", "our", "their", "his", "her", "my", "your", "i", "you", "over", "under"}


def _form(item):
    ws = words(item)
    if not ws:
        return "other", ""
    w = ws[0]
    if w == "to":
        return "to", w
    if w.endswith("ing") and len(w) > 4 and w not in _ING_NOT:
        return "ing", w
    if _past_words([w]):
        return "ed", w
    return "other", w


def _has_form(item, kind, first):
    ws = words(item)
    if kind == "to":
        return "to" in ws
    if kind == "ing":
        return any(w.endswith("ing") and len(w) > 4 and w not in _ING_NOT for w in ws)
    if kind == "ed":
        return bool(_past_words(ws))
    return first in ws


def check_parallel_structure(text):
    short = _few(text, 6, "parallel_structure", "Write a list of three things in the same grammatical form.")
    if short:
        return short
    mixed = None
    unclear = False
    for s in _sents(_strip_speech(text)):
        t = _norm(s).rstrip(".!? ")
        m = re.search(r"((?:[^,;]+,\s+){1,5}[^,;]+?),?\s+(?:and|or)\s+([^,;]+)$", t)
        if m:
            items = [x.strip() for x in m.group(1).split(", ")] + [m.group(2).strip()]
            if len(items) >= 3:
                a, b, c = items[-3], items[-2], items[-1]
                fb, wb = _form(b)
                fc, wc = _form(c)
                if fb == fc != "other":
                    if _has_form(a, fb, wb):
                        return Observation("parallel_structure", "met", [f"{b} / {c}"])
                    mixed = mixed or f"{a} / {b} / {c}"
                elif fb == fc == "other" and wb == wc and wb in _REP_OK:
                    return Observation("parallel_structure", "met", [f"{wb} ... {wb}"])
                elif "other" not in (fb, fc) and fb != fc:
                    mixed = mixed or f"{b} / {c}"
                else:
                    unclear = True
        for pm in _PAIR_RE.finditer(t):
            g = [x for x in pm.groups() if x]
            if len(g) == 2:
                f1, w1 = _form(g[0])
                f2, w2 = _form(g[1])
                if f1 == f2 != "other":
                    return Observation("parallel_structure", "met", [f"{w1} / {w2}"])
                if f1 == f2 == "other" and w1 == w2 and w1 in _REP_OK:
                    return Observation("parallel_structure", "met", [f"{w1} ... {w2}"])
                if "other" not in (f1, f2) and f1 != f2:
                    mixed = mixed or f"{g[0]} / {g[1]}"
    if mixed:
        return Observation("parallel_structure", "not_yet", [mixed], f"These items do not match in form ({mixed}). Make each one start the same way, for example all with -ing.")
    if unclear:
        return Observation("parallel_structure", "unsure", [], "I found a list but couldn't tell whether the items match. Check that each item has the same form (all -ing, all 'to', all past tense...).")
    return Observation("parallel_structure", "not_yet", [], "Write a list of three or more items that all have the same form: 'She loves hiking, swimming and climbing.'")


def _lens(text):
    return [_wc(s) for s in _sents(_strip_speech(text)) if _wc(s)]


def check_sentence_length_variety(text):
    n = _lens(text)
    if len(n) < 3:
        return Observation("sentence_length_variety", "not_yet", [f"{len(n)} sentences"], "Write at least three sentences, some long and some short.")
    lo, hi = min(n), max(n)
    if (hi >= 15 and lo <= 9) or hi - lo >= 10:
        return Observation("sentence_length_variety", "met", [f"{lo} to {hi} words"])
    if hi - lo <= 5:
        return Observation("sentence_length_variety", "not_yet", [f"{lo} to {hi} words"], "Your sentences are all about the same length. Add a long sentence full of detail, then a short one for punch.")
    return Observation("sentence_length_variety", "unsure", [f"{lo} to {hi} words"], "There is some variety. Could one sentence be much shorter or much longer?")


def check_precise_subordination(text):
    short = _few(text, 8, "precise_subordination", "Write a sentence with a joining word such as although, whereas, unless or since.")
    if short:
        return short
    used, problems = [], []
    for s in _sents(_strip_speech(text)):
        t = _norm(s).lower().rstrip(".!? ")
        n = _wc(s)
        first = next((w for w in _SUBORD_LIST if t.startswith(w + " ")), None)
        if first:
            if "," in t:
                used.append(first)
            elif n <= 8 and sum(1 for w in words(t) if w in VERBS or w in _AUX) <= 1:
                problems.append(("fragment", s))
            elif n >= 9:
                problems.append(("comma", s))
            else:
                used.append(first)
        else:
            m = _SUB_RE.search(t)
            if m and not t.startswith(("what ", "why ", "how ")) and (m.group(1) not in ("before", "after") or n >= 8):
                used.append(m.group(1))
    problems = [pr for pr in problems if pr[0] == "fragment" or not used]
    if problems:
        kind, s = problems[0]
        if kind == "fragment":
            return Observation("precise_subordination", "not_yet", [s[:40]], "This begins with a joining word but has no main clause, so it is not a full sentence yet. Attach it to a main clause.")
        return Observation("precise_subordination", "not_yet", [s[:40]], "Put a comma after the opening clause (the part that starts with the joining word).")
    if used:
        return Observation("precise_subordination", "met", list(dict.fromkeys(used))[:3])
    return Observation("precise_subordination", "not_yet", [], "Use a precise joining word (although, whereas, unless, until, since) to show how two ideas connect.")


_SPLICE = re.compile(r",[ \t]+((?:he|she|it|they|we|i|you|there|this|that)\s+(?:is|are|was|were|has|have|had|did|do|does|will|would|can|could|[a-z]+ed)\b)", re.I)
_SPLICE2 = re.compile(r",[ \t]+(?:the|a|an|my|our|his|her|their|this|that)\s+(?:[a-z]+\s+)?([a-z]+)\s+([a-z]+)\b", re.I)
_DETS = {"the", "a", "an", "my", "our", "his", "her", "their", "this", "that", "these", "those", "he", "she", "it", "they", "we", "i", "you", "there"}


def check_clean_sentences(text):
    short = _few(text, 10, "clean_sentences", "Write a longer sentence (at least ten words) so it can be checked for run-ons and fragments.")
    if short:
        return short
    long_one = False
    flat = []
    for para in paragraphs(text):
        flat += _sents(re.sub(r'"[^"]*"', " Q ", _norm(para)))
    for s in flat:
        t = _norm(s).rstrip(".!? ")
        low = t.lower()
        ws = words(t)
        if len(ws) >= 10:
            long_one = True
        m = _SPLICE.search(t)
        if not m:
            for m2 in _SPLICE2.finditer(t):
                w1, w2 = m2.group(1).lower(), m2.group(2).lower()
                if (w1 in VERBS or w1 in _AUX or w1 in PAST_IRREGULAR or _past_words([w1])) or (w2 in VERBS or w2 in _AUX or w2 in PAST_IRREGULAR or _past_words([w2])):
                    m = m2
                    break
        if m:
            before = low[:m.start()]
            bw = words(before)
            aw = words(low[m.start() + 1:])
            if len(bw) >= 3 and bw[0] in _DETS and "," not in before and any(w in VERBS or w in _AUX for w in bw) and not (len(aw) >= 2 and aw[:2] == bw[:2]):
                return Observation("clean_sentences", "not_yet", [t[max(0, m.start() - 15):m.end()]], "Two full sentences are joined by only a comma. Use a full stop, a semicolon, or a joining word such as 'and' or 'because'.")
        nm = re.match(r"^(which|who|whose|whom|including|such as)\b", low)
        if nm and "," not in low and len(ws) <= 12 and s.rstrip().endswith("."):
            return Observation("clean_sentences", "not_yet", [s[:40]], "This starts with a linking word but is not a full sentence. Join it to the sentence before it.")
        sm = re.match(r"^(because|although|though|while|whereas|since|unless|until|if|when)\b", low)
        if sm and "," not in low and len(ws) <= 8 and sum(1 for w in ws if w in VERBS or w in _AUX) <= 1 and s.rstrip().endswith("."):
            return Observation("clean_sentences", "not_yet", [s[:40]], "This is only half a sentence: it starts with a joining word but has no main clause.")
        ands = ws.count("and")
        if (len(ws) > 40 and "," not in t and ";" not in t) or (ands >= 3 and "," not in t):
            return Observation("clean_sentences", "not_yet", [t[:40] + "..."], "This sentence runs on. Split it, or join its ideas with commas and joining words.")
    if long_one:
        return Observation("clean_sentences", "met", ["no run-ons or fragments found"])
    return Observation("clean_sentences", "not_yet", [], "Write at least one long sentence (ten words or more) and check where it ends.")


# --- Paragraph development -------------------------------------------------

_NOT_TOPIC = ("for example", "for instance", "also", "then", "another", "in addition", "additionally", "moreover", "and", "but", "so", "because")


def _eval_paras(text, fn, minimum_sentences=3):
    """Run fn(paragraph_sentences) on each paragraph with enough sentences. Returns list of (index, result)."""
    out = []
    for i, p in enumerate(paragraphs(text)):
        ss = _sents(p)
        if len(ss) >= minimum_sentences:
            out.append((i, fn(ss)))
    return out


def check_topic_sentence(text):
    if len(_sents(text)) < 3:
        return Observation("topic_sentence", "not_yet", [], "Write at least three sentences: a topic sentence that states your main point, then details.")

    def one(ss):
        first = ss[0]
        fl = " ".join(words(first))
        n = _wc(first)
        if first.rstrip().endswith("?") or any(fl.startswith(m + " ") for m in _NOT_TOPIC) or n < 3:
            return "fail", first
        rest = ss[1:]
        k = _keys(first)
        hit = sum(1 for r in rest if k & _keys(r))
        ratio = hit / len(rest)
        if ratio >= 0.5 and hit >= 1:
            return "met", first
        if hit == 0 and len(rest) >= 3:
            return "fail", first
        return "unsure", first

    res = _eval_paras(text, one)
    if not res:
        return Observation("topic_sentence", "not_yet", [], "Write a paragraph of at least three sentences that starts with a topic sentence.")
    bad = next((r for _, r in res if r[0] == "fail"), None)
    if bad:
        return Observation("topic_sentence", "not_yet", [bad[1][:50]], "Start with a topic sentence that states the main point of the paragraph, then make every later sentence develop it.")
    if all(r[0] == "met" for _, r in res):
        return Observation("topic_sentence", "met", [res[0][1][1][:60]])
    return Observation("topic_sentence", "unsure", [], "Check that every sentence develops the idea in your first sentence.")


_EVIDENCE = ("for example", "for instance", "such as", "according to", "one example", "to illustrate", "for one", "as shown", "research", "a study",
             "studies", "survey", "statistics", "percent", "per cent", "data", "evidence from", "in 1", "in 2", "records show", "experts")


def _find_evidence(t):
    """Position and phrase of the first piece of evidence in lower-case normalised text."""
    best = None
    for e in _EVIDENCE:
        m = re.search(r"\b" + re.escape(e) + r"\b", t) if e not in ("in 1", "in 2") else re.search(r"\bin (?:1[0-9]{3}|20[0-9]{2})\b", t)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), m.group(0))
    m = re.search(r"\d", t)
    if m and (best is None or m.start() < best[0]):
        best = (m.start(), re.search(r"\S*\d\S*", t[max(0, m.start() - 0):]).group(0).strip(".,;"))
    m = re.search(r'"[^"]{8,}"', t)
    if m and (best is None or m.start() < best[0]):
        best = (m.start(), "a quotation")
    return best


_EXPLAIN = ("this shows", "this suggests", "this means", "this proves", "this demonstrates", "this reveals", "this explains", "this is why", "which means",
            "which shows", "which suggests", "which explains", "which is why", "which helps", "which allows", "as a result", "therefore", "because",
            "so that", "in other words", "that is why", "it follows", "this matters", "this helps", "this makes", "this allows", "this gives", "thus",
            "consequently", "for this reason", "this indicates", "this highlights", "this reflects", "this illustrates", "this tells us", "this is important",
            "this is significant", "which proves", "which reveals", "which demonstrates", "this led", "this leads", "this encourages", "this protects")


def _find_explain(t, after=0):
    best = None
    for e in _EXPLAIN:
        for m in re.finditer(r"\b" + re.escape(e) + r"\b", t):
            if m.start() > after and (best is None or m.start() < best[0]):
                best = (m.start(), m.group(0))
                break
    return best


def check_evidence_example(text):
    short = _few(text, 8, "evidence_example", "Add a specific example, fact, number or quotation to support your point.", strip=False)
    if short:
        return short
    ev = _find_evidence(_norm(text).lower())
    if ev:
        return Observation("evidence_example", "met", [ev[1]])
    return Observation("evidence_example", "not_yet", [], "Add specific evidence: 'For example...', 'According to...', a number, a date or a short quotation.")


def check_elaboration(text):
    short = _few(text, 12, "elaboration", "Write a few sentences: a point, a piece of evidence, and an explanation of what it shows.", strip=False)
    if short:
        return short
    t = _norm(text).lower()
    ev = _find_evidence(t)
    if not ev:
        ex = _find_explain(t)
        return Observation("elaboration", "not_yet", [ex[1]] if ex else [], "Support your point with specific evidence first ('For example...', 'According to...', a number or a quotation), then explain it.")
    ex = _find_explain(t, ev[0])
    if ex:
        return Observation("elaboration", "met", [ev[1], ex[1]])
    return Observation("elaboration", "not_yet", [ev[1]], "You gave evidence, but did not say what it shows. After it, add a sentence beginning 'This shows...' or 'This means...' that explains why it matters.")


_CONCLUDE = ("overall", "in short", "in conclusion", "to conclude", "therefore", "thus", "as a result", "for these reasons", "for this reason", "this is why",
             "that is why", "clearly", "ultimately", "in this way", "consequently", "to sum up", "in summary", "all in all", "in the end", "so", "these",
             "this shows", "for all these reasons", "altogether", "in brief", "taken together", "all of this", "in the long run", "put simply")


def check_paragraph_conclusion(text):
    if len(_sents(text)) < 3:
        return Observation("paragraph_conclusion", "not_yet", [], "Write a full paragraph and finish it with a concluding sentence.")

    def one(ss):
        last, first = ss[-1], ss[0]
        lw = " ".join(words(last))
        mark = next((m for m in _CONCLUDE if lw.startswith(m + " ")), None)
        overlap = _keys(first) & _keys(last)
        if last.rstrip().endswith("?"):
            return "fail", last
        if mark:
            return "met", mark
        if overlap and lw != " ".join(words(first)):
            return "met", sorted(overlap)[0]
        return "fail", last

    res = _eval_paras(text, one)
    if not res:
        return Observation("paragraph_conclusion", "not_yet", [], "Write a paragraph of at least three sentences, ending with a concluding sentence.")
    bad = next((r for _, r in res if r[0] == "fail"), None)
    if bad:
        return Observation("paragraph_conclusion", "not_yet", [bad[1][:50]], "Finish with a concluding sentence that returns to your main idea, for example 'This shows that...' or 'Overall,...'.")
    return Observation("paragraph_conclusion", "met", [res[0][1][1]])


_TR_GROUPS = {
    "addition": ("also", "furthermore", "moreover", "in addition", "besides", "another", "as well", "additionally", "equally"),
    "contrast": ("however", "but", "yet", "although", "though", "whereas", "while", "in contrast", "on the other hand", "nevertheless", "even so", "instead", "despite"),
    "cause": ("because", "therefore", "as a result", "consequently", "since", "so", "for this reason", "thus", "hence", "due to"),
    "example": ("for example", "for instance", "such as", "in particular", "specifically", "to illustrate"),
    "sequence": ("first", "second", "third", "next", "then", "finally", "after that", "later", "meanwhile", "afterwards", "at first", "eventually", "lastly", "before", "once"),
    "conclusion": ("overall", "in conclusion", "in short", "to sum up", "in summary", "ultimately", "in the end", "all in all"),
}


def check_transition_range(text):
    short = _few(text, 15, "transition_range", "Write a paragraph of several sentences and link them with transition words.")
    if short:
        return short
    t = _phrase_text(text)
    kinds, found = set(), []
    for kind, ws in _TR_GROUPS.items():
        for w in ws:
            if f" {w} " in t:
                kinds.add(kind)
                found.append(w)
                break
    if len(kinds) >= 3:
        return Observation("transition_range", "met", found[:4])
    return Observation("transition_range", "not_yet", found[:2], "Use transitions that do different jobs: adding (also), contrast (however), cause (because, as a result), example (for example) and sequence (first, next, finally).")


_SIM = ("both", "similarly", "likewise", "in the same way", "just as", "alike", "in common", "share", "shares", "the same", "similar to", "as well as", "equally")
_DIFF = ("whereas", "while", "unlike", "in contrast", "by contrast", "on the other hand", "however", "differs", "differ", "different from", "but", "although", "yet",
         "on the contrary", "compared with", "compared to", "rather than", "instead of", "in comparison")


def check_compare_contrast(text):
    short = _few(text, 15, "compare_contrast", "Write a paragraph that compares two things: show one way they are alike and one way they are different.")
    if short:
        return short
    t = _phrase_text(text)
    s = _has_phrase(t, _SIM)
    d = _has_phrase(t, _DIFF)
    if s and d:
        return Observation("compare_contrast", "met", [s[0], d[0]])
    if d:
        return Observation("compare_contrast", "not_yet", d[:1], "You showed a difference. Now show how the two things are alike too (both, similarly, just as...).")
    if s:
        return Observation("compare_contrast", "not_yet", s[:1], "You showed a similarity. Now show a difference (whereas, unlike, however...).")
    return Observation("compare_contrast", "not_yet", [], "Use comparing words (both, similarly) and contrasting words (whereas, unlike, however) to link the two things.")


_CAUSES = ("because", "since", "due to", "caused by", "as a result of", "thanks to", "owing to", "results from", "stems from", "is the result of", "because of")
_EFFECTS = ("as a result", "therefore", "consequently", "led to", "leads to", "lead to", "results in", "resulted in", "causes", "caused", "which means",
            "for this reason", "this meant", "thus", "hence", "brings about", "contributes to", "forced", "so that")


def check_cause_effect(text):
    short = _few(text, 15, "cause_effect", "Write a paragraph that explains a cause and its effect.")
    if short:
        return short
    t = _phrase_text(text)
    found = list(dict.fromkeys(_has_phrase(t, _CAUSES) + _has_phrase(t, _EFFECTS)))
    if len(found) >= 2:
        return Observation("cause_effect", "met", found[:3])
    return Observation("cause_effect", "not_yet", found, "Link causes to effects with at least two signal words, such as 'because', 'as a result', 'led to' and 'therefore'.")


# --- Essays and argument ---------------------------------------------------

_ANNOUNCE = re.compile(r"\b(this essay|in this essay|this paper|in this paper|i am going to|i'm going to|i will (?:write|talk|discuss|explain|show|tell)|my essay|my topic|"
                       r"today i|i am writing about|i will be writing|the topic of|this report will|going to talk about|going to write about|i want to talk about)\b")
_REASON = re.compile(r"\b(because|although|though|even though|while|whereas|since|due to|owing to|so that|not only|as a result of|thanks to)\b|\bby \w+ing\b|;|\b[\w'-]+, [\w' -]+,? (?:and|or) [\w' -]+")
_CLAIM = set("""should must ought need needs can could will best better worst worse most important essential vital crucial necessary valuable harmful beneficial
unfair fair wrong right dangerous safe effective ineffective worth deserve deserves demand demands require requires threaten threatens outweigh outweighs improve
improves protect protects harm harms damage damages benefit benefits argue believe proves prove shows depends remain remains become becomes key greater
stronger weaker responsible urgent significant meaningful powerful lasting more less rather instead cannot cause causes shape shapes""".split())


def _thesis_in(sents):
    ann = None
    for s in sents:
        t = _norm(s).lower()
        if _ANNOUNCE.search(t):
            ann = ann or s
            continue
        if s.rstrip().endswith("?") or _wc(s) < 8:
            continue
        if _REASON.search(t):
            if set(words(t)) & _CLAIM:
                return "met", s
            return "unsure", s
    return ("announce", ann) if ann else ("none", None)


def check_thesis_statement(text):
    paras = paragraphs(text)
    if not paras or len(words(text)) < 8:
        return Observation("thesis_statement", "not_yet", [], "Write one clear sentence that states your claim and why you believe it.")
    kind, s = _thesis_in(_sents(paras[0]))
    if kind == "met":
        return Observation("thesis_statement", "met", [s[:70]])
    if kind == "unsure":
        return Observation("thesis_statement", "unsure", [s[:70]], "This might be your thesis, but I couldn't see a clear claim (should, must, is more important than...). Does it say what you think?")
    if kind == "announce":
        return Observation("thesis_statement", "not_yet", [s[:50]], "That announces the topic instead of making a claim. State your position and your main reason: 'Schools should start later because...'.")
    return Observation("thesis_statement", "not_yet", [], "Add a thesis sentence: a claim plus your reasons, for example with 'because' or 'although'.")


_HOOK_START = ("imagine", "picture", "consider", "what if", "have you ever", "did you know", "suppose", "think of", "close your eyes")


def check_introduction(text):
    paras = paragraphs(text)
    if not paras:
        return Observation("introduction", "not_yet", [], "Write an introduction of at least three sentences: a hook, some context, and your thesis.")
    ss = _sents(paras[0])
    if len(ss) < 3:
        return Observation("introduction", "not_yet", [f"{len(ss)} sentences"], "An introduction needs at least three sentences: a hook, some background, and your thesis.")
    kind, thesis = _thesis_in(ss[1:])
    if kind not in ("met", "unsure"):
        return Observation("introduction", "not_yet", [], "End your introduction with a thesis: a claim plus your reasons, not just an announcement of the topic.")
    first = _norm(ss[0])
    fl = " ".join(words(first))
    hook = first.rstrip().endswith("?") or any(fl.startswith(h) for h in _HOOK_START) or re.search(r"\d", first) or '"' in first or _wc(first) <= 7
    if kind == "met" and hook:
        return Observation("introduction", "met", [first[:50]])
    if kind == "met":
        return Observation("introduction", "unsure", [], "You have background and a thesis. Could your first sentence be a hook: a question, a surprising fact or a short scene?")
    return Observation("introduction", "unsure", [], "I couldn't see a clear claim in the thesis. Check that it says what you think and why.")


def check_multi_paragraph(text):
    paras = paragraphs(text)
    if len(paras) < 3:
        return Observation("multi_paragraph", "not_yet", [f"{len(paras)} paragraphs"], "Write at least three paragraphs (introduction, body, conclusion), leaving an empty line between them.")
    thin = [i + 1 for i, p in enumerate(paras) if len(_sents(p)) < 2]
    if thin:
        return Observation("multi_paragraph", "not_yet", [f"paragraph {thin[0]}"], "Each paragraph needs at least two sentences about one idea.")
    return Observation("multi_paragraph", "met", [f"{len(paras)} paragraphs"])


_LINKS_ALL = tuple(PARAGRAPH_LINKS) + ("another", "second", "third", "yet", "but", "while", "although", "despite", "given this", "with this in mind", "beyond this",
                                       "at the same time", "by contrast", "in addition", "to begin with", "turning to", "this idea", "this view", "these", "such",
                                       "just as", "so far", "in the same way", "a second", "a third", "one reason", "another reason", "the second", "the third", "the next",
                                       "not only", "more importantly", "beyond", "by comparison", "even so", "similarly", "for these reasons")


def check_paragraph_transitions(text):
    paras = paragraphs(text)
    if len(paras) < 2:
        return Observation("transitions_between_paragraphs", "not_yet", [f"{len(paras)} paragraph"], "Write at least two paragraphs, then link each new paragraph to the one before.")
    explicit, echoed = [], []
    for prev, cur in zip(paras, paras[1:]):
        ps, cs = _sents(prev), _sents(cur)
        if not ps or not cs:
            continue
        start = " " + " ".join(words(cs[0])[:6]) + " "
        hit = next((lk for lk in _LINKS_ALL if start.startswith(f" {lk} ")), None)
        if hit:
            explicit.append(hit)
        elif _keys(ps[-1]) & _keys(cs[0]):
            echoed.append(sorted(_keys(ps[-1]) & _keys(cs[0]))[0])
    need = -(-(len(paras) - 1) // 2)
    if explicit and len(explicit) + len(echoed) >= need:
        return Observation("transitions_between_paragraphs", "met", (explicit + echoed)[:3])
    return Observation("transitions_between_paragraphs", "not_yet", explicit + echoed,
                       "Begin each new paragraph with a phrase that links back to the last one ('In addition,', 'However,', 'This pattern also appears...') or repeat a key idea from the end of the paragraph before.")


_RESTATE_MARK = ("in conclusion", "to conclude", "overall", "in short", "ultimately", "in the end", "to sum up", "in summary", "all in all", "taken together", "for these reasons")
_EXTEND = ("future", "next", "should", "must", "imagine", "beyond", "wider", "matters", "remember", "challenge", "consider", "ask ourselves", "if we", "let us",
           "we can", "we need", "the next time", "more than", "responsibility", "hope", "will", "every", "generation", "society", "world", "could", "begin", "start", "choose")


def check_essay_conclusion(text):
    paras = paragraphs(text)
    if len(paras) < 3:
        return Observation("essay_conclusion", "not_yet", [f"{len(paras)} paragraphs"], "An essay needs a separate concluding paragraph: write at least three paragraphs.")
    last = paras[-1]
    ss = _sents(last)
    if len(ss) < 2:
        return Observation("essay_conclusion", "not_yet", [], "Give your conclusion at least two sentences: restate your thesis in new words, then say why it matters.")
    t = _phrase_text(last)
    mark = _has_phrase(t, _RESTATE_MARK)
    overlap = set()
    for s in _sents(paras[0]):
        overlap |= _keys(s)
    overlap &= _keys(last)
    ext = [w for w in _EXTEND if f" {w} " in t]
    ext_ok = ext and len(ss) >= 2
    if (mark or len(overlap) >= 2) and ext_ok:
        return Observation("essay_conclusion", "met", (mark[:1] or sorted(overlap)[:1]) + ext[:1])
    if mark or len(overlap) >= 2:
        return Observation("essay_conclusion", "not_yet", mark[:1] or sorted(overlap)[:1], "You return to your thesis. Now extend it: say what we should do, what it means for the future, or why it matters beyond this topic.")
    return Observation("essay_conclusion", "not_yet", [], "Return to your thesis in new words (for example 'Overall,...') and then extend it to a wider point.")


_CONCEDE = ("some people", "some argue", "some say", "some believe", "some might", "some may", "some would", "critics", "opponents", "others argue", "others believe",
            "others say", "it is true that", "it is often said", "many people believe", "many argue", "admittedly", "of course", "one might argue", "one could argue",
            "it could be argued", "it may be argued", "it might seem", "may object", "might object", "might say", "may say", "people may think", "granted",
            "it is possible that", "some critics", "skeptics", "sceptics", "some claim", "a common objection", "it is sometimes argued")
_REBUT = ("however", "but", "yet", "nevertheless", "nonetheless", "still", "on the other hand", "even so", "in fact", "despite this", "this view", "this argument",
          "this overlooks", "this ignores", "this is not", "that is not", "while this", "although this", "in reality", "actually", "on closer", "this claim",
          "that claim", "the problem with", "this objection", "this concern", "does not", "fails to", "overlook", "ignore")


def check_counterargument(text):
    short = _few(text, 12, "counterargument", "Write a paragraph that states an opposing view and answers it.", strip=False)
    if short:
        return short
    t = _phrase_text(text)
    c = [(t.find(f" {p} "), p) for p in _CONCEDE if f" {p} " in t]
    if not c:
        return Observation("counterargument", "not_yet", [], "Name an opposing view fairly ('Some people argue that...') and then answer it ('However,...').")
    pos, phrase = min(c)
    r = [p for p in _REBUT if t.find(f" {p} ", pos + len(phrase)) != -1]
    if r:
        return Observation("counterargument", "met", [phrase, r[0]])
    return Observation("counterargument", "not_yet", [phrase], "You named the other side. Now rebut it: explain why your position is still stronger, starting with 'However,' or 'Yet'.")


_SPEAK = r"(?:says?|said|writes?|wrote|argues?|argued|states?|stated|explains?|explained|notes?|noted|claims?|claimed|observes?|observed|reports?|reported|suggests?|suggested|points? out|pointed out|describes?|described|believes?|believed|insists?|insisted|asserts?|asserted|found|finds|concludes?|concluded|warns?|warned|adds?|added|reveals?|revealed|tells?|told)"
_SRC = r"(?:[Tt]he (?:author|writer|poet|report|study|article|text|narrator|historian|scientist|researcher|researchers|book|poem|passage|essay|editor|survey|museum|ministry|organisation|organization|speaker|journalist|scholar|biographer|novelist)|[A-Z][\w'-]+(?: [A-Z][\w'-]+){0,2})"
_ATTR_RE = re.compile(rf"\b(?:[Aa]ccording to (?:the )?\w+|{_SRC}(?:,? (?:\w+ly )?)?\s*(?:also |further |then )?{_SPEAK}\b)")
_CITE_RE = re.compile(r"[A-Z][A-Za-z'-]+ \((?:19|20)\d\d[a-z]?\)|\([A-Z][A-Za-z'-]+(?:,? (?:and|&) [A-Z][A-Za-z'-]+| et al\.)?,? (?:p+\. ?)?(?:\d{4}[a-z]?|\d{1,4})(?:, p+\. ?\d+)?\)|\[\d+\]")


def _quotes(text):
    return [m for m in re.finditer(r'"([^"]{8,}?)"', _norm(text)) if len(words(m.group(1))) >= 3]


def check_quotation_attribution(text):
    short = _few(text, 12, "quotation_attribution", "Write a few sentences that use a quotation or a paraphrase and say who it comes from.", strip=False)
    if short:
        return short
    t = _norm(text)
    qs = _quotes(t)
    sents_ = _sents(t)
    if qs:
        for q in qs:
            idx = next((i for i, s in enumerate(sents_) if q.group(1)[:20] in s), None)
            near = " ".join(sents_[max(0, (idx or 0) - 1):(idx or 0) + 2]) if idx is not None else t
            if not (_ATTR_RE.search(near) or _CITE_RE.search(near)):
                return Observation("quotation_attribution", "not_yet", ['"' + q.group(1)[:30] + '..."'], "Say who said or wrote this quotation: 'According to...' or 'The author writes that...'. A quotation without a source is a 'floating' quote.")
        m = _ATTR_RE.search(t) or _CITE_RE.search(t)
        return Observation("quotation_attribution", "met", [m.group(0)])
    m = _ATTR_RE.search(t) or _CITE_RE.search(t)
    if m:
        return Observation("quotation_attribution", "met", [m.group(0)])
    return Observation("quotation_attribution", "not_yet", [], "Bring in a source: quote a few exact words in quotation marks or paraphrase them, and say whose idea it is ('According to...').")


_NAME_ATTR = re.compile(rf"\b([A-Z][a-z]+(?: [A-Z][a-z]+)?)(?:,? (?:\w+ly )?)?\s*(?:also |further )?{_SPEAK}\b|\b[Aa]ccording to ([A-Z][a-z]+(?: [A-Z][a-z]+)?)|\(([A-Z][a-z]+)[^)]*\d{{4}}")
_SYNTH = ("while", "whereas", "similarly", "likewise", "in contrast", "together", "both", "building on", "agree", "agrees", "disagree", "disagrees", "taken together",
          "by contrast", "however", "unlike", "echoes", "supports", "contradicts", "complements", "extends", "confirms", "differs", "differ", "in line with", "meanwhile",
          "but", "although", "converge", "diverge", "reinforces", "challenges")
_NAME_STOP = {"However", "While", "Although", "Overall", "Therefore", "Meanwhile", "Similarly", "Yet", "Both", "Unlike", "This", "These", "That", "Together"}


def check_source_synthesis(text):
    short = _few(text, 20, "source_synthesis", "Write a paragraph that brings together at least two sources and shows how they connect.", strip=False)
    if short:
        return short
    t = _norm(text)
    names = set()
    for m in _NAME_ATTR.finditer(t):
        n = next(g for g in m.groups() if g)
        if n not in _NAME_STOP:
            names.add(n.split()[-1].lower())
    for m in re.finditer(r"\b[Tt]he (report|study|article|survey|book|poem|essay) (?:by|from|of) ([A-Z][a-z]+)", t):
        names.add(m.group(2).lower())
    if len(names) < 2:
        return Observation("source_synthesis", "not_yet", sorted(names), "Name at least two different sources (for example 'Haddad argues...' and 'According to Nasser...') and bring them together.")
    pt = _phrase_text(t)
    syn = _has_phrase(pt, _SYNTH)
    if syn:
        return Observation("source_synthesis", "met", sorted(names)[:2] + syn[:1])
    return Observation("source_synthesis", "not_yet", sorted(names), "You mention two sources, but they sit side by side. Show how they connect: do they agree, differ, or build on each other?")


_ANALYSE = ("suggests", "shows", "reveals", "highlights", "emphasises", "emphasizes", "conveys", "creates", "implies", "illustrates", "demonstrates", "reflects",
            "captures", "evokes", "portrays", "builds", "underlines", "hints", "signals", "stresses", "makes the reader", "the reader", "the effect", "contrasts",
            "reinforces", "symbolises", "symbolizes", "echoes", "invites")
_TEXTREF = ("author", "writer", "poet", "narrator", "text", "poem", "story", "passage", "line", "word", "phrase", "novel", "speech", "character", "essay", "article")


def check_text_analysis(text):
    short = _few(text, 15, "text_analysis", "Write a few sentences that quote the text and explain what the words show.", strip=False)
    if short:
        return short
    t = _norm(text)
    qs = _quotes(t)
    pt = _phrase_text(t)
    verbs = [v for v in _ANALYSE if f" {v} " in pt]
    ref = [w for w in _TEXTREF if f" {w} " in pt or f" {w}s " in pt]
    if qs and verbs and ref:
        return Observation("text_analysis", "met", ['"' + qs[0].group(1)[:25] + '..."', verbs[0]])
    if not qs:
        return Observation("text_analysis", "not_yet", [], "Quote a few exact words from the text (in quotation marks) and then analyse them.")
    if not verbs:
        return Observation("text_analysis", "not_yet", [], "Do not just quote: explain what the words suggest or reveal, using verbs such as 'suggests', 'reveals' or 'highlights'.")
    return Observation("text_analysis", "not_yet", [], "Say whose words they are (the author, the narrator, the poet) so the reader knows what you are analysing.")


# --- Narrative and reflective writing --------------------------------------

_SPEECH_VERBS = set("""said says asked replied whispered shouted called cried answered yelled muttered exclaimed added explained suggested announced
declared warned begged urged sighed laughed groaned murmured insisted""".split())


def check_dialogue_craft(text):
    t = _norm(text)
    qs = list(re.finditer(r'"([^"]+)"', t))
    if len(qs) < 2:
        return Observation("dialogue_craft", "not_yet", [f"{len(qs)} spoken parts"], "Write at least two lines of dialogue inside speech marks.")
    for q in qs:
        inner = q.group(1).rstrip()
        if not inner.endswith((",", ".", "!", "?", "...", "—")):
            return Observation("dialogue_craft", "not_yet", ['"' + inner[-18:] + '"'], "End each spoken line with a comma, full stop, ! or ? inside the speech marks.")
    beat = False
    ss = _sents(t)
    for i, s in enumerate(ss):
        has_q = '"' in s
        narr = re.sub(r'"[^"]*"', " ", s)
        nw = [w for w in words(narr) if w not in _SPEECH_VERBS]
        if has_q and len(nw) >= 3:
            beat = True
        if not has_q and _wc(s) >= 3:
            nb = ss[i - 1:i] + ss[i + 1:i + 2]
            if any('"' in x for x in nb):
                beat = True
    if beat:
        return Observation("dialogue_craft", "met", [qs[0].group(1)[:25]])
    return Observation("dialogue_craft", "not_yet", [], "Add an action beat beside the speech (what the speaker does, sees or feels), not only 'said'.")


_THOUGHT = ("thought", "wondered", "realised", "realized", "felt", "hoped", "wished", "knew", "imagined", "worried", "remembered", "decided", "doubted", "feared",
            "believed", "wanted", "sensed", "suspected", "understood", "wondering", "hoping", "thinking", "noticed that", "told myself", "asked myself")


def check_inner_thoughts(text):
    short = _few(text, 15, "inner_thoughts", "Write a short scene that lets the reader inside a character's head.")
    if short:
        return short
    ws = words(_strip_speech(text))
    found = [w for w in ws if w in _THOUGHT]
    pt = _phrase_text(_strip_speech(text))
    found += [p for p in ("told myself", "asked myself", "noticed that") if f" {p} " in pt]
    if len(found) >= 2:
        return Observation("inner_thoughts", "met", list(dict.fromkeys(found))[:3])
    return Observation("inner_thoughts", "not_yet", found[:1], "Show what the narrator thinks or feels at the key moment ('I wondered whether...', 'I realised that...'). Use at least two thought words.")


_LOOKBACK = ("looking back", "at the time", "back then", "used to", "when i was", "last year", "that day", "at first", "i remember", "i remembered", "once", "years ago",
             "before that", "that summer", "that morning", "that evening", "in the past", "i had always", "until then")
_INSIGHT = ("i learned", "i realised", "i realized", "i now", "i understand", "taught me", "this taught", "changed my", "i have come to", "it made me", "i discovered",
            "now i know", "i no longer", "since then", "from then on", "what i learned", "i see now", "i have learned", "i learnt", "i began to", "i came to", "i now know",
            "i understood", "made me realise", "made me realize", "i know now")


def check_reflection(text):
    short = _few(text, 25, "reflection", "Write a reflection: describe an experience, then say what it taught you.")
    if short:
        return short
    pt = _phrase_text(text)
    me = [w for w in words(text) if w in ("i", "my", "me", "myself")]
    look = _has_phrase(pt, _LOOKBACK)
    ins = _has_phrase(pt, _INSIGHT)
    if len(me) >= 2 and look and ins:
        return Observation("reflection", "met", [look[0], ins[0]])
    if not me:
        return Observation("reflection", "not_yet", [], "A reflection is personal: write about your own experience using 'I' and 'my'.")
    if not ins:
        return Observation("reflection", "not_yet", look[:1], "Say what you learned or how you changed: 'I realised that...', 'Since then, I...'. A reflection explains the meaning of the experience.")
    return Observation("reflection", "not_yet", ins[:1], "Show the contrast between then and now: 'At first I...', 'Looking back,...'.")


# --- Style, tone and rhetoric ----------------------------------------------

_WORDY = (
    "due to the fact that", "in spite of the fact that", "despite the fact that", "owing to the fact that", "at this point in time", "at the present time",
    "in the event that", "a large number of", "the majority of", "for the purpose of", "it is important to note that", "it should be noted that",
    "it goes without saying that", "needless to say", "as a matter of fact", "for all intents and purposes", "each and every",
    "in today's society", "there is no doubt that", "with regard to", "with regards to", "in regard to", "has the ability to", "in the near future",
    "on a daily basis", "past history", "end result", "basic fundamentals", "completely finished", "free gift", "advance planning",
    "close proximity", "final outcome", "future plans", "very unique", "absolutely essential", "revert back", "repeat again", "added bonus",
    "in my opinion i think", "in my opinion, i think", "in my opinion i believe", "in my opinion, i believe", "in a timely manner",
    "in view of the fact that", "for the reason that", "until such time as", "in the final analysis", "it is a fact that", "what i mean to say is")
_WORDY_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in sorted(_WORDY, key=len, reverse=True)) + r")\b|\bthe reason (?:why|that) [^.!?]{0,60}? is because\b")


def check_concision(text):
    short = _few(text, 10, "concision", "Write a few sentences (at least ten words) so they can be checked for wordiness.")
    if short:
        return short
    found = [m.group(0) for m in _WORDY_RE.finditer(_norm(text).lower().replace("’", "'"))]
    if found:
        return Observation("concision", "not_yet", list(dict.fromkeys(found))[:3], f"'{found[0]}' can be cut or shortened. Say it in fewer words (for example 'because' for 'due to the fact that').")
    return Observation("concision", "met", [], "")


def check_active_voice(text):
    short = _few(text, 8, "active_voice", "Write a few sentences about who did what.")
    if short:
        return short
    t = _norm(_strip_speech(text)).lower()
    passives = [m for m in _PASSIVE_RE.finditer(t) if m.group(2) not in _ED_ADJ]
    agentful = [m for m in passives if re.match(r"\s*(?:\w+\s+){0,4}?by\s", re.split(r"[.;!?]", t[m.end():])[0] + " ")]
    if agentful:
        m = agentful[0]
        return Observation("active_voice", "not_yet", [m.group(0)], f"'{m.group(0)}' is passive. Put the doer first: say who did the action, then what they did.")
    if len(passives) >= 2:
        return Observation("active_voice", "unsure", [m.group(0) for m in passives][:2], "Several sentences are passive. That is fine when the doer is unknown, but could any of them name who did the action?")
    return Observation("active_voice", "met", [m.group(0) for m in passives][:1], "")


_LIGHT_VERB = re.compile(r"\b(?:make|makes|made|making|take|takes|took|taken|taking|give|gives|gave|given|giving|conduct|conducts|conducted|conducting|perform|performs|performed|"
                         r"performing|carry out|carries out|carried out|carrying out|provide|provides|provided|providing|have|had|hold|held)\s+(?:a|an|the)\s+"
                         r"(?:decision|discussion|investigation|analysis|examination|assessment|evaluation|consideration|comparison|attempt|suggestion|recommendation|"
                         r"explanation|description|observation|improvement|reduction|contribution|inquiry|review|calculation|announcement|presentation)\b")
_NOMINAL = re.compile(r"\b(?:the|an?)\s+(?:implementation|utili[sz]ation|facilitation|establishment|determination|optimi[sz]ation|operationali[sz]ation|commencement)\s+of\b")
_STACK = re.compile(r"\b\w{5,}(?:tion|sion|ment|ance|ence)\s+of\b")


def check_nominalisation(text):
    short = _few(text, 8, "nominalisation", "Write a few sentences with strong verbs.")
    if short:
        return short
    t = _norm(text).lower()
    m = _LIGHT_VERB.search(t) or _NOMINAL.search(t)
    if m:
        return Observation("nominalisation", "not_yet", [m.group(0)], f"'{m.group(0)}' buries the action in a noun. Use the verb itself (for example 'decide' instead of 'make a decision').")
    stacks = _STACK.findall(t)
    if len(stacks) >= 3:
        return Observation("nominalisation", "not_yet", stacks[:2], "Too many noun phrases in the form 'the ___tion of'. Turn some of them back into verbs.")
    return Observation("nominalisation", "met", [], "")


_INFORMAL_ACAD = ("a lot of", "lots of", "kids", "guys", "stuff", "thing", "things", "really", "pretty much", "kind of", "sort of", "awesome", "cool", "super", "gonna",
                  "wanna", "gotta", "okay", "ok", "yeah", "nope", "whatever", "totally", "literally", "basically", "anyway", "a bit", "tons of", "bunch of", "huge", "got",
                  "amazing", "so many", "so much", "nice", "bad", "good")
_INFORMAL_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in sorted(_INFORMAL_ACAD, key=len, reverse=True)) + r")\b")


def check_academic_tone(text):
    short = _few(text, 15, "academic_tone", "Write a formal paragraph of at least fifteen words.")
    if short:
        return short
    t = _norm(_strip_speech(text))
    low = t.lower()
    c = _CONTRACTION_RE.search(t)
    if c:
        return Observation("academic_tone", "not_yet", [c.group(0)], f"Avoid contractions in formal writing: write out '{c.group(0)}'.")
    inf = _INFORMAL_RE.search(low)
    if inf:
        return Observation("academic_tone", "not_yet", [inf.group(0)], f"'{inf.group(0)}' sounds informal or vague. Choose a more precise, formal word.")
    if "!" in t:
        return Observation("academic_tone", "not_yet", ["!"], "Exclamation marks sound emotional rather than formal. End with a full stop.")
    you = re.search(r"\b(you|your|you're)\b", low)
    if you:
        return Observation("academic_tone", "not_yet", [you.group(0)], "Formal writing usually avoids speaking to 'you'. Use 'readers', 'people' or a specific group.")
    if len(_sents(t)) < 2:
        return Observation("academic_tone", "not_yet", [], "Write at least two sentences in a formal tone.")
    return Observation("academic_tone", "met", [], "")


_STARTERS_SKIP = {"the", "a", "an", "it", "is", "was", "this", "that", "and", "but", "in", "of"}
_ANAPH_ONE = {"we", "never", "every", "no", "let", "imagine", "with", "for", "i", "they"}


def check_anaphora(text):
    short = _few(text, 12, "anaphora", "Write a sentence that repeats an opening phrase three times for emphasis.")
    if short:
        return short
    segs = [re.sub(r"^(?:and|but|or|so|yet)\s+", "", s.strip(), flags=re.I) for s in re.split(r"[.;!?,:]\s*", _norm(_strip_speech(text))) if s.strip()]
    starts2, starts1 = [], []
    for s in segs:
        ws = [w for w in words(s)]
        if len(ws) >= 3:
            starts2.append(" ".join(ws[:2]))
            starts1.append(ws[0])
    for p in dict.fromkeys(starts2):
        if starts2.count(p) >= 3 and not set(p.split()) <= _STARTERS_SKIP:
            return Observation("anaphora", "met", [f"'{p}' x{starts2.count(p)}"])
    for p in dict.fromkeys(starts1):
        if starts1.count(p) >= 3 and p in _ANAPH_ONE:
            return Observation("anaphora", "met", [f"'{p}' x{starts1.count(p)}"])
    return Observation("anaphora", "not_yet", [], "Repeat the opening words of three sentences or clauses in a row ('We will..., we will..., we will...') to build rhythm and emphasis.")


def check_rhetorical_question(text):
    ss = _sents(_strip_speech(text))
    if len(ss) < 3:
        return Observation("rhetorical_question", "not_yet", [f"{len(ss)} sentences"], "Write at least three sentences, including one question that you then answer.")
    qs = [i for i, s in enumerate(ss) if s.rstrip().endswith("?")]
    if not qs:
        return Observation("rhetorical_question", "not_yet", [], "Add one question that makes the reader think, then answer it in the next sentence.")
    if len(qs) > 2 and len(qs) * 3 > len(ss):
        return Observation("rhetorical_question", "not_yet", [ss[qs[0]][:40]], "Too many questions weaken the effect. Keep one or two, and answer them.")
    for i in qs:
        if i + 1 < len(ss) and not ss[i + 1].rstrip().endswith("?"):
            return Observation("rhetorical_question", "met", [ss[i][:50]])
    return Observation("rhetorical_question", "not_yet", [ss[qs[0]][:40]], "A rhetorical question works best when you answer it straight away in the next sentence.")


_ETHOS = ("expert", "experts", "doctor", "doctors", "scientist", "scientists", "professor", "professors", "researcher", "researchers", "engineer", "engineers",
          "years of experience", "trusted", "reliable", "credible", "qualified", "according to", "authority", "authorities", "ministry", "university", "institute",
          "organisation", "organization", "museum", "as a teacher", "as a parent", "as a student", "as a doctor", "as an engineer", "as a scientist", "my experience")
_LOGOS = ("percent", "per cent", "statistics", "data", "evidence", "therefore", "because", "proves", "logic", "figures", "studies show", "research shows",
          "the numbers", "measured", "recorded", "for example", "as a result", "it follows")
_PATHOS = ("imagine", "fear", "hope", "proud", "suffer", "suffering", "heart", "love", "family", "families", "children", "child", "safe", "protect", "tears", "pain",
           "sorrow", "joy", "dream", "danger", "dangerous", "future", "generation", "generations", "shame", "compassion", "mercy", "kindness", "urgent", "heartbreaking",
           "unfair", "worry", "afraid", "lives", "feel", "feeling", "mother", "mothers", "father", "fathers")


def check_rhetorical_appeals(text):
    short = _few(text, 25, "rhetorical_appeals", "Write a short persuasive paragraph (at least 25 words) that uses more than one kind of appeal.")
    if short:
        return short
    t = _norm(text).lower()
    pt = _phrase_text(t)
    ethos = _has_phrase(pt, _ETHOS)
    logos = _has_phrase(pt, _LOGOS) or ([m.group(0)] if (m := re.search(r"\d+\s*(?:%|percent)|\b\d{2,}\b", t)) else [])
    pathos = _has_phrase(pt, _PATHOS)
    got = [(n, e[0]) for n, e in (("ethos", ethos), ("logos", logos), ("pathos", pathos)) if e]
    if len(got) >= 2:
        return Observation("rhetorical_appeals", "met", [f"{n}: {e}" for n, e in got])
    missing = [n for n, e in (("ethos (credibility)", ethos), ("logos (facts and logic)", logos), ("pathos (feelings)", pathos)) if not e]
    return Observation("rhetorical_appeals", "not_yet", [f"{n}: {e}" for n, e in got], "Use at least two kinds of appeal. You could add " + missing[0] + ".")


_HEDGES = ("may", "might", "could", "suggests", "suggest", "appears", "appear", "seems", "seem", "tends", "tend", "likely", "unlikely", "probably", "possibly",
           "perhaps", "often", "generally", "usually", "typically", "in many cases", "in most cases", "to some extent", "largely", "mostly", "mainly", "somewhat",
           "apparently", "arguably", "presumably", "approximately", "roughly", "nearly", "some", "many", "most", "few", "several", "indicates", "indicate",
           "it is possible", "can sometimes", "in some cases", "to a degree", "relatively", "partly", "partially", "about")
_OVERCLAIM = ("always", "never", "everyone", "everybody", "nobody", "no one", "all people", "everything", "nothing", "proves", "proof that", "undoubtedly",
              "obviously", "without a doubt", "without doubt", "certainly", "definitely", "absolutely", "completely", "totally", "entirely", "impossible", "every single",
              "100%", "the only", "all of them")


def check_hedging_precision(text):
    short = _few(text, 12, "hedging_precision", "Write a few sentences that make a careful claim about a topic.")
    if short:
        return short
    pt = _phrase_text(_norm(text).replace("100%", "100 percent").replace("100 percent", "hundred percent"))
    low = _norm(text).lower()
    hedge = [h for h in _HEDGES if re.search(r"(?<![\w'])" + re.escape(h) + r"(?![\w'])", low) and not (h == "about" and not re.search(r"\babout\s+\d", low))]
    over = [o for o in _OVERCLAIM if o.replace("%", "") in low and (o != "100%" or "100%" in low)]
    over = [o for o in over if re.search(r"(?<![\w'])" + re.escape(o.replace("%", "")) + r"(?![\w'])", low)]
    if hedge and not over:
        return Observation("hedging_precision", "met", hedge[:3])
    if hedge and over:
        return Observation("hedging_precision", "unsure", over[:1], f"You hedge some claims, but '{over[0]}' is absolute. Is it really true in every case? Consider qualifying it.")
    if over:
        return Observation("hedging_precision", "not_yet", over[:2], f"'{over[0]}' is an absolute claim that is hard to prove. Qualify it with a hedge such as 'often', 'tends to' or 'may'.")
    return Observation("hedging_precision", "not_yet", [], "Make your claim precise and careful: use hedging words (may, suggests, tends to, most, in many cases).")


_CITE_BAD = re.compile(r"\([^()]*\b(?:19|20)\d\d[a-z]?\)")


def check_citation_format(text):
    short = _few(text, 5, "citation_format", "Write a sentence that uses information from a source and cite it in brackets.")
    if short:
        return short
    t = _norm(text)
    m = _CITE_RE.search(t)
    if m:
        return Observation("citation_format", "met", [m.group(0)])
    bad = _CITE_BAD.search(t)
    if bad:
        return Observation("citation_format", "not_yet", [bad.group(0)], "Start an in-text citation with the author's surname, then the year: (Haddad, 2021).")
    return Observation("citation_format", "not_yet", [], "Add an in-text citation after the borrowed idea: the author's surname and the year in brackets, such as (Haddad, 2021).")


CHECKS.update({
    "sentence_combining": check_sentence_combining,
    "appositive": check_appositive,
    "participial_opening": check_participial_opening,
    "absolute_phrase": check_absolute_phrase,
    "parallel_structure": check_parallel_structure,
    "sentence_length_variety": check_sentence_length_variety,
    "precise_subordination": check_precise_subordination,
    "clean_sentences": check_clean_sentences,
    "topic_sentence": check_topic_sentence,
    "evidence_example": check_evidence_example,
    "elaboration": check_elaboration,
    "paragraph_conclusion": check_paragraph_conclusion,
    "transition_range": check_transition_range,
    "compare_contrast": check_compare_contrast,
    "cause_effect": check_cause_effect,
    "thesis_statement": check_thesis_statement,
    "introduction": check_introduction,
    "multi_paragraph": check_multi_paragraph,
    "transitions_between_paragraphs": check_paragraph_transitions,
    "essay_conclusion": check_essay_conclusion,
    "counterargument": check_counterargument,
    "quotation_attribution": check_quotation_attribution,
    "source_synthesis": check_source_synthesis,
    "text_analysis": check_text_analysis,
    "dialogue_craft": check_dialogue_craft,
    "inner_thoughts": check_inner_thoughts,
    "reflection": check_reflection,
    "concision": check_concision,
    "active_voice": check_active_voice,
    "nominalisation": check_nominalisation,
    "academic_tone": check_academic_tone,
    "anaphora": check_anaphora,
    "rhetorical_question": check_rhetorical_question,
    "rhetorical_appeals": check_rhetorical_appeals,
    "hedging_precision": check_hedging_precision,
    "citation_format": check_citation_format,
})
LABELS.update({
    "sentence_combining": "Combining sentences", "appositive": "Appositives", "participial_opening": "Participial openings",
    "absolute_phrase": "Absolute phrases", "parallel_structure": "Parallel structure", "sentence_length_variety": "Sentence length and rhythm",
    "precise_subordination": "Precise subordination", "clean_sentences": "Run-ons and fragments", "topic_sentence": "Topic sentence",
    "evidence_example": "Evidence and examples", "elaboration": "Evidence and explanation", "paragraph_conclusion": "Concluding sentence",
    "transition_range": "Range of transitions", "compare_contrast": "Comparing and contrasting", "cause_effect": "Cause and effect",
    "thesis_statement": "Thesis statement", "introduction": "Introduction", "multi_paragraph": "Essay paragraphs",
    "transitions_between_paragraphs": "Links between paragraphs", "essay_conclusion": "Essay conclusion", "counterargument": "Counterargument and rebuttal",
    "quotation_attribution": "Quotation and attribution", "source_synthesis": "Synthesising sources", "text_analysis": "Analysing a text",
    "dialogue_craft": "Dialogue", "inner_thoughts": "Point of view and thoughts", "reflection": "Reflection", "concision": "Concision",
    "active_voice": "Active voice", "nominalisation": "Strong verbs (nominalisations)", "academic_tone": "Formal academic tone",
    "anaphora": "Anaphora", "rhetorical_question": "Rhetorical questions", "rhetorical_appeals": "Ethos, pathos and logos",
    "hedging_precision": "Hedging and precision", "citation_format": "In-text citations",
})
PRAISE_EXTRA.update({
    "sentence_combining": "You joined several ideas into one well-built sentence (with '{ev}').",
    "appositive": "Your appositive ({ev}) renames the noun and adds information in few words.",
    "participial_opening": "Your participial phrase '{ev}' adds action and sets up the main clause.",
    "absolute_phrase": "Your absolute phrase '{ev}' adds a vivid detail without a new sentence.",
    "parallel_structure": "Your list is parallel ({ev}): every item has the same form.",
    "sentence_length_variety": "Your sentence lengths vary ({ev}), which gives the writing rhythm.",
    "precise_subordination": "You used a precise joining word ({ev}) to show how the ideas connect.",
    "clean_sentences": "Your long sentences are clean: no run-ons or fragments found.",
    "topic_sentence": "Your topic sentence ('{ev}') states the point and the paragraph develops it.",
    "evidence_example": "You backed up your point with specific evidence ({ev}).",
    "elaboration": "You gave evidence ({ev}) and explained what it shows.",
    "paragraph_conclusion": "Your closing sentence ties the paragraph back to its main idea.",
    "transition_range": "You used transitions that do different jobs ({ev}).",
    "compare_contrast": "You compared and contrasted the two things ({ev}).",
    "cause_effect": "Your signal words ({ev}) link causes to effects clearly.",
    "thesis_statement": "Your thesis makes a claim and gives a reason: '{ev}'.",
    "introduction": "Your introduction opens with a hook and ends with a thesis.",
    "multi_paragraph": "Your essay is organised into separate paragraphs ({ev}).",
    "transitions_between_paragraphs": "Your paragraphs are linked ({ev}).",
    "essay_conclusion": "Your conclusion returns to your thesis and extends it to a wider point.",
    "counterargument": "You answered the other side fairly ('{ev}') and then rebutted it.",
    "quotation_attribution": "You told the reader where the words came from ({ev}).",
    "source_synthesis": "You brought your sources together ({ev}) instead of listing them.",
    "text_analysis": "You quoted the text and explained what it shows ({ev}).",
    "dialogue_craft": "Your dialogue is punctuated correctly and mixes speech with action.",
    "inner_thoughts": "You let the reader inside the narrator's head ({ev}).",
    "reflection": "Your reflection links the experience to what you learned ({ev}).",
    "concision": "Your writing is concise: no wordy phrases found.",
    "active_voice": "Your sentences name the doer and keep the action strong.",
    "nominalisation": "Your verbs carry the action: no buried verbs found.",
    "academic_tone": "Your tone is formal and precise.",
    "anaphora": "Your repetition ({ev}) builds rhythm and emphasis.",
    "rhetorical_question": "Your rhetorical question ('{ev}') is answered, which makes it effective.",
    "rhetorical_appeals": "You used more than one kind of appeal ({ev}).",
    "hedging_precision": "Your careful wording ({ev}) makes the claim precise and defensible.",
    "citation_format": "Your in-text citation {ev} is in the right form.",
})
GOALS_EXTRA.update({
    "sentence_combining": "Goal: join short sentences into one longer sentence with a joining word.",
    "appositive": "Goal: rename a noun with a short phrase set off by commas.",
    "participial_opening": "Goal: open a sentence with an -ing or -ed phrase, then a comma.",
    "absolute_phrase": "Goal: add a noun plus -ing/-ed phrase, set off by commas.",
    "parallel_structure": "Goal: give every item in a list the same form.",
    "sentence_length_variety": "Goal: mix long, detailed sentences with a short one.",
    "precise_subordination": "Goal: choose a joining word (although, unless, since...) that fits the meaning, with a comma after an opening clause.",
    "clean_sentences": "Goal: no comma splices, run-ons or half-sentences.",
    "topic_sentence": "Goal: start with a topic sentence that states the main point.",
    "evidence_example": "Goal: support the point with a specific example, number or quotation.",
    "elaboration": "Goal: evidence, then 'This shows...' to explain it.",
    "paragraph_conclusion": "Goal: finish with a sentence that returns to the main idea.",
    "transition_range": "Goal: use transitions for addition, contrast, cause, example or sequence.",
    "compare_contrast": "Goal: show one similarity and one difference.",
    "cause_effect": "Goal: link causes to effects with signal words.",
    "thesis_statement": "Goal: one sentence with a claim and your reasons.",
    "introduction": "Goal: hook, background, thesis.",
    "multi_paragraph": "Goal: three or more paragraphs, each with at least two sentences.",
    "transitions_between_paragraphs": "Goal: open each new paragraph with a link to the one before.",
    "essay_conclusion": "Goal: restate the thesis in new words, then extend it.",
    "counterargument": "Goal: name an opposing view, then rebut it.",
    "quotation_attribution": "Goal: say who said or wrote the quotation or idea.",
    "source_synthesis": "Goal: show how two sources agree, differ or build on each other.",
    "text_analysis": "Goal: quote the text, then explain what the words suggest.",
    "dialogue_craft": "Goal: at least two lines of speech, punctuated correctly, with an action beat.",
    "inner_thoughts": "Goal: show what the narrator thinks, with at least two thought words.",
    "reflection": "Goal: describe an experience, then say what you learned from it.",
    "concision": "Goal: cut wordy phrases.",
    "active_voice": "Goal: name the doer first (active voice).",
    "nominalisation": "Goal: replace 'make a decision' type phrases with the verb.",
    "academic_tone": "Goal: no contractions, slang, exclamation marks or 'you'.",
    "anaphora": "Goal: repeat the opening words of three clauses or sentences.",
    "rhetorical_question": "Goal: one question that you answer straight away.",
    "rhetorical_appeals": "Goal: use two of ethos, pathos and logos.",
    "hedging_precision": "Goal: qualify the claim with hedges and avoid absolutes.",
    "citation_format": "Goal: an in-text citation such as (Haddad, 2021).",
})

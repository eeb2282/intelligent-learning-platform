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

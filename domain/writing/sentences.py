"""Sentence-by-sentence annotations, creative-writing strengths, dimension
tracking and revision comparison for the Writing Academy.

Charter §12 rules this module follows:
* deterministic, rule-based and offline: word lists and patterns only, no
  generative AI, no network;
* the child's text is never rewritten: annotations point at the child's own
  sentences (exact character offsets) and add a short note beside them;
* conservative: a pattern that is certain (a lower-case first letter, a missing
  end mark) is a "check"; a pattern that only *might* be a problem (run-on,
  comma splice, fragment) is a "notice"; style ideas are "try"; strengths are
  named with the exact words that earned them;
* dimensions are tracked separately as observed counts and met / not yet /
  unsure, never as a grade or a grade-level equivalence.
"""
import difflib
import re

from . import analyzer as A

# Straighten curly quotes 1:1 so character offsets stay valid for the original text.
_TRANS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "…": "."})


def _n(text):
    return (text or "").translate(_TRANS)


def _forms(words_):
    out = set()
    for w in words_.split():
        out |= A._inflect(w)
    return out


# --- word lists -------------------------------------------------------------

SENSES = {
    "sound": _forms("""roar rumble crash bang buzz hum creak crunch splash sizzle chirp echo hiss clatter rattle thud
        crackle squeak screech tinkle howl shriek boom patter whistle murmur honk beep clang slam jingle gurgle
        squelch purr growl bark snore thump knock tap whisper giggle wail sob""")
    | {"loud", "quiet", "silent", "silence", "thunder", "noisy", "noise", "rang", "creaking", "crunchy", "squeaky",
       "humming", "hummed", "buzzing", "drummed", "drumming", "thudded", "slammed", "snapped", "popped", "boomed",
       "rumbling", "sizzling", "crackling", "clattering", "patter", "pattering", "echoing", "deafening"},
    "smell": {"smell", "smelled", "smelt", "smells", "smelly", "scent", "stink", "stinky", "stank", "fragrant", "smoky",
              "perfume", "aroma", "stench", "whiff", "musty", "sniffed", "pong", "reek", "reeked"},
    "taste": {"sweet", "sour", "bitter", "salty", "spicy", "tasty", "delicious", "taste", "tasted", "juicy", "sugary",
              "minty", "tangy", "creamy", "zesty", "bland", "peppery", "chewy", "syrupy"},
    "touch": {"soft", "rough", "smooth", "sticky", "slimy", "fluffy", "prickly", "cold", "icy", "freezing", "warm", "hot",
              "burning", "damp", "wet", "sharp", "bumpy", "silky", "gritty", "furry", "fuzzy", "scratchy", "slippery",
              "itchy", "tickly", "chilly", "frosty", "soggy", "squishy", "greasy", "dry", "hard", "velvety", "spiky", "stung",
              "sting", "stinging", "scorching", "tingled", "tingling"},
    "sight": {"bright", "dark", "dim", "shiny", "glowing", "glittering", "sparkling", "gleaming", "flickering", "shadow",
              "shadows", "golden", "silver", "grey", "gray", "crimson", "scarlet", "blue", "green", "purple", "pale", "misty",
              "foggy", "glistening", "twinkling", "shimmering", "red", "yellow", "orange", "pink", "brown", "black", "white",
              "colourful", "colorful", "dazzling", "faded", "blurry", "gloomy", "sunlit", "moonlit", "spotted", "striped"}
    | _forms("glow flicker gleam glitter shimmer twinkle sparkle glint flash blaze glisten"),
}
SENSE_OF = {}
for _sense, _ws in SENSES.items():
    for _w in _ws:
        SENSE_OF.setdefault(_w, _sense)

PRECISE = _forms("""
dash race stroll wander crawl creep tiptoe sprint gallop hop skip roar bark howl growl chirp buzz hum rumble crash
bang tap knock splash sparkle glow flicker gleam glitter shimmer twinkle drift float soar zoom glide slide slip trip
tumble stumble grab snatch clutch grip squeeze hug nod shiver tremble melt pour spill whisper shout hammer trudge
scramble stomp march dart scurry scamper plod leap bolt charge hurtle rush hurry giggle chuckle sob wail mutter mumble
murmur yell scream shriek gasp sigh groan grin beam frown glare peer peek gaze stare glance squint sniff munch gobble
nibble gulp sip slurp crunch sizzle clatter rattle thud crackle drip trickle gush splatter swirl flutter dangle sway
wobble bounce tug yank fling toss hurl smash shatter clang bellow wriggle slither wade paddle perch pounce prowl lurk
sneak pound batter lash sting dive plunge swoop sparkle blaze glint flash zigzag skid screech whirl spin twirl stagger
limp hobble shuffle scuttle slump flop sprawl squelch slosh gurgle hiss snarl snap pluck scoop stuff cram jab poke
nudge shove clamber haul drag heave sniffle whimper cheer roar sob grumble shuffle sprinkle scatter""") | set("""
crept leapt leaped flung clung stung slid swung sprang strode shook swept spun burst dove sank bit gripped stuck
""".split())
WEAK_ALWAYS = {"went", "go", "goes", "got", "get", "gets"}  # noted whenever the focus is verbs/vocabulary
TOLD = A.TOLD_FEELINGS
_SHOWN_RE = re.compile(
    r"\b(clench(ed|es|ing)?|grip(ped|s|ping)?|clutch(ed|es|ing)?) (his|her|my|their|our|its|the) (fists?|hands?|teeth|jaw|bag|book|pencil|arm)"
    r"|\bheart (pounded|raced|thumped|hammered|sank|leapt|leaped|skipped|fluttered)"
    r"|\b(knees|legs|hands|voice|lip|lips) (were |was |kept )?(shook|trembled|wobbled|quivered|shaking|trembling)"
    r"|\b(bit|chewed|biting|chewing) (his|her|my|their) (lip|nails)"
    r"|\b(tapped|drummed|tapping|drumming) (his|her|my|their) (fingers|foot|feet|pencil)"
    r"|\b(slammed|stomped|stamped|stormed|sulked|shrugged|sighed|gasped|winced|blushed|flinched|grinned|beamed"
    r"|frowned|scowled|glared|sobbed|giggled|squealed|trembled|shivered|fidgeted|paced|pouted|cheered|wept)\b"
    r"|\btears? (rolled|ran|streamed|filled|welled|trickled)|\beyes (widened|sparkled|filled|narrowed|lit up)"
    r"|\b(jaw|mouth) dropped|\bcheeks (burned|burnt|went red|turned red|flushed)|\b(held|holding) (his|her|my|their) breath"
    r"|\bhid (his|her|my|their) face|\b(bounced|jumped) (up and down|on (his|her|my|their) toes)")
SPECIFIC_NOUNS = set("""
sparrow pigeon eagle owl falcon parrot hen rooster goat camel donkey lizard gecko beetle ant spider scorpion butterfly
moth bee wasp kitten puppy hamster rabbit tortoise turtle dolphin whale shark crab octopus jellyfish fox wolf hedgehog
squirrel deer giraffe zebra elephant lion tiger leopard monkey
falafel hummus mansaf maqluba knafeh kunafa zaatar za'atar pita pitta olive olives fig figs date dates pomegranate
apricot lemonade watermelon mango cucumber tomato sandwich pancake biscuit cupcake popcorn noodles soup
lantern kettle teapot backpack satchel umbrella scarf mittens wellies sandals trainers bicycle scooter skateboard
kite marble marbles notebook crayon crayons telescope compass flashlight torch blanket pillow quilt hammock
balcony rooftop courtyard staircase doorway hallway corridor attic cellar alley lane jetty pier lighthouse
playground swing slide orchard vineyard meadow valley canyon cliff cave desert dune oasis stream waterfall
lamppost windowsill fountain mosque minaret souq souk bazaar market stall
""".split())
EXTRA_VERBS = _forms("""
thank miss pray share let wear pack plant pick fix mix spend pay cost mean own belong agree allow carry cover cross
explain feed fill hit hurt join kiss lift matter mind offer order pass plan prepare promise protect raise reach remain
rest return save serve set shut sign solve spell study suppose talk travel trust use wait warn invite celebrate
collect count dance enjoy guess hate kick knit lend lock marry paint pull push rush scare smile sneeze stay tidy
touch try turn visit wake wash wave yawn bake boil chop decorate grow hang learn shine shop sit spin step swing
""") | {"thanks", "please", "let's", "spent", "paid", "meant", "lent", "hung", "swung", "sat", "shone", "wore", "hit",
        "hurt", "cost", "let", "set", "shut", "put", "read", "won", "lay", "lie", "lies"}
_AUX = {"am", "is", "are", "was", "were", "be", "been", "being", "has", "have", "had", "do", "does", "did", "can", "could",
        "will", "would", "shall", "should", "may", "might", "must"}
_DETS = {"the", "a", "an", "my", "your", "his", "her", "its", "our", "their", "this", "that", "these", "those", "some",
         "many", "two", "three", "four", "five", "few", "several", "all", "both", "every", "each", "no", "of", "lots"}
_SUBJ = {"i", "he", "she", "it", "we", "they", "you", "there"}
_SUB_FRAG = {"because", "although", "though", "unless", "whenever", "if", "when", "while", "since"}
_OPENERS = {"after", "before", "when", "while", "as", "because", "although", "though", "if", "since", "until", "once",
            "under", "behind", "beside", "inside", "outside", "across", "through", "over", "above", "below", "between",
            "around", "during", "at", "in", "on", "from", "near", "with", "without", "beyond", "suddenly", "later",
            "soon", "meanwhile", "eventually", "finally", "then", "next", "first", "luckily", "unfortunately", "every",
            "one", "last", "early", "that", "far", "deep", "high", "all", "minutes", "seconds", "hours", "moments"}
_ABBR = {"mr", "mrs", "ms", "dr", "st", "mt", "prof", "vs", "e.g", "i.e"}
_LINKS = tuple(sorted(set(A.TRANSITIONS) | set(A.SEQUENCE_WORDS) | {"all of a sudden", "just then", "the next day",
                                                                    "that night", "in the end", "at last"},
                      key=len, reverse=True))
_NOT_NAMES = {"salt", "wadi", "may", "mark", "rose", "grace", "will", "eid"}

_NOT_SPECIFIC = {"mum", "mom", "dad", "mummy", "daddy", "mama", "baba", "grandma", "grandpa", "granny", "teacher", "god",
                 "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
CERTAIN = {"missing_capital", "small_i", "lower_name", "missing_end"}
POSSIBLE = {"fragment", "sub_fragment", "run_on", "comma_splice", "speech_punct"}
PROBLEMS = CERTAIN | POSSIBLE
SUGGESTIONS = {"common_verb", "said_often", "repeated_starter", "told_feeling"}

# Which annotation codes belong to which lesson check (for "focus" highlighting).
FOCUS_CODES = {
    "capital_start": {"missing_capital", "small_i"}, "capital_names_I": {"small_i", "lower_name", "missing_capital"},
    "end_punctuation": {"missing_end"}, "question_mark": {"missing_end"}, "exclamation": {"missing_end"},
    "complete_sentence": {"fragment", "sub_fragment"}, "sentence_boundaries": {"run_on", "comma_splice"},
    "combined_sentence": {"run_on", "comma_splice", "joined"}, "conjunction_range": {"sub_fragment", "joined"},
    "and_join": {"joined"}, "precise_verbs": {"common_verb", "said_often", "precise_verb"},
    "sensory_detail": {"sensory"}, "adjectives": {"sensory", "specific_noun"}, "simile": {"figurative"},
    "figurative": {"figurative"}, "show_not_tell": {"told_feeling", "shown_feeling"},
    "varied_openings": {"repeated_starter", "strong_opening"}, "speech_marks": {"speech_punct", "dialogue"},
    "detail_where_when": {"where_when"}, "prepositional_phrases": {"where_when"}, "adverbs": {"strong_opening"},
    "homophones": set(), "story_structure": {"strong_opening"}, "transitions": {"strong_opening"},
}

STRENGTH_WHY = {
    "precise_verb": "Precise verbs show exactly how something happens.",
    "sensory": "Sense details let the reader hear, smell, feel or see the scene.",
    "figurative": "A comparison makes a picture in the reader's mind.",
    "dialogue": "Speech brings characters to life.",
    "specific_noun": "Exact names and nouns make the picture sharp.",
    "shown_feeling": "An action shows the feeling, so the reader works it out.",
    "strong_opening": "Starting with when/where/how changes the rhythm.",
    "where_when": "Saying where or when helps the reader picture it.",
    "joined": "A joining word shows how two ideas connect.",
}


# --- splitting ----------------------------------------------------------------

_END_RE = re.compile(r"[.!?]+[\"')\]]*")


def _is_boundary(t, start, i, j):
    seg = t[start:i]
    mark = t[i:j]
    if mark.startswith(".") and not mark.startswith(".."):
        prev = re.search(r"([A-Za-z.]+)$", seg)
        if prev and prev.group(1).lower().rstrip(".") in _ABBR:
            return False
        if re.fullmatch(r"\s*\d{1,2}", seg):  # numbered list marker "1."
            return False
    k = j
    while k < len(t) and t[k] in " \t":
        k += 1
    if k >= len(t) or t[k] == "\n":
        return True
    nxt = t[k]
    if nxt.islower() and ('"' in mark or "'" in mark or mark.startswith("..")):
        return False  # dialogue tag ("Help!" she cried) or a trailing ellipsis
    if seg.count('"') % 2 == 1 and '"' not in mark:
        line_end = t.find("\n", j)
        close = t.find('"', j)
        if close != -1 and (line_end == -1 or close < line_end):
            return False  # still inside an open quotation
    return True


def split(text):
    """Split into sentence segments with exact offsets into the original text."""
    t = _n(text)
    segs, start, i, n = [], 0, 0, len(t)

    def push(a, b, by):
        while a < b and t[a].isspace():
            a += 1
        while b > a and t[b - 1].isspace():
            b -= 1
        if a < b:
            segs.append({"start": a, "end": b, "text": text[a:b], "norm": t[a:b], "by": by})

    while i < n:
        c = t[i]
        if c == "\n":
            push(start, i, "line")
            start = i = i + 1
            continue
        if c in ".!?":
            j = _END_RE.match(t, i).end()
            if (j >= n or t[j].isspace()) and _is_boundary(t, start, i, j):
                push(start, j, "mark")
                start = j
            i = j
            continue
        i += 1
    push(start, n, "end")
    return segs


# --- helpers ------------------------------------------------------------------

def _words(s):
    return A.words(s)


def _verb_candidates(ws):
    out = []
    lead = next((w for w in ws if w not in A._STEP_SKIP), None)
    if lead in A.IMPERATIVES:  # instructions: "Then press the seeds ...", "Finally, water the pot."
        out.append(lead)
    for k, w in enumerate(ws):
        prev = ws[k - 1] if k else ""
        if w in A.VERBS or w in _AUX or w in PRECISE or w in EXTRA_VERBS or w in A.PAST_IRREGULAR:
            out.append(w)
        elif "'" in w and w.rsplit("'", 1)[-1] in ("s", "re", "m", "ve", "ll", "d", "t"):
            out.append(w)
        elif len(w) >= 4 and w.endswith("ed"):
            out.append(w)
        elif (k > 0 and len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is", "ous"))
              and prev not in _DETS and prev not in A.ADJECTIVES):
            out.append(w)
    return out


def _verb_groups(ws):
    """Count separate verb groups: 'was raining' or 'could not go' is one group."""
    cands = set(_verb_candidates(ws))
    groups, inside = 0, False
    for w in ws:
        if w in cands or (inside and (w.endswith("ing") or w in ("not", "never", "also", "just", "really"))):
            if not inside:
                groups += 1
            inside = True
        else:
            inside = False
    return groups


def _speech_free(s):
    return re.sub(r'"[^"]*"', " ", s)


def _similes(s_low):
    out = []
    for m in re.finditer(r"\b([a-z']+) like (a|an|the|my|his|her|their|our|two|some|[a-z]+s)\b( [a-z]+){0,2}", s_low):
        prev, det = m.group(1), m.group(2)
        if prev in {"i", "you", "we", "they", "would", "really", "also", "don't", "didn't", "do", "does", "did", "to",
                    "not", "should", "will", "might", "could", "people", "kids", "children", "who", "i'd", "we'd",
                    "they'd", "you'd", "still", "always", "never", "doesn't", "dont"}:
            continue
        if det in ("a", "an") or prev.endswith("ed") or prev in A.PAST_IRREGULAR or prev in PRECISE or prev in {
                "looks", "look", "sounds", "sound", "feels", "smells", "tastes", "shone", "hung", "just", "moved", "felt"}:
            out.append(m.group(0).strip())
    out += [m.group(0) for m in re.finditer(r"\bas [a-z]+ as (a|an|the|my|his|her)? ?[a-z]+", s_low)]
    return out


def _figurative(s_low):
    found = [f"simile: {x}" for x in _similes(s_low)]
    m = A._METAPHOR_RE.search(s_low)
    if m and not re.search(r"\b(like|as)\s+" + re.escape(m.group(0)), s_low):
        found.append(f"metaphor: {m.group(0)}")
    p = A._PERSON_RE.search(s_low)
    if p:
        found.append(f"personification: {p.group(0)}")
    return found


def _line_kind(seg, idx, segs):
    s = seg["norm"].strip()
    ws = _words(s)
    low = s.lower()
    if re.match(r"^(\d{1,2}[.):]|[-*•])\s+", s):
        return "list"
    if s.endswith((".", "!", "?", '."', '!"', '?"', ".'", "!'", "?'")):
        return "sentence"
    if re.match(r"^(dear|hello|hi|hey|to|assalamu|as salamu|salam)\b", low) and len(ws) <= 5:
        return "greeting"
    if len(ws) <= 5 and (s.endswith(",") or any(low.startswith(c) for c in A.LETTER_CLOSINGS)):
        return "signoff"
    if seg["by"] == "end" and len(ws) <= 3 and idx > 0 and segs[idx - 1].get("kind") == "signoff":
        return "name"
    if seg["by"] == "line" and len(ws) <= 6 and (not _verb_candidates(ws) or (idx == 0 and all(w[:1].isupper() for w in s.split()))):
        return "heading"
    return "sentence"


def _note(tone, code, text, evidence=()):
    return {"tone": tone, "code": code, "text": text, "evidence": list(evidence)}


# --- per-sentence analysis ----------------------------------------------------

def _analyse_sentence(seg, prev_first, said_often):
    s = seg["norm"]
    kind = seg["kind"]
    body = re.sub(r"^\s*(\d{1,2}[.):]|[-*•])\s+", "", s) if kind == "list" else s
    ws = _words(body)
    low = body.lower()
    notes = []
    has_quote = '"' in body
    outside = _speech_free(body)
    ow = _words(outside)
    is_q = body.rstrip().rstrip("\"')").endswith("?")
    is_ex = body.rstrip().rstrip("\"')").endswith("!")

    # ---- certain checks
    first = next((c for c in body if c.isalpha()), "")
    if first and first.islower() and kind in ("sentence", "list", "heading", "greeting"):
        notes.append(_note("fix", "missing_capital", "Check: a sentence starts with a capital letter.", [ws[0] if ws else first]))
    if re.search(r"(?<![A-Za-z'])i(?=$|[^A-Za-z])", body):
        notes.append(_note("fix", "small_i", "Check: the word 'I' is always a capital letter.", ["i"]))
    names = [w for w in re.findall(r"[A-Za-z']+", body) if w.islower() and w in A.PROPER_WORDS and w not in _NOT_NAMES]
    if names:
        notes.append(_note("fix", "lower_name", f"Check: names of people, places and days need a capital ('{names[0].capitalize()}').", names[:1]))
    if kind == "sentence" and len(ws) >= 2 and not body.rstrip().endswith((".", "!", "?", '."', '!"', '?"', ".'", "!'", "?'")):
        notes.append(_note("fix", "missing_end", "Check: end the sentence with . ! or ?", [ws[-1]]))

    # ---- possible problems ("notice")
    verbs = _verb_candidates(ws)
    n_groups = _verb_groups(ws)
    if kind == "sentence" and not has_quote and not is_q:
        if ws and ws[0] in _SUB_FRAG and "," not in body and len(ws) <= 9:
            vi = next((k for k, w in enumerate(ws) if w in verbs), None)
            main = n_groups >= 2 or (vi is not None and any(w in _SUBJ for w in ws[vi + 1:]))
            if not main:
                notes.append(_note("notice", "sub_fragment",
                                   f"Notice: this starts with '{ws[0]}', so it may need a second part that says what happened.",
                                   ws[:1]))
        elif len(ws) >= 3 and not verbs and not is_ex:
            notes.append(_note("notice", "fragment",
                               "Notice: I couldn't find what happens here. Does it say who AND what they do?", ws[:3]))
    if kind in ("sentence", "list"):
        ands = ow.count("and")
        if len(ow) > 30 and "," not in outside and not (set(ow) & A.CONJUNCTIONS):
            notes.append(_note("notice", "run_on", "Notice: this is a very long sentence. Could it be two?", [f"{len(ow)} words"]))
        elif ands >= 3 and outside.count(",") < 2:
            notes.append(_note("notice", "run_on", f"Notice: {ands} 'and's in one sentence. Could you end one idea and start a new sentence?", ["and"] * ands))
        elif ow.count("then") >= 2 and "," not in outside:
            notes.append(_note("notice", "run_on", "Notice: 'then ... then' in one sentence. A full stop could split it.", ["then"]))
        else:
            splice = _comma_splice(outside)
            if splice:
                notes.append(_note("notice", "comma_splice",
                                   "Notice: this might be two sentences joined only by a comma. A full stop, or a joining word (and, so, because), would make the link clear.",
                                   [splice]))
    if has_quote and body.count('"') % 2 == 0:
        for m in re.finditer(r'"([^"]+)"', body):
            inner = m.group(1).rstrip()
            after = body[m.end():m.end() + 1]
            near = set(_words(body[max(0, m.start() - 25):m.start()])[-3:]) | set(_words(body[m.end():m.end() + 25])[:3])
            if not inner.endswith((",", ".", "!", "?")) and ((after and after in ",.!?") or (near & A.REPORTING_VERBS)):
                notes.append(_note("notice", "speech_punct",
                                   "Notice: the comma, full stop, ! or ? usually goes inside the speech marks, before they close.",
                                   [m.group(0)[:30]]))
                break

    # ---- style ideas ("try")
    weak = [w for w in ow if w in WEAK_ALWAYS]
    if said_often:
        weak += [w for w in ow if w == "said"]
    if weak:
        notes.append(_note("try", "common_verb" if weak[0] != "said" else "said_often",
                           f"Idea: '{weak[0]}' is a very common verb. Is there a verb that shows exactly how?", weak[:1]))
    firstw = ws[0] if ws else ""
    if kind == "sentence" and firstw and prev_first == firstw:
        notes.append(_note("try", "repeated_starter",
                           f"Idea: this starts with '{body.split()[0].strip(chr(34))}' like the sentence before. Could it start differently?",
                           [firstw]))
    told = [w for w in ow if w in TOLD]
    if told and re.search(r"\b(was|were|is|am|are|felt|feel|feels|looked|seemed|got)\s+(so\s+|very\s+|really\s+)?" + told[0], low):
        notes.append(_note("try", "told_feeling",
                           f"Idea: you named the feeling ('{told[0]}'). An action could show it too.", told[:1]))

    # ---- strengths
    strengths = []
    precise = list(dict.fromkeys(w for w in ws if w in PRECISE))
    if precise:
        strengths.append(_note("strength", "precise_verb", f"Precise verb: {', '.join(precise[:2])}", precise[:2]))
    senses = {}
    for w in ws:
        if w in SENSE_OF:
            senses.setdefault(SENSE_OF[w], [])
            if w not in senses[SENSE_OF[w]]:
                senses[SENSE_OF[w]].append(w)
    if senses:
        txt = "; ".join(f"{k}: {', '.join(v[:2])}" for k, v in senses.items())
        strengths.append(_note("strength", "sensory", f"Sense detail ({txt})", [w for v in senses.values() for w in v]))
    fig = _figurative(low)
    if fig:
        strengths.append(_note("strength", "figurative", f"Figurative language ({fig[0]})", fig[:2]))
    if has_quote and body.count('"') % 2 == 0 and re.search(r'"[^"]*[,.!?]"', body) and not any(x["code"] == "speech_punct" for x in notes):
        strengths.append(_note("strength", "dialogue", "Dialogue, punctuated inside the speech marks", [re.search(r'"[^"]*"', body).group(0)[:30]]))
    shown = _SHOWN_RE.search(low)
    if shown:
        strengths.append(_note("strength", "shown_feeling", f"Feeling shown through action ('{shown.group(0)}')", [shown.group(0)]))
    toks = re.findall(r"\"?[A-Za-z']+", body)
    specific = []
    if kind in ("sentence", "list"):
        specific = [tok.lstrip('"') for k, tok in enumerate(toks) if k > 0 and tok[:1].isupper() and tok not in ("I",)
                    and not tok.startswith("I'") and tok.lower() not in _NOT_SPECIFIC]
        specific += [w for w in ws if w in SPECIFIC_NOUNS]
    specific = list(dict.fromkeys(specific))
    if specific:
        strengths.append(_note("strength", "specific_noun", f"Specific noun: {', '.join(specific[:2])}", specific[:2]))
    opening = re.match(r"^\W*([A-Za-z]+)(?:\W+[A-Za-z']+){0,6}?,", body)
    if kind == "sentence" and opening and (opening.group(1).lower() in _OPENERS or opening.group(1).lower().endswith(("ly", "ing"))):
        strengths.append(_note("strength", "strong_opening", f"Interesting opening: '{opening.group(0).strip()}'", [opening.group(0).strip()]))
    elif kind == "sentence" and firstw.endswith("ly") and len(firstw) > 4 and firstw not in A._LY_NOT_ADVERB:
        strengths.append(_note("strength", "strong_opening", f"Interesting opening: '{body.split()[0]}'", [firstw]))
    pp = A._PREP_RE.search(low)
    if pp:
        strengths.append(_note("strength", "where_when", f"Where/when detail: '{pp.group(0)}'", [pp.group(0)]))
    joined = [w for w in ow if w in A.CONJUNCTIONS - {"and"}]
    if joined and n_groups >= 2 and not any(x["code"] == "sub_fragment" for x in notes):
        strengths.append(_note("strength", "joined", f"Joined ideas with '{joined[0]}'", joined[:1]))

    return notes, strengths, {"words": len(ws), "first": firstw, "verbs": verbs, "senses": senses, "precise": precise,
                              "figurative": fig, "shown": [shown.group(0)] if shown else [], "specific": specific,
                              "told": told, "was": sum(1 for w in ow if w in ("was", "were")),
                              "said": ow.count("said"), "weak": [w for w in ow if w in WEAK_ALWAYS or (said_often and w == "said")]}


def _comma_splice(outside):
    """', it was ...' after a clause that already has its own verb: a possible comma splice."""
    for m in re.finditer(r",\s+(then\s+)?(i|he|she|it|we|they|there)\s+([a-z']+)", outside.lower()):
        left = outside[:m.start()]
        lw = _words(left)
        verb = m.group(3)
        if not lw or lw[0] in A.CONJUNCTIONS | _SUB_FRAG | {"as", "after", "before", "once", "yes", "no", "oh", "well", "so"}:
            continue
        if verb in A.REPORTING_VERBS or verb in {"think", "thought", "know", "knew", "guess", "said", "says"}:
            continue
        if not (verb in A.VERBS or verb in _AUX or verb in PRECISE or verb.endswith("ed") or "'" in verb):
            continue
        if not _verb_candidates(lw):
            continue
        rest = outside[m.end():].lower()
        if outside.count(",") >= 2 and re.search(r",\s*(and|or)\b", rest):
            continue  # a deliberate list of clauses ending in ", and ..."
        return (lw[-1] if lw else "") + ", " + (m.group(1) or "") + m.group(2) + " " + verb
    return None


def annotate(text, focus=()):
    """Return {"sentences": [...], "text_notes": [...], "profile": {...}} for the child's text."""
    text = text or ""
    segs = split(text)
    for k, seg in enumerate(segs):
        seg["kind"] = _line_kind(seg, k, segs)
    focus_codes = set()
    for c in focus:
        focus_codes |= FOCUS_CODES.get(c, set())
    said_total = sum(_words(_speech_free(s["norm"])).count("said") for s in segs)
    out, prof = [], {"lengths": [], "firsts": [], "problems": {}, "suggestions": {}, "senses": {}, "precise": [],
                     "weak": [], "figurative": [], "dialogue": 0, "specific": [], "shown": [], "told": [],
                     "openings": [], "was": 0, "joined": 0, "where_when": 0}
    prev_first = None
    for k, seg in enumerate(segs):
        notes, strengths, info = _analyse_sentence(seg, prev_first, said_total >= 2)
        if seg["kind"] in ("sentence", "list"):
            prof["lengths"].append(info["words"])
        if seg["kind"] == "sentence":
            prev_first = info["first"] or None
            prof["firsts"].append(info["first"])
        for x in notes:
            bucket = "problems" if x["code"] in PROBLEMS else "suggestions"
            prof[bucket][x["code"]] = prof[bucket].get(x["code"], 0) + 1
        for sense, ws in info["senses"].items():
            prof["senses"].setdefault(sense, [])
            prof["senses"][sense] += [w for w in ws if w not in prof["senses"][sense]]
        prof["precise"] += [w for w in info["precise"] if w not in prof["precise"]]
        prof["weak"] += info["weak"]
        prof["figurative"] += info["figurative"]
        prof["specific"] += [w for w in info["specific"] if w not in prof["specific"]]
        prof["shown"] += info["shown"]
        prof["told"] += info["told"]
        prof["was"] += info["was"]
        for st in strengths:
            if st["code"] == "dialogue":
                prof["dialogue"] += 1
            elif st["code"] == "strong_opening":
                prof["openings"] += st["evidence"]
            elif st["code"] == "joined":
                prof["joined"] += 1
            elif st["code"] == "where_when":
                prof["where_when"] += 1
        # Show: every certain/possible problem; style ideas only when they belong to today's focus.
        shown_notes = [dict(x, focus=x["code"] in focus_codes) for x in notes
                       if x["code"] in PROBLEMS or x["code"] in focus_codes]
        shown_notes.sort(key=lambda x: (not x["focus"], x["tone"] != "fix"))
        strengths.sort(key=lambda x: x["code"] not in focus_codes)
        shown_strengths = [dict(x, focus=x["code"] in focus_codes) for x in strengths[:2]]
        mark = "notice" if any(x["tone"] in ("fix", "notice") for x in shown_notes) else ("strength" if shown_strengths else "plain")
        out.append({"n": k + 1, "text": seg["text"], "start": seg["start"], "end": seg["end"], "kind": seg["kind"],
                    "words": info["words"], "notes": shown_notes[:3], "strengths": shown_strengths, "mark": mark,
                    "all_codes": sorted({x["code"] for x in notes} | {x["code"] for x in strengths})})
    prof["n"] = len(prof["lengths"])
    prof["words"] = len(_words(text))
    prof["paragraphs"] = len(A.paragraphs(text))
    t = " " + " ".join(_words(_n(text))) + " "
    prof["links"] = [lk for lk in _LINKS if f" {lk} " in t][:4]
    return {"sentences": out, "text_notes": _text_notes(prof, focus_codes), "profile": prof}


def _text_notes(prof, focus_codes):
    notes = []
    lens = prof["lengths"]
    if len(lens) >= 3:
        if max(lens) - min(lens) >= 6 and min(lens) <= 7:
            notes.append(_note("strength", "length_variety",
                               f"Your sentences mix short and long ({min(lens)} to {max(lens)} words), which gives your writing rhythm."))
        elif len(lens) >= 4 and max(lens) - min(lens) <= 2:
            notes.append(_note("try", "length_same",
                               f"Your sentences are all about the same length ({min(lens)}-{max(lens)} words). A very short sentence can add punch."))
    if prof["n"] >= 3 and prof["was"] >= 3 and prof["was"] * 2 >= prof["n"] * 1.2:
        notes.append(_note("try", "was_often",
                           f"'was/were' appears {prof['was']} times. Could one of them become an action verb?"))
    return notes


# --- creative strengths -------------------------------------------------------

def strengths(prof):
    """Named creative-writing strengths with the exact evidence words."""
    out = []
    if prof["senses"]:
        detail = " · ".join(f"{k}: {', '.join(v[:3])}" for k, v in prof["senses"].items())
        out.append({"code": "sensory", "label": "Sensory words", "detail": detail, "why": STRENGTH_WHY["sensory"]})
    if prof["precise"]:
        out.append({"code": "precise_verb", "label": "Precise verbs", "detail": ", ".join(prof["precise"][:4]), "why": STRENGTH_WHY["precise_verb"]})
    if prof["figurative"]:
        out.append({"code": "figurative", "label": "Figurative language", "detail": "; ".join(prof["figurative"][:2]), "why": STRENGTH_WHY["figurative"]})
    if prof["dialogue"]:
        out.append({"code": "dialogue", "label": "Dialogue", "detail": f"{prof['dialogue']} sentence{'s' if prof['dialogue'] > 1 else ''} with speech", "why": STRENGTH_WHY["dialogue"]})
    if prof["shown"]:
        out.append({"code": "shown_feeling", "label": "Feeling shown through action", "detail": "; ".join(prof["shown"][:2]), "why": STRENGTH_WHY["shown_feeling"]})
    firsts = [f for f in prof["firsts"] if f]
    if len(firsts) >= 3 and len(set(firsts)) == len(firsts):
        out.append({"code": "varied_openings", "label": "Varied openings", "detail": ", ".join(firsts[:4]), "why": "Different first words keep the reader interested."})
    elif prof["openings"]:
        out.append({"code": "strong_opening", "label": "Interesting opening", "detail": prof["openings"][0], "why": STRENGTH_WHY["strong_opening"]})
    if prof["specific"]:
        out.append({"code": "specific_noun", "label": "Specific nouns", "detail": ", ".join(prof["specific"][:4]), "why": STRENGTH_WHY["specific_noun"]})
    return out


# --- dimension tracking -------------------------------------------------------

DIMENSIONS = (("grammar", "Grammar & punctuation"), ("vocabulary", "Vocabulary"), ("variety", "Sentence variety"),
              ("imagery", "Imagery"), ("organisation", "Organisation"))


def track(prof):
    """Five separate dimensions as observed counts plus met / not_yet / unsure. Never a grade."""
    p, s = prof["problems"], prof["suggestions"]
    n = prof["n"]
    certain = sum(p.get(c, 0) for c in CERTAIN)
    possible = sum(p.get(c, 0) for c in POSSIBLE)
    ev = [f"{n} sentence{'s' if n != 1 else ''}"]
    if n:
        ev.append(f"capital starts {n - p.get('missing_capital', 0)}/{n}")
        ev.append(f"end marks {n - p.get('missing_end', 0)}/{n}")
    for c, label in (("small_i", "lower-case 'i'"), ("lower_name", "lower-case name"), ("run_on", "possible run-on"),
                     ("comma_splice", "possible comma splice"), ("fragment", "possible fragment"),
                     ("sub_fragment", "possible fragment"), ("speech_punct", "speech punctuation to check")):
        if p.get(c):
            ev.append(f"{p[c]} {label}")
    grammar = {"status": "unsure" if not n else ("not_yet" if certain else ("unsure" if possible else "met")), "evidence": ev}

    precise, weak = prof["precise"], prof["weak"]
    vev = [f"{len(precise)} precise verb{'s' if len(precise) != 1 else ''}" + (f" ({', '.join(precise[:3])})" if precise else "")]
    if weak:
        vev.append(f"{len(weak)} very common verb{'s' if len(weak) != 1 else ''} ({', '.join(dict.fromkeys(weak))})")
    if prof["specific"]:
        vev.append(f"{len(prof['specific'])} specific noun{'s' if len(prof['specific']) != 1 else ''}")
    vstat = "met" if precise and len(weak) <= len(precise) else ("not_yet" if weak and not precise else "unsure")
    vocabulary = {"status": vstat, "evidence": vev}

    lens = prof["lengths"]
    if n < 3:
        variety = {"status": "unsure", "evidence": [f"only {n} sentence{'s' if n != 1 else ''}: not enough to judge"]}
    else:
        firsts = [f for f in prof["firsts"] if f]
        rep = s.get("repeated_starter", 0)
        rng = max(lens) - min(lens)
        vev = [f"{len(set(firsts))} different openings in {n} sentences", f"lengths {min(lens)}-{max(lens)} words"]
        if prof["openings"]:
            vev.append(f"{len(prof['openings'])} interesting opening{'s' if len(prof['openings']) > 1 else ''}")
        if rep:
            vev.append(f"{rep} repeated start{'s' if rep > 1 else ''}")
        vstat = "met" if not rep and (rng >= 5 or prof["openings"]) else ("not_yet" if rep or (n >= 4 and rng <= 2) else "unsure")
        variety = {"status": vstat, "evidence": vev}

    sense_n = sum(len(v) for v in prof["senses"].values())
    iev = [f"{sense_n} sense word{'s' if sense_n != 1 else ''}" + (f" ({', '.join(prof['senses'])})" if prof["senses"] else "")]
    if prof["figurative"]:
        iev.append(f"{len(prof['figurative'])} figurative phrase{'s' if len(prof['figurative']) > 1 else ''}")
    if prof["shown"]:
        iev.append("feeling shown through action")
    istat = "met" if sense_n >= 2 or prof["figurative"] or (sense_n and prof["shown"]) else (
        "not_yet" if not sense_n and prof["words"] >= 8 else "unsure")
    imagery = {"status": istat, "evidence": iev}

    if n < 3:
        organisation = {"status": "unsure", "evidence": [f"only {n} sentence{'s' if n != 1 else ''}: not assessed"]}
    else:
        links = prof["links"]
        oev = [f"{len(links)} linking word{'s' if len(links) != 1 else ''}" + (f" ({', '.join(links[:3])})" if links else ""),
               f"{prof['paragraphs']} paragraph{'s' if prof['paragraphs'] != 1 else ''}"]
        ostat = "met" if links or prof["paragraphs"] >= 2 else ("not_yet" if n >= 4 else "unsure")
        organisation = {"status": ostat, "evidence": oev}
    vals = {"grammar": grammar, "vocabulary": vocabulary, "variety": variety, "imagery": imagery, "organisation": organisation}
    return {k: dict(vals[k], label=label) for k, label in DIMENSIONS}


# --- revision comparison ------------------------------------------------------

def _verb_swaps(old_text, new_text):
    a, b = _words(_n(old_text)), _words(_n(new_text))
    swaps = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "replace":
            continue
        old = [w for w in a[i1:i2] if w in WEAK_ALWAYS or w in ("said", "was", "were", "looked", "moved", "made", "did")]
        new = [w for w in b[j1:j2] if w in PRECISE or (w in A.VERBS and w not in A.WEAK_VERBS) or (w.endswith("ed") and len(w) > 4)]
        if old and new:
            swaps.append(f"verb '{old[0]}' → '{new[0]}'")
    return swaps


def compare(old_text, new_text, old_focus_met=None, new_focus_met=None):
    """What changed between two drafts, per dimension, told honestly."""
    if _n(old_text).strip() == _n(new_text).strip():
        return [{"dimension": "Overall", "kind": "same",
                 "change": "This draft is the same as the one before. Change one thing, then check again."}]
    a, b = annotate(old_text)["profile"], annotate(new_text)["profile"]
    rows = []

    def add(dim, kind, change):
        rows.append({"dimension": dim, "kind": kind, "change": change})

    if old_focus_met is False and new_focus_met:
        add("Today's goal", "better", "not yet → met. Well done!")
    elif old_focus_met and new_focus_met is False:
        add("Today's goal", "check", "met before, not yet now. Look at the next step again.")

    old_s = {w for v in a["senses"].values() for w in v}
    new_by = {w: k for k, v in b["senses"].items() for w in v}
    gained = [w for w in new_by if w not in old_s]
    lost = [w for w in old_s if w not in new_by]
    if gained:
        add("Imagery", "better", f"+{len(gained)} sense detail{'s' if len(gained) > 1 else ''} (" +
            "; ".join(f"{new_by[w]}: {w}" for w in gained[:3]) + ")")
    fg = len(b["figurative"]) - len(a["figurative"])
    if fg > 0:
        add("Imagery", "better", f"+{fg} figurative phrase{'s' if fg > 1 else ''} ({b['figurative'][-1]})")
    if len(b["shown"]) > len(a["shown"]):
        add("Imagery", "better", f"feeling now shown through action ('{b['shown'][-1]}')")
    if lost and not gained:
        add("Imagery", "same", f"'{lost[0]}' is no longer there. That's fine if you meant to change it.")

    swaps = _verb_swaps(old_text, new_text)
    for sw in swaps[:3]:
        add("Vocabulary", "better", sw)
    new_precise = [w for w in b["precise"] if w not in a["precise"]]
    if new_precise and not swaps:
        add("Vocabulary", "better", f"+{len(new_precise)} precise verb{'s' if len(new_precise) > 1 else ''} ({', '.join(new_precise[:3])})")
    new_specific = [w for w in b["specific"] if w not in a["specific"]]
    if new_specific:
        add("Vocabulary", "better", f"+{len(new_specific)} specific noun{'s' if len(new_specific) > 1 else ''} ({', '.join(new_specific[:3])})")

    labels = {"missing_capital": "missing capital", "small_i": "lower-case 'i'", "lower_name": "lower-case name",
              "missing_end": "missing end mark", "run_on": "possible run-on", "comma_splice": "possible comma splice",
              "fragment": "possible fragment", "sub_fragment": "possible fragment", "speech_punct": "speech punctuation"}
    for code, label in labels.items():
        before, after = a["problems"].get(code, 0), b["problems"].get(code, 0)
        if after < before:
            add("Grammar & punctuation", "better", f"fixed: {label}" + (f" ({before - after})" if before - after > 1 else ""))
        elif after > before:
            add("Grammar & punctuation", "check", f"new to check: {label}")

    ra, rb = a["suggestions"].get("repeated_starter", 0), b["suggestions"].get("repeated_starter", 0)
    if rb < ra:
        add("Sentence variety", "better", f"{ra - rb} fewer repeated opening{'s' if ra - rb > 1 else ''}")
    if len(b["openings"]) > len(a["openings"]):
        add("Sentence variety", "better", f"new opening: '{b['openings'][-1]}'")
    if b["n"] != a["n"] and a["n"] and b["n"]:
        add("Sentence variety", "same", f"{a['n']} → {b['n']} sentences")

    new_links = [lk for lk in b["links"] if lk not in a["links"]]
    if new_links:
        add("Organisation", "better", f"+{len(new_links)} linking word{'s' if len(new_links) > 1 else ''} ({', '.join(new_links[:3])})")
    if b["paragraphs"] > a["paragraphs"]:
        add("Organisation", "better", f"{a['paragraphs']} → {b['paragraphs']} paragraphs")

    if not any(r["kind"] in ("better", "check") for r in rows):
        add("Overall", "same", "I couldn't find a change in these areas yet. That's OK: try the one next step below.")
    return rows


# --- techniques for the one next step ------------------------------------------
# Original illustrative examples (not authentic student samples, no grade claim).
# Each technique has several examples on different topics; the first one whose
# topic words do not appear in the child's text or prompt is shown, so the child
# learns the move without being able to copy a sentence.

def _ex(topic, *steps):
    return {"topic": set(topic.split()), "steps": [{"text": s, "changed": c} for s, c in steps]}


TECHNIQUES = {
    "precise_verbs": {
        "name": "Swap a general verb for a precise one",
        "how": "Find the verb. Ask: HOW exactly did it happen (fast, slow, loud, careful)? Choose one verb that shows that.",
        "why": "One precise verb paints the picture, so you need fewer extra words.",
        "examples": [
            _ex("bus stop buses", ("The bus went past the stop.", None),
                ("The bus roared past the stop.", "'went' became 'roared': now we hear how it moved."),
                ("The crowded bus roared past the stop without slowing down.", "A detail ('without slowing down') shows why it matters.")),
            _ex("kitten cat curtain curtains", ("The kitten got up the curtain.", None),
                ("The kitten scrambled up the curtain.", "'got' became 'scrambled': we see its paws working hard.")),
            _ex("grandpa grandfather secret", ("Grandpa said, \"Come closer.\"", None),
                ("Grandpa whispered, \"Come closer.\"", "'said' became 'whispered': we hear that it is a secret.")),
        ]},
    "sensory_detail": {
        "name": "Add one sense detail",
        "how": "Imagine you are there. Pick ONE sense (sound, smell, touch or taste) and add the exact word for it.",
        "why": "Sense details pull the reader into the scene, as if they were there too.",
        "examples": [
            _ex("bike bicycle hill bell", ("The bike went down the hill.", None),
                ("The old bike rattled down the hill.", "'rattled' adds a sound and a precise verb."),
                ("The old bike rattled down the stony hill, its bell jingling with every bump.", "A second sound ('jingling') lets us hear the whole ride.")),
            _ex("bakery bread oven", ("We went into the bakery.", None),
                ("The warm smell of fresh bread met us at the bakery door.", "A smell and a touch word ('warm') bring the reader inside.")),
            _ex("snow boots winter", ("It snowed in the night.", None),
                ("In the morning, snow crunched under my boots, cold and squeaky.", "Sound ('crunched', 'squeaky') and touch ('cold') let us feel the snow.")),
        ]},
    "simile": {
        "name": "Make a comparison with 'like' or 'as ... as'",
        "how": "Ask: what is special about it (shape, sound, speed, colour)? What else has that same quality? Join them with 'like' or 'as ... as'.",
        "why": "A good simile is a little surprising but makes sense, so the reader sees it at once.",
        "examples": [
            _ex("kettle tea kitchen", ("The kettle was noisy.", None),
                ("The kettle whistled like a tiny train.", "The sound is compared to something we know, and 'whistled' is precise.")),
            _ex("ice pond lake", ("The ice was smooth.", None),
                ("The ice on the pond was as smooth as glass.", "'as smooth as glass' shows HOW smooth.")),
            _ex("balloon party", ("The balloon floated up.", None),
                ("The balloon floated up like a lost red bubble.", "The comparison adds colour and a feeling of being lost.")),
        ]},
    "figurative": {
        "name": "Give an object a human action (personification)",
        "how": "Pick an object in your scene. Ask: if it were a person, what would it DO? Use that action verb.",
        "why": "Personification and metaphor make ordinary things feel alive.",
        "examples": [
            _ex("door house hinge", ("The old door opened.", None),
                ("The old door groaned as it opened.", "Doors can't groan, but people can: now the door has a personality.")),
            _ex("traffic cars road", ("The traffic was slow.", None),
                ("The traffic was a tired snail crawling home.", "A metaphor: the traffic IS a snail, so we feel how slow it is.")),
            _ex("lamp bedroom night", ("The lamp was on.", None),
                ("The lamp kept watch over the sleeping room.", "'kept watch' is a person's action, so the lamp seems to care.")),
        ]},
    "show_not_tell": {
        "name": "Show the feeling with an action",
        "how": "Cover the feeling word. Ask: what would their hands, face, feet or voice do? Write that action instead.",
        "why": "When you show, the reader works out the feeling, which makes it feel real.",
        "examples": [
            _ex("race running laces", ("Huda was nervous before the race.", None),
                ("Huda bounced on her toes and retied her laces twice before the race.", "No feeling word: the bouncing and retying show the nerves.")),
            _ex("cup dad tea", ("Dad was angry.", None),
                ("Dad's jaw tightened, and he set his cup down with a sharp clink.", "Face (jaw) and an action (sharp clink) show the anger.")),
            _ex("baby ball", ("The baby was happy.", None),
                ("The baby kicked her legs and squealed every time the ball rolled back.", "Actions and a sound show the happiness.")),
        ]},
    "varied_openings": {
        "name": "Start a sentence with when, where or how",
        "how": "Look at the first word of each sentence. Move a time (After lunch,), a place (Under the bridge,) or a how-word (Carefully,) to the front.",
        "why": "Different openings change the rhythm, so the writing doesn't sound like a list.",
        "examples": [
            _ex("zoo lions animals", ("We went to the zoo. We saw the lions.", None),
                ("At the zoo, we watched the lions pace.", "The sentence now starts with a place, and 'watched ... pace' is more precise.")),
            _ex("box key treasure", ("I opened the box. I found a key.", None),
                ("Carefully, I opened the box. Inside, a tiny brass key glinted.", "One sentence starts with HOW, the other with WHERE.")),
            _ex("bell class school", ("The bell rang. The class lined up.", None),
                ("When the bell rang, the class lined up.", "Starting with 'When' joins the ideas and changes the rhythm.")),
        ]},
    "detail_where_when": {
        "name": "Add a where or when phrase",
        "how": "Ask: where exactly? when exactly? Add a short phrase like 'under the bridge' or 'every morning'.",
        "why": "Where and when help the reader build the picture.",
        "examples": [
            _ex("bird lamppost", ("The bird sang.", None),
                ("Every morning, the bird sang from the top of the lamppost.", "A when ('Every morning') and a where ('from the top of the lamppost').")),
            _ex("boat jetty sunset", ("The boat waited.", None),
                ("At sunset, the little boat waited beside the jetty.", "Time and place turn a plain sentence into a scene.")),
            _ex("fox shed", ("The fox hid.", None),
                ("During the storm, the fox hid under the shed.", "Now we know when and where, and why it hid.")),
        ]},
    "adjectives": {
        "name": "Add a describing word that matters",
        "how": "Ask: what does it look, feel or sound like? Put one or two exact describing words before the noun.",
        "why": "Describing words help the reader picture exactly the thing you mean.",
        "examples": [
            _ex("hat hats", ("I have a hat.", None), ("I have a fluffy blue hat.", "'fluffy' (touch) and 'blue' (colour) describe it.")),
            _ex("cake table", ("The cake was on the table.", None), ("The sticky chocolate cake was on the table.", "'sticky' and 'chocolate' make it easy to imagine.")),
            _ex("shell beach", ("We found a shell.", None), ("We found a tiny pink shell.", "Size and colour describe the shell.")),
        ]},
    "combined_sentence": {
        "name": "Join two ideas with a joining word",
        "how": "Ask how the ideas connect: a reason (because), a result (so) or a surprise (but, although). Use that word to make ONE sentence.",
        "why": "The joining word tells the reader how the ideas fit together.",
        "examples": [
            _ex("coat cold", ("I was cold. I put on my coat.", None), ("I was cold, so I put on my coat.", "'so' shows the result.")),
            _ex("shop shut", ("The shop was shut. We went home.", None), ("Because the shop was shut, we went home.", "'Because' gives the reason first.")),
            _ex("path steep climbing hill", ("The path was steep. We kept climbing.", None), ("Although the path was steep, we kept climbing.", "'Although' shows a surprise.")),
        ]},
    "sentence_boundaries": {
        "name": "One idea, one full stop",
        "how": "Read it aloud. Where your voice stops for a breath and a new idea starts, put a full stop and a capital letter.",
        "why": "Clear boundaries help the reader follow each idea.",
        "examples": [
            _ex("phone rang", ("The phone rang, I ran to get it.", None), ("The phone rang. I ran to get it.", "Two complete ideas, so two sentences.")),
            _ex("park ice cream", ("We got to the park and we played and then we had ice cream and we went home.", None),
                ("We got to the park and played. Then we had ice cream before we went home.", "Fewer 'and's; one full stop splits the ideas.")),
        ]},
    "complete_sentence": {
        "name": "Who + what they do",
        "how": "Check your sentence has WHO (or what) and an action word that says what they DO.",
        "why": "Without the action, the reader is left waiting for the rest.",
        "examples": [
            _ex("giraffe leaves", ("The tall giraffe.", None), ("The tall giraffe stretched up to the leaves.", "The action 'stretched' completes the idea.")),
            _ex("late walk", ("Because it was late.", None), ("Because it was late, we walked home quickly.", "A second part says what happened.")),
        ]},
    "capital_start": {
        "name": "Capital at the start, mark at the end",
        "how": "Put your finger on the first letter: is it a capital? Then on the last mark: . ! or ?",
        "why": "Capitals and end marks show the reader where each sentence starts and stops.",
        "examples": [
            _ex("sister sings", ("my sister sings every day", None), ("My sister sings every day.", "Capital 'M' at the start, full stop at the end.")),
            _ex("pool swim", ("can we go to the pool", None), ("Can we go to the pool?", "Capital 'C', and a question mark because it asks something.")),
        ]},
    "speech_marks": {
        "name": "Speech marks around the spoken words",
        "how": "Find the exact words someone says. Put speech marks around them, with the , ! ? or . inside before the closing mark.",
        "why": "Speech marks show the reader exactly who is talking and what they say.",
        "examples": [
            _ex("ball rami football", ("Pass the ball shouted Rami.", None), ('"Pass the ball!" shouted Rami.', "The spoken words are inside speech marks, with ! before they close.")),
            _ex("mum home", ("Mum said I am home.", None), ('Mum said, "I am home."', "A comma after 'said', then the words inside speech marks.")),
        ]},
    "story_structure": {
        "name": "Signal the beginning, middle and end",
        "how": "Start with a time phrase (One morning,), turn the story with a problem (Suddenly,), and finish with an ending phrase (In the end,).",
        "why": "Signal phrases help the reader feel the shape of the story.",
        "examples": [
            _ex("sandcastle beach wave", ("We built a sandcastle.", None),
                ("One morning, we built a sandcastle. Suddenly, a wave rushed in. In the end, we built a wall of sand to protect it.",
                 "Beginning, problem and ending are each signalled.")),
            _ex("kite wind tree", ("I flew my kite.", None),
                ("Last Friday, I flew my kite. All of a sudden, it tangled in a tree. Finally, my brother helped me shake it free.",
                 "A time, a problem and a solution.")),
        ]},
    "transitions": {
        "name": "Link your ideas with transition words",
        "how": "Before each new reason or step, add a linking word: First, Also, However, As a result, Finally.",
        "why": "Transitions guide the reader from one idea to the next.",
        "examples": [
            _ex("plants water light", ("Plants need water. They need light.", None),
                ("Plants need two things to grow. First, they need water. Also, they need light.", "A topic sentence, then 'First' and 'Also' link the reasons.")),
        ]},
    "adverbs": {
        "name": "Add a how, when or where word",
        "how": "Ask: how did it happen? Add one adverb such as slowly, proudly or nearby.",
        "why": "An adverb adds exactly the detail the reader needs.",
        "examples": [
            _ex("turtle sand", ("The turtle walked.", None), ("The turtle walked slowly across the warm sand.", "'slowly' tells how, and 'across the warm sand' tells where.")),
        ]},
    "relative_clause": {
        "name": "Add extra information with who, which or where",
        "how": "After a noun, add a comma and who (person), which (thing) or where (place) plus the extra detail.",
        "why": "Relative clauses pack extra detail into one smooth sentence.",
        "examples": [
            _ex("uncle figs ajloun", ("My uncle grows figs.", None), ("My uncle, who lives in Ajloun, grows sweet figs.", "'who lives in Ajloun' adds information about the uncle.")),
        ]},
}
TECHNIQUES["end_punctuation"] = TECHNIQUES["capital_start"]
TECHNIQUES["capital_names_I"] = TECHNIQUES["capital_start"]
TECHNIQUES["conjunction_range"] = TECHNIQUES["combined_sentence"]
TECHNIQUES["and_join"] = TECHNIQUES["combined_sentence"]
TECHNIQUES["prepositional_phrases"] = TECHNIQUES["detail_where_when"]
TECHNIQUES["paragraph_shape"] = TECHNIQUES["transitions"]
_STOP = {"the", "a", "an", "and", "to", "of", "in", "on", "it", "was", "is", "i", "my", "we", "with", "at", "for"}


def technique(check, text, prompt=""):
    """The concrete technique for one lesson check, with an example on a different topic."""
    t = TECHNIQUES.get(check)
    if not t:
        return None
    used = set(_words(_n(text))) | set(_words(_n(prompt or "")))
    used = {w for w in used if w not in _STOP} | {w[:-1] for w in used if w.endswith("s")}
    chosen = next((ex for ex in t["examples"] if not (ex["topic"] & used)), None)
    if chosen is None:  # every example shares a topic word: pick the least overlapping one
        chosen = min(t["examples"], key=lambda ex: len(ex["topic"] & used))
    return {"name": t["name"], "how": t["how"], "why": t["why"], "steps": chosen["steps"],
            "note": "This example is about something different, so your writing stays yours."}

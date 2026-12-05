"""Arabic text utilities: diacritic handling, answer normalisation and a
diacritics lint.

The lint is an automated FIRST-PASS check, not verification. It catches mechanical
errors (definite-article sun/moon marking, tanween on a definite word, two vowels
on one letter, Latin characters, low vowelling coverage). Correctness of case
endings and meaning still requires a qualified MSA reviewer (Charter §13).
"""
import re
import unicodedata

FATHATAN, DAMMATAN, KASRATAN = "ً", "ٌ", "ٍ"
FATHA, DAMMA, KASRA = "َ", "ُ", "ِ"
SHADDA, SUKUN = "ّ", "ْ"
SUPERSCRIPT_ALEF = "ٰ"
TATWEEL = "ـ"
VOWELS = {FATHATAN, DAMMATAN, KASRATAN, FATHA, DAMMA, KASRA, SUKUN}
TANWEEN = {FATHATAN, DAMMATAN, KASRATAN}
HARAKAT = VOWELS | {SHADDA, SUPERSCRIPT_ALEF}
SUN_LETTERS = set("تثدذرزسشصضطظلن")
ARABIC_LETTER = re.compile(r"[ء-ي]")
PREFIXES = ("وَ", "فَ", "بِ", "كَ")


def strip_harakat(s):
    return "".join(c for c in s if c not in HARAKAT and c != TATWEEL)


def normalize_answer(s, strip_article=True):
    """For comparing typed answers: drop harakat and tatweel, unify spaces.
    Hamza and taa marbuta are NOT folded, because spelling them is often the skill."""
    s = unicodedata.normalize("NFC", (s or "").strip())
    s = strip_harakat(s)
    s = re.sub(r"\s+", " ", s)
    s = s.strip(" .،؟!?")
    if strip_article and s.startswith("ال") and len(s) > 3:
        s = s[2:]
    return s


def letters_with_marks(word):
    """Split a word into [(letter, marks)]."""
    out = []
    for c in word:
        if c in HARAKAT:
            if out:
                out[-1][1].append(c)
        elif c == TATWEEL:
            continue
        else:
            out.append([c, []])
    return out


def _article_start(lm):
    """Index of the alif of a definite article 'ال' in a letter list, or None.
    Handles conjunction/preposition prefixes and the لِلْ contraction."""
    letters = [l for l, _ in lm]
    i = 0
    if len(letters) > 2 and letters[0] in "وفبك" and letters[1] == "ا" and letters[2] == "ل":
        i = 1
    if letters[i:i + 2] == ["ا", "ل"] and len(letters) > i + 2:
        if lm[i][1]:  # a vowelled alif (e.g. hamzat wasl of a verb: اِلْتَقَطَ) is not the article
            return None
        if SHADDA in lm[i + 1][1]:  # الَّذِي / الَّتِي: article lam merged with a stem lam
            return None
        return i
    if letters[:2] == ["ل", "ل"] and len(letters) > 2:  # لِلْ = لِ + الْ (alif dropped)
        return -1
    return None


def lint_word(word):
    problems = []
    lm = letters_with_marks(word)
    if not lm:
        return problems
    for letter, marks in lm:
        vowels = [m for m in marks if m in VOWELS]
        if len(vowels) > 1:
            problems.append(f"{word}: two vowel marks on one letter")
    a = _article_start(lm)
    if a is not None:
        lam = 1 if a == -1 else a + 1
        nxt = lam + 1
        if nxt < len(lm):
            lam_marks, (nletter, nmarks) = lm[lam][1], lm[nxt]
            if nletter in SUN_LETTERS:
                if SHADDA not in nmarks and not (nletter == "ل" and SHADDA in nmarks):
                    problems.append(f"{word}: sun letter after the article should carry shadda")
                if SUKUN in lam_marks:
                    problems.append(f"{word}: article lam before a sun letter should not carry sukun")
            elif nletter != "ا":
                if SUKUN not in lam_marks and nletter not in ("ء", "ة"):
                    problems.append(f"{word}: article lam before a moon letter should carry sukun")
        if any(m in TANWEEN for m in lm[-1][1]) or (len(lm) > 1 and lm[-1][0] == "ا" and FATHATAN in lm[-2][1]):
            problems.append(f"{word}: tanween on a definite word")
    return problems


def coverage(text):
    """Share of Arabic letters (excluding long vowels/alif, taa marbuta and final letters
    that legitimately go unmarked) that carry a diacritic. A rough completeness signal."""
    total = marked = 0
    for word in re.findall(r"[ء-ْٰ]+", text):
        lm = letters_with_marks(word)
        for idx, (letter, marks) in enumerate(lm):
            if letter in "اىو" and not marks:
                continue  # long vowels / alif usually unmarked
            if letter == "ي" and not marks and idx > 0:
                continue
            if letter == "ل" and idx > 0 and lm[idx - 1][0] == "ا" and idx + 1 < len(lm) and lm[idx + 1][0] in SUN_LETTERS:
                continue  # silent article lam
            if letter in "ءأإآؤئة" and not marks and idx == len(lm) - 1:
                pass
            total += 1
            marked += bool(marks)
    return marked / total if total else 1.0


def lint(text):
    problems = []
    if re.search(r"[A-Za-z]", text):
        problems.append("contains Latin letters")
    for word in re.findall(r"[ء-ْٰـ]+", text):
        problems.extend(lint_word(word))
    return problems


def tokens(text):
    """Words with punctuation separated, for tap-to-hear rendering."""
    return re.findall(r"[ء-ْٰـ]+|[^\sء-ْٰـ]+", text)

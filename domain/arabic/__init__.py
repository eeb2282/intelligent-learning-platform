"""Arabic academy content.

content.py holds the original core items; the Grade 1-6 curriculum modules add to them:
language_ext.py (letters, harakat lessons, grammar/spelling, word order, writing prompts) and
texts_ext.py (reading texts and vocabulary). The combined lists below are what the site uses;
each item carries a "level" (1-6, one per Jordanian school grade).
"""
from . import content
from .content import UI, CONTENT_VERSION, STATUS  # noqa: F401
from .text import strip_harakat, normalize_answer, lint, coverage, tokens  # noqa: F401
from .checker import check_order, check_sentence, check_vocab  # noqa: F401
from . import language_ext as _lang

try:
    from . import texts_ext as _texts
except ImportError:  # reading texts module not present yet
    _texts = None


def _with_level(items, levels):
    return [dict(x, level=x.get("level", levels.get(x["id"], 1))) for x in items]


GRAMMAR = _with_level(content.GRAMMAR, _lang.GRAMMAR_LEVELS) + list(_lang.GRAMMAR_EXT)
WORD_ORDER = _with_level(content.WORD_ORDER, _lang.WORD_ORDER_LEVELS) + list(_lang.WORD_ORDER_EXT)
SENTENCE_PROMPTS = _with_level(content.SENTENCE_PROMPTS, _lang.PROMPT_LEVELS) + list(_lang.SENTENCE_PROMPTS_EXT)
LETTERS = list(_lang.LETTERS)
HARAKAT_LESSONS = list(_lang.HARAKAT_LESSONS)
GRAMMAR_NOTES = dict(_lang.GRAMMAR_NOTES)

TEXTS = list(content.TEXTS) + list(getattr(_texts, "TEXTS_EXT", []) if _texts else [])
VOCAB = list(content.VOCAB) + list(getattr(_texts, "VOCAB_EXT", []) if _texts else [])
_TEXT_BY_ID = {t["id"]: t for t in TEXTS}


def get_text(tid):
    return _TEXT_BY_ID[tid]

"""Recorded Arabic audio for Read-to-Me (the "audio pack").

Device voices (Apple Majed/Maged, Microsoft) choose their own vowels and largely ignore harakat. The audio pack
is made offline, once, on the family's computer by scripts/build_arabic_audio.py with a free open-source voice
that reads the harakat it is given, and is stored in data/audio/ar/ (never committed; regenerable).

The browser asks for a clip by sending the exact text it is about to speak; the server finds the clip by a key
built from the Arabic letters, harakat and digits only (spacing and punctuation do not matter), so the key is
the same whether it is computed here, in the build script, or from text the browser has tidied for speech.

This module mirrors the chunking in static/js/arabic.js (normalizeForSpeech + splitSentences), so the build
script records exactly the pieces the browser will request. No Django imports.
"""
import hashlib
import re
import unicodedata
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parents[2] / "data" / "audio" / "ar"
EXTENSIONS = (".m4a", ".mp3", ".wav")
CONTENT_TYPES = {".m4a": "audio/mp4", ".mp3": "audio/mpeg", ".wav": "audio/wav"}

_KEEP = re.compile(r"[ء-غف-يً-ْٰ٠-٩ٱ-ۓ0-9 ]")
_INVISIBLE = re.compile("[​-‏‪-‮⁦-⁩؜﻿]")
_TATWEEL = "ـ"
_QUOTES = re.compile("[«»\"“”„]")
_BLANK = re.compile(r"_{2,}|…|\.{3,}")
_LETTER = re.compile(r"[ء-ي0-9A-Za-z]")


def key(text):
    """Stable key for a piece of Arabic: letters + harakat + digits, single spaces."""
    t = unicodedata.normalize("NFC", str(text or "")).replace(_TATWEEL, "")
    t = _INVISIBLE.sub("", t)
    t = "".join(ch if _KEEP.match(ch) else " " for ch in t)
    t = re.sub(r"\s+", " ", t).strip()
    return hashlib.sha1(t.encode("utf-8")).hexdigest() if t else ""


def path_for(k):
    """Existing clip for a key, or None."""
    if not re.fullmatch(r"[0-9a-f]{40}", k or ""):
        return None
    for ext in EXTENSIONS:
        p = AUDIO_DIR / k[:2] / (k + ext)
        if p.exists():
            return p
    return None


def available():
    """True if an audio pack has been built on this computer."""
    return AUDIO_DIR.exists() and any(AUDIO_DIR.glob("*/*.*"))


# ---- mirror of static/js/arabic.js chunking -------------------------------------------------
def normalize_for_speech(text):
    s = _INVISIBLE.sub("", str(text or "")).replace(_TATWEEL, "")
    s = _QUOTES.sub(" ", s)
    s = _BLANK.sub(" ، ", s)
    s = s.replace(",", "،").replace(";", "؛").replace("?", "؟")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r" ([،؛؟!.:])", r"\1", s)
    s = re.sub(r"[،؛]+(?=[،؛؟!.:])", "", s)
    s = re.sub(r"([،؛؟!:])(?=[^\s،؛؟!.:])", r"\1 ", s)
    s = re.sub(r"\.(?=[^\s\d.])", ". ", s)
    s = re.sub(r"^[\s،؛.:]+", "", s)
    s = re.sub(r"[\s،؛]+$", "", s)
    return s.strip()


def _cut_long(piece, max_len, out):
    while len(piece) > max_len:
        cut = piece.rfind("،", 0, max_len + 1)
        keep = 1
        if cut < max_len * 0.3:
            cut = piece.rfind(" ", 0, max_len + 1)
            keep = 0
        if cut <= 0:
            cut, keep = max_len, 0
        out.append(piece[:cut + keep].strip())
        piece = piece[cut + keep:].strip()
    if piece:
        out.append(piece)


def chunks(text, max_len=160):
    """The pieces the browser speaks for a text (one clip each)."""
    s = normalize_for_speech(text)
    if not s:
        return []
    out = []
    for p in re.findall(r"[^.!؟؛\n]+[.!؟؛]*|[.!؟؛]+", s) or [s]:
        p = p.strip()
        if p:
            _cut_long(p, max_len, out)
    return [c for c in out if _LETTER.search(c)]


def learner_strings():
    """Every Arabic string a learner can hear, most important first: (group, text)."""
    from domain import arabic
    from .voice_check import VOICE_CHECK
    out = [("letters", ar) for _title, _note, items in VOICE_CHECK for ar, _tr, _en in items]
    for x in arabic.LETTERS:
        out += [("letters", x.get("name", ""))] + [("letters", h) for h in x.get("harakat", [])]
        out += [("letters", h) for h in x.get("long", [])] + [("letters", w) for w in x.get("words", [])]
    for h in arabic.HARAKAT_LESSONS:
        out += [("letters", h.get("title", "")), ("letters", h.get("explain", ""))]
        out += [("letters", e) for e in h.get("examples", [])]
    for t in arabic.TEXTS:
        out.append(("texts", t["title"]))
        for s in t["sentences"]:
            out.append(("texts", s))
            out += [("words", w) for w in re.split(r"\s+", normalize_for_speech(s)) if w]
        for q in t["questions"]:
            out += [("texts", q["q"])] + [("texts", o) for o in q["options"]]
    for w, _bare, definition, example in arabic.VOCAB:
        out += [("vocab", w), ("vocab", definition), ("vocab", example)]
    for (_lvl, _topic), note in getattr(arabic, "GRAMMAR_NOTES", {}).items():
        out += [("grammar", note.get("rule", ""))] + [("grammar", e) for e in note.get("examples", [])]
    for g in arabic.GRAMMAR:
        out += [("grammar", g["q"])] + [("grammar", o) for o in g["options"]]
        if g.get("explain"):
            out.append(("grammar", g["explain"]))
    for o in arabic.WORD_ORDER:
        out += [("grammar", a) for a in o["accept"][:1]] + [("words", t) for t in o["tiles"]]
    for p in arabic.SENTENCE_PROMPTS:
        out += [("grammar", p["prompt"]), ("vocab", p["word"])]
    return [(g, t) for g, t in out if t]


def clip_plan():
    """Unique pieces to record: [(key, text, group)] in priority order."""
    seen, plan = set(), []
    for group, text in learner_strings():
        for c in chunks(text):
            k = key(c)
            if k and k not in seen:
                seen.add(k)
                plan.append((k, c, group))
    return plan

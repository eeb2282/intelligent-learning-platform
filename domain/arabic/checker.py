"""Arabic answer checks (deterministic). Feedback strings are in MSA."""
from .text import normalize_answer, strip_harakat, tokens


def check_order(item, submitted):
    """Compare an ordered word sequence with the accepted orders (harakat ignored)."""
    got = " ".join(normalize_answer(w, strip_article=False) for w in (submitted or []))
    accepted = {" ".join(normalize_answer(w, strip_article=False) for w in a.split()) for a in item["accept"]}
    if got in accepted:
        return {"status": "correct", "message": "أَحْسَنْتَ! جُمْلَةٌ مُفِيدَةٌ صَحِيحَةُ التَّرْتِيبِ."}
    if len(submitted or []) != len(item["tiles"]):
        return {"status": "invalid", "message": "اِسْتَعْمِلْ كُلَّ الْكَلِمَاتِ مَرَّةً وَاحِدَةً."}
    return {"status": "incorrect", "message": "التَّرْتِيبُ غَيْرُ صَحِيحٍ. اِبْدَأْ بِالْفِعْلِ أَوْ بِالِاسْمِ الَّذِي نَتَحَدَّثُ عَنْهُ."}


def check_vocab(card, typed):
    word, bare = card[0], card[1]
    got = normalize_answer(typed)
    if not got:
        return {"status": "invalid", "message": "اُكْتُبِ الْكَلِمَةَ أَوَّلًا."}
    if got == bare or got == normalize_answer(word):
        return {"status": "correct", "message": "أَحْسَنْتَ!"}
    return {"status": "incorrect", "message": f"الْإِجَابَةُ الصَّحِيحَةُ: {word}"}


def check_sentence(prompt, text):
    """Narrow checks for an Arabic sentence; grammar correctness is NOT judged automatically."""
    raw = (text or "").strip()[:500]
    words = [w for w in tokens(raw) if strip_harakat(w).strip("،.؟!") and any("ء" <= c <= "ي" for c in w)]
    obs = {}
    obs["target_word"] = "met" if any(prompt["bare"] in strip_harakat(w) for w in words) else "not_yet"
    obs["length"] = "met" if len(words) >= 3 else "not_yet"
    obs["end_mark"] = "met" if raw.endswith((".", "؟", "!", "?")) else "not_yet"
    obs["arabic_only"] = "met" if raw and not any("a" <= c.lower() <= "z" for c in raw) else "not_yet"
    obs["grammar"] = "unsure"
    msgs = []
    if obs["target_word"] == "not_yet":
        msgs.append(f"اِسْتَعْمِلْ كَلِمَةَ «{prompt['word']}» فِي جُمْلَتِكَ.")
    elif obs["length"] == "not_yet":
        msgs.append("الْجُمْلَةُ الْمُفِيدَةُ تَحْتَاجُ إِلَى ثَلَاثِ كَلِمَاتٍ أَوْ أَكْثَرَ.")
    elif obs["end_mark"] == "not_yet":
        msgs.append("ضَعْ نُقْطَةً (.) أَوْ عَلَامَةَ اسْتِفْهَامٍ (؟) فِي آخِرِ الْجُمْلَةِ.")
    if obs["arabic_only"] == "not_yet":
        msgs.append("اُكْتُبْ بِالْحُرُوفِ الْعَرَبِيَّةِ فَقَطْ.")
    done = all(v == "met" for k, v in obs.items() if k != "grammar")
    return {"status": "met" if done else "not_yet", "observations": obs,
            "message": " ".join(msgs) or "جُمْلَةٌ جَيِّدَةٌ! اِقْرَأْهَا بِصَوْتٍ مُرْتَفِعٍ لِتَتَأَكَّدَ مِنْ ضَبْطِهَا، أَوِ اطْلُبْ مِنْ أَحَدِ وَالِدَيْكَ أَنْ يُرَاجِعَهَا مَعَكَ.",
            "note": "لَا يُصَحِّحُ الْبَرْنَامَجُ النَّحْوَ آلِيًّا."}

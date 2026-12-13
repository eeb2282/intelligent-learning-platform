"""Arabic Academy (MSA only): vowelled texts with Read-to-Me, comprehension,
vocabulary (into shared review), grammar, word order and sentence writing.
No microphone, recording or speech scoring anywhere (Charter §13 exclusions)."""
from django.http import Http404
from django.shortcuts import redirect, render

from accounts.access import learner_required, learning_session_id
from domain import arabic

from .. import services


# Parent-facing "Voice check" (Read-to-Me, output audio only): fixed, fully vowelled minimal pairs
# and diacritic-sensitive words, so a parent can HEAR whether this device's voice honours the
# harakat. Nothing is measured or scored automatically; device voices vary.
# Each group: (title, what to listen for, [(arabic, transliteration, meaning)]).
from domain.arabic.voice_check import VOICE_CHECK  # noqa: E402


def _ctx(learner, **kw):
    kw.setdefault("UI", arabic.UI)
    kw.setdefault("status", arabic.STATUS)
    kw.setdefault("show_harakat", learner.show_harakat)
    return kw


@learner_required
def home(request):
    learner = request.learner
    from ..catalog import ARABIC_SKILLS
    proj = services.projections(learner, "arabic", list(ARABIC_SKILLS))
    return render(request, "learning/arabic/home.html", _ctx(learner, texts=sorted(arabic.TEXTS, key=lambda t: (t["level"], int(t["id"][2:]))), proj=proj, skills=ARABIC_SKILLS,
                                                             level=learner.arabic_level))


def _glossary():
    return {arabic.normalize_answer(w): (w, d, ex) for (w, _bare, d, ex) in arabic.VOCAB}


@learner_required
def text(request, tid):
    learner = request.learner
    try:
        t = arabic.get_text(tid)
    except KeyError:
        raise Http404
    n = len(t["questions"])

    def latest(i):  # an open (fresh) try wins over earlier finished ones
        qs = services.Activity.objects.filter(learner=learner, subject="arabic", item_ref=f"{tid}:{i}").order_by("-created_at")
        return qs.filter(closed_at__isnull=True).first() or qs.first()

    def new_try(i):
        return services.start_activity(learner, "arabic", "comprehension", "practice", f"{tid}:{i}", f"{tid}:{i}",
                                       learning_session_id(request), arabic.CONTENT_VERSION)

    # "Answer again": a finished question (or the whole text) gets fresh activities; earlier answers stay in the record.
    if request.method == "POST" and request.POST.get("action") in ("again", "restart"):
        if request.POST.get("action") == "restart":
            for i in range(n):
                new_try(i)
            return redirect(f"{request.path}?q=0")
        try:
            i = max(0, min(int(request.POST.get("q", 0)), n - 1))
        except ValueError:
            i = 0
        new_try(i)
        return redirect(f"{request.path}?q={i}")

    states = [latest(i) for i in range(n)]
    done = [a is not None and a.closed_at is not None for a in states]
    if "q" in request.GET or "q" in request.POST:
        try:
            qi = max(0, min(int(request.GET.get("q", request.POST.get("q", 0))), n - 1))
        except ValueError:
            qi = 0
    else:  # opening the text: go to the first question not answered yet
        qi = next((i for i in range(n) if not done[i]), 0)
    finished = all(done)
    score = 0
    for a in states:
        final = a.attempts.order_by("-created_at").first() if a is not None and a.closed_at is not None else None
        score += bool(final and final.correct)
    q = t["questions"][qi]
    act = states[qi] or new_try(qi)
    result = None
    if request.method == "POST" and act.closed_at is None:
        try:
            choice = int(request.POST.get("choice", ""))
        except ValueError:
            choice = None
        if choice is None or not 0 <= choice < len(q["options"]):
            result = {"status": "invalid", "message": "اِخْتَرْ إِجَابَةً."}
        else:
            ok = choice == q["answer"]
            last = ok or act.tries + 1 >= 2
            services.record_attempt(act, {"choice": choice}, "correct" if ok else "incorrect", ok,
                                    key=f"{act.id}:{request.POST.get('try', act.tries)}", close=last)
            result = {"status": "correct" if ok else "incorrect", "message": arabic.UI["correct"] if ok else arabic.UI["try_again"],
                      "final": last}
        act.refresh_from_db()
    gloss = _glossary()
    sentences = []
    for i, s in enumerate(t["sentences"]):
        toks, lead = [], ""
        for tok in arabic.tokens(s):
            is_word = any("\u0621" <= c <= "\u064a" for c in tok)
            if not is_word:
                if tok in ("«", "(", '"') or not toks:
                    lead += tok
                else:
                    toks[-1]["trail"] += tok
                continue
            toks.append({"t": tok, "word": True, "gloss": gloss.get(arabic.normalize_answer(tok)), "lead": lead, "trail": ""})
            lead = ""
        highlight = result is not None and result["status"] == "incorrect" and i == q["evidence"]
        sentences.append({"i": i, "tokens": toks, "text": s, "highlight": highlight})
    last = act.attempts.order_by("-created_at").first()
    chosen = last.response.get("choice") if last else None
    return render(request, "learning/arabic/text.html", _ctx(learner, t=t, q=q, qi=qi, act=act, result=result, sentences=sentences,
                                                             closed=act.closed_at is not None, answer_text=q["options"][q["answer"]],
                                                             last_correct=bool(last and last.correct), chosen=chosen,
                                                             earlier=result is None and act.closed_at is not None,
                                                             finished=finished, score=score, total=n,
                                                             next_q=qi + 1 if qi + 1 < len(t["questions"]) else None))


@learner_required
def vocab(request):
    """Vocabulary cards for one unit (?unit=) or for the learner's level; showing a word adds it to spaced review."""
    from domain import curriculum
    learner = request.learner
    index = {v[1]: i for i, v in enumerate(arabic.VOCAB)}
    uid = request.GET.get("unit", "")
    try:
        words = curriculum.refs_of_kind(curriculum.unit("arabic", uid), "vocab") if uid else []
        title = curriculum.unit("arabic", uid)["title"] if uid else ""
    except KeyError:
        words, title, uid = [], "", ""
    if not words:
        level_units = [u for u in curriculum.units("arabic") if u["grade"] == learner.arabic_level]
        words = [w for u in level_units for w in curriculum.refs_of_kind(u, "vocab")]
    picks = [index[w] for w in dict.fromkeys(words) if w in index] or list(range(len(arabic.VOCAB)))
    for i in picks:
        services.ensure_card(learner, "arabic", f"arabic:vocab:{i}")
    return render(request, "learning/arabic/vocab.html", _ctx(learner, vocab=[arabic.VOCAB[i] for i in picks], unit_title=title,
                                                              unit=uid))


def _level(x):
    return x.get("level", 1)


def _sequence(request, learner, kind, items, legacy_param):
    """Which item to show, and in what order: a curriculum unit's items if ?unit= is given,
    otherwise the items at the learner's Arabic level (all items if that level has none)."""
    from urllib.parse import urlencode
    from ..curriculum_progress import unit_sequence
    data = request.POST if request.method == "POST" else request.GET
    by_id = {x["id"]: x for x in items}
    uid = data.get("unit", "")
    ids = [i for i in unit_sequence("arabic", uid, kind) if i in by_id] if uid else []
    if not ids:
        uid = ""
        ids = [x["id"] for x in items if _level(x) == learner.arabic_level] or [x["id"] for x in items]
    cur = data.get("id")
    if cur not in ids:
        try:
            cur = ids[max(0, min(int(data.get(legacy_param, 0)), len(ids) - 1))]
        except ValueError:
            cur = ids[0]
    i = ids.index(cur)
    base = {"unit": uid} if uid else {}
    nxt = "?" + urlencode({**base, "id": ids[i + 1]}) if i + 1 < len(ids) else None
    done_url = None
    if uid:
        from django.urls import reverse
        done_url = reverse("curriculum", args=["arabic"])
    return by_id[cur], i, len(ids), uid, nxt, done_url


@learner_required
def grammar(request):
    learner = request.learner
    if not request.GET.get("id") and not request.GET.get("unit") and not request.GET.get("g") and request.method == "GET":
        return _grammar_topics(request, learner)
    g, gi, total, uid, next_url, done_url = _sequence(request, learner, "grammar", arabic.GRAMMAR, "g")
    act = services.Activity.objects.filter(learner=learner, subject="arabic", item_ref=f"G:{g['id']}").order_by("-created_at").first()
    if act is None:
        act = services.start_activity(learner, "arabic", "grammar", "practice", f"G:{g['id']}", g["id"], learning_session_id(request), arabic.CONTENT_VERSION)
    result = None
    if request.method == "POST" and act.closed_at is None:
        try:
            choice = int(request.POST.get("choice", ""))
        except ValueError:
            choice = -1
        if 0 <= choice < len(g["options"]):
            ok = choice == g["answer"]
            services.record_attempt(act, {"choice": choice}, "correct" if ok else "incorrect", ok,
                                    key=f"{act.id}:{request.POST.get('try', act.tries)}", close=True)
        act.refresh_from_db()
    if act.closed_at is not None:
        last = act.attempts.order_by("-created_at").first()
        if last:
            result = {"ok": last.correct, "choice": last.response.get("choice")}
    return render(request, "learning/arabic/grammar.html", _ctx(learner, g=g, gi=gi, act=act, result=result, unit=uid,
                                                                next_url=next_url, done_url=done_url, total=total))


@learner_required
def order(request):
    learner = request.learner
    item, oi, total, uid, next_url, done_url = _sequence(request, learner, "order", arabic.WORD_ORDER, "o")
    act = services.Activity.objects.filter(learner=learner, subject="arabic", item_ref=f"O:{item['id']}").order_by("-created_at").first()
    if act is None:
        act = services.start_activity(learner, "arabic", "sentence_order", "practice", f"O:{item['id']}", item["id"], learning_session_id(request), arabic.CONTENT_VERSION)
    result = None
    if request.method == "POST" and act.closed_at is None:
        seq = [w for w in request.POST.get("sequence", "").split("|") if w][:12]
        seq = [w for w in seq if w in item["tiles"]]
        r = arabic.check_order(item, seq)
        result = r
        if r["status"] != "invalid":
            ok = r["status"] == "correct"
            services.record_attempt(act, {"sequence": seq}, r["status"], ok, key=f"{act.id}:{request.POST.get('try', act.tries)}",
                                    close=ok or act.tries + 1 >= 3)
        act.refresh_from_db()
    return render(request, "learning/arabic/order.html", _ctx(learner, item=item, oi=oi, act=act, result=result, unit=uid,
                                                              closed=act.closed_at is not None, total=total,
                                                              next_url=next_url, done_url=done_url))


@learner_required
def write(request):
    learner = request.learner
    prompt, si, total, uid, next_url, done_url = _sequence(request, learner, "write", arabic.SENTENCE_PROMPTS, "s")
    result, text_value = None, ""
    if request.method == "POST":
        text_value = request.POST.get("text", "")[:500]
        result = arabic.check_sentence(prompt, text_value)
        act = services.start_activity(learner, "arabic", "sentence_writing", "practice", f"S:{prompt['id']}", f"S:{prompt['id']}",
                                      learning_session_id(request), arabic.CONTENT_VERSION)
        services.record_attempt(act, {"text": text_value}, result["status"], result["status"] == "met", close=True)
    return render(request, "learning/arabic/write.html", _ctx(learner, prompt=prompt, si=si, total=total, result=result, unit=uid,
                                                              text_value=text_value, next_url=next_url, done_url=done_url))


@learner_required
def letters(request):
    learner = request.learner
    seen = set(services.Activity.objects.filter(learner=learner, subject="arabic", item_ref__startswith="L:")
               .values_list("item_ref", flat=True))
    return render(request, "learning/arabic/letters.html", _ctx(learner, letters=arabic.LETTERS, lessons=arabic.HARAKAT_LESSONS,
                                                                seen={r[2:] for r in seen}, voice_check=VOICE_CHECK))


@learner_required
def letter(request, lid):
    learner = request.learner
    items = list(arabic.LETTERS) + list(arabic.HARAKAT_LESSONS)
    x = next((i for i in items if i["id"] == lid), None)
    if x is None:
        raise Http404
    if not services.Activity.objects.filter(learner=learner, subject="arabic", item_ref=f"L:{lid}").exists():
        services.start_activity(learner, "arabic", "letters", "lesson", f"L:{lid}", f"L:{lid}", learning_session_id(request),
                                arabic.CONTENT_VERSION)
    ids = [i["id"] for i in items]
    i = ids.index(lid)
    from domain import curriculum
    u = curriculum.unit_for_ref("arabic", f"letter:{lid}")
    practice = None
    if u:
        g = curriculum.refs_of_kind(u, "grammar")
        if g:
            from urllib.parse import urlencode
            from django.urls import reverse
            practice = reverse("arabic_grammar") + "?" + urlencode({"unit": u["id"], "id": g[0]})
    return render(request, "learning/arabic/letter.html", _ctx(learner, x=x, is_letter="letter" in x,
                                                               prev_id=ids[i - 1] if i > 0 else None,
                                                               next_id=ids[i + 1] if i + 1 < len(ids) else None,
                                                               practice_url=practice, unit=u))


def _grammar_topics(request, learner):
    """Arabic grammar and spelling topics by level, each practised to mastery."""
    from ..banks import BANKS
    from .practice import practice_url
    bank = BANKS["argrammar"]
    grades = []
    for lvl in range(1, 7):
        rows = []
        for topic in bank.topics(lvl):
            p = services.projection(learner, "arabic", bank.skill(lvl, topic))
            rows.append({"topic": topic, "proj": p, "count": len(bank.pool(lvl, topic)), "url": practice_url("argrammar", lvl, topic)})
        if rows:
            grades.append({"grade": lvl, "topics": rows})
    return render(request, "learning/topics.html", _ctx(learner, grades=grades, open_grade=learner.arabic_level,
                                                        title="الْقَوَاعِدُ وَالْإِمْلَاءُ", grade_word="الْمُسْتَوَى", rtl=True,
                                                        back=("arabic_home", "🌙 الْعَرَبِيَّةُ")))


@learner_required
def say(request):
    """Recorded clip for a piece of Arabic (audio pack, domain/arabic/audio.py), or 404 so the
    browser falls back to the device voice. Only reads files named by a hex key inside data/audio/ar."""
    from django.http import FileResponse
    from domain.arabic import audio
    text = request.GET.get("t", "")[:600]
    path = audio.path_for(audio.key(text))
    if path is None:
        raise Http404
    resp = FileResponse(open(path, "rb"), content_type=audio.CONTENT_TYPES.get(path.suffix, "application/octet-stream"))
    resp["Cache-Control"] = "private, max-age=86400"
    return resp

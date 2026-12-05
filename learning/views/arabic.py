"""Arabic Academy (MSA only): vowelled texts with Read-to-Me, comprehension,
vocabulary (into shared review), grammar, word order and sentence writing.
No microphone, recording or speech scoring anywhere (Charter §13 exclusions)."""
from django.http import Http404
from django.shortcuts import redirect, render

from accounts.access import learner_required, learning_session_id
from domain import arabic

from .. import services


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
    try:
        qi = max(0, min(int(request.GET.get("q", request.POST.get("q", 0))), len(t["questions"]) - 1))
    except ValueError:
        qi = 0
    q = t["questions"][qi]
    ref = f"{tid}:{qi}"
    act = services.Activity.objects.filter(learner=learner, subject="arabic", item_ref=ref).order_by("-created_at").first()
    if act is None:
        act = services.start_activity(learner, "arabic", "comprehension", "practice", ref, ref, learning_session_id(request), arabic.CONTENT_VERSION)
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
    return render(request, "learning/arabic/text.html", _ctx(learner, t=t, q=q, qi=qi, act=act, result=result, sentences=sentences,
                                                             closed=act.closed_at is not None, answer_text=q["options"][q["answer"]],
                                                             last_correct=bool(last and last.correct),
                                                             next_q=qi + 1 if qi + 1 < len(t["questions"]) else None))


@learner_required
def vocab(request):
    learner = request.learner
    for i, _ in enumerate(arabic.VOCAB):
        services.ensure_card(learner, "arabic", f"arabic:vocab:{i}")
    return render(request, "learning/arabic/vocab.html", _ctx(learner, vocab=arabic.VOCAB))


@learner_required
def grammar(request):
    learner = request.learner
    try:
        gi = max(0, min(int(request.GET.get("g", request.POST.get("g", 0))), len(arabic.GRAMMAR) - 1))
    except ValueError:
        gi = 0
    g = arabic.GRAMMAR[gi]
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
    return render(request, "learning/arabic/grammar.html", _ctx(learner, g=g, gi=gi, act=act, result=result,
                                                                next_g=gi + 1 if gi + 1 < len(arabic.GRAMMAR) else None,
                                                                total=len(arabic.GRAMMAR)))


@learner_required
def order(request):
    learner = request.learner
    try:
        oi = max(0, min(int(request.GET.get("o", request.POST.get("o", 0))), len(arabic.WORD_ORDER) - 1))
    except ValueError:
        oi = 0
    item = arabic.WORD_ORDER[oi]
    act = services.Activity.objects.filter(learner=learner, subject="arabic", item_ref=f"O:{item['id']}").order_by("-created_at").first()
    if act is None:
        act = services.start_activity(learner, "arabic", "sentence_order", "practice", f"O:{item['id']}", item["id"], learning_session_id(request), arabic.CONTENT_VERSION)
    result = None
    if request.method == "POST" and act.closed_at is None:
        seq = [w for w in request.POST.get("sequence", "").split("|") if w][:10]
        seq = [w for w in seq if w in item["tiles"]]
        r = arabic.check_order(item, seq)
        result = r
        if r["status"] != "invalid":
            ok = r["status"] == "correct"
            services.record_attempt(act, {"sequence": seq}, r["status"], ok, key=f"{act.id}:{request.POST.get('try', act.tries)}",
                                    close=ok or act.tries + 1 >= 3)
        act.refresh_from_db()
    return render(request, "learning/arabic/order.html", _ctx(learner, item=item, oi=oi, act=act, result=result,
                                                              closed=act.closed_at is not None,
                                                              total=len(arabic.WORD_ORDER),
                                                              next_o=oi + 1 if oi + 1 < len(arabic.WORD_ORDER) else None))


@learner_required
def write(request):
    learner = request.learner
    try:
        si = max(0, min(int(request.GET.get("s", request.POST.get("s", 0))), len(arabic.SENTENCE_PROMPTS) - 1))
    except ValueError:
        si = 0
    prompt = arabic.SENTENCE_PROMPTS[si]
    result, text_value = None, ""
    if request.method == "POST":
        text_value = request.POST.get("text", "")[:500]
        result = arabic.check_sentence(prompt, text_value)
        act = services.start_activity(learner, "arabic", "sentence_writing", "practice", f"S:{prompt['id']}", f"S:{prompt['id']}",
                                      learning_session_id(request), arabic.CONTENT_VERSION)
        services.record_attempt(act, {"text": text_value}, result["status"], result["status"] == "met", close=True)
    return render(request, "learning/arabic/write.html", _ctx(learner, prompt=prompt, si=si, result=result, text_value=text_value,
                                                              next_s=si + 1 if si + 1 < len(arabic.SENTENCE_PROMPTS) else None))

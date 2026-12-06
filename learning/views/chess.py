"""Chess Academy: lessons, verified puzzles, games against personality bots.

The rules engine runs in the browser (static/js/chess-engine.js). Puzzle answers
are checked on the server against engine-verified accepted moves
(domain/chess/puzzles.json), so the answer list is never sent to the browser.
"""
import json
import re

from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from accounts.access import learner_required, learning_session_id

from .. import services
from ..catalog import CHESS, CHESS_MOTIFS, chess_item, chess_public
from ..models import ChessGame

UCI = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$")
SAN = re.compile(r"^[KQRBNa-hx1-8O=+#\-]{2,8}$")
BOT_IDS = ("pip", "hoot", "rook", "nova")


@learner_required
def home(request):
    learner = request.learner
    proj = services.projections(learner, "chess", ["rules", *CHESS_MOTIFS])
    solved = set(services.Attempt.objects.filter(learner=learner, subject="chess", correct=True)
                 .values_list("activity__item_ref", flat=True))
    games = ChessGame.objects.filter(learner=learner).order_by("-created_at")[:5]
    from domain.curriculum import CHESS_STAGES
    stages = []
    for n, name in CHESS_STAGES.items():
        ls = [x for x in CHESS["lessons"] if x.get("level") == n]
        ps = [x for x in CHESS["puzzles"] if x.get("level") == n]
        stages.append({"stage": n, "name": name, "lessons": ls, "puzzles": ps, "total": len(ls) + len(ps),
                       "solved": sum(1 for x in ls + ps if x["id"] in solved)})
    open_stage = next((s["stage"] for s in stages if s["solved"] < s["total"]), 1)
    return render(request, "learning/chess/home.html", {"stages": stages, "open_stage": open_stage, "solved": solved,
                                                         "proj": proj, "motifs": CHESS_MOTIFS, "games": games})


@learner_required
def play(request):
    learner = request.learner
    mode = "assessment" if request.GET.get("mode") == "assessment" else "practice"
    return render(request, "learning/chess/play.html", {"mode": mode, "coach": learner.chess_coach and mode == "practice",
                                                         "theme": learner.board_theme})


def _item_or_404(kind, cid):
    item = chess_item(kind, cid)
    if not item:
        raise Http404
    return item


@learner_required
def puzzle(request, kind, cid):
    if kind not in ("puzzles", "lessons"):
        raise Http404
    item = _item_or_404(kind, cid)
    review = request.GET.get("review") == "1"
    next_url, next_label = None, "Back to chess"
    from domain import curriculum
    ref = f"{'lesson' if kind == 'lessons' else 'puzzle'}:{cid}"
    uid = request.GET.get("unit", "")
    try:
        u = curriculum.unit("chess", uid) if uid else curriculum.unit_for_ref("chess", ref)
    except KeyError:
        u = None
    if u and ref in u["refs"] and not review:
        from django.urls import reverse
        i = u["refs"].index(ref)
        if i + 1 < len(u["refs"]):
            k, _, nid = u["refs"][i + 1].partition(":")
            next_url = reverse("chess_puzzle", args=["lessons" if k == "lesson" else "puzzles", nid]) + f"?unit={u['id']}"
            next_label = "Next"
        else:
            next_url, next_label = reverse("curriculum", args=["chess"]), "Unit done: back to the map"
    return render(request, "learning/chess/puzzle.html", {"item": item, "public": chess_public(item), "kind": kind, "review": review,
                                                           "theme": request.learner.board_theme, "unit": u,
                                                           "next_url": next_url, "next_label": next_label})


@learner_required
@require_POST
def puzzle_check(request, kind, cid):
    """JSON: {"move": "e2e4", "hint": bool, "review": bool} -> verdict. Server-side answer check."""
    if kind not in ("puzzles", "lessons"):
        raise Http404
    item = _item_or_404(kind, cid)
    try:
        body = json.loads(request.body.decode("utf-8")[:2000])
    except (ValueError, UnicodeDecodeError):
        return HttpResponseBadRequest("bad json")
    move = str(body.get("move", ""))
    if not UCI.match(move):
        return HttpResponseBadRequest("bad move")
    learner = request.learner
    skill = "rules" if kind == "lessons" else item["motif"]
    mode = "review" if body.get("review") else ("practice" if kind == "lessons" else "independent")
    act = services.open_activity(learner, "chess", skill, mode, item_ref=item["id"])
    if act is None:
        act = services.start_activity(learner, "chess", skill, mode, item["id"], item["id"], learning_session_id(request), CHESS["version"])
    if body.get("hint") and act.hints_used == 0 and act.closed_at is None:
        services.use_hint(act)
    ok = move in item["accept"] or (len(move) == 4 and move + "q" in item["accept"])
    attempt_key = f"{act.id}:{int(body.get('try', act.tries))}"
    last = ok or act.tries + 1 >= 3
    attempt, _ = services.record_attempt(act, {"move": move}, "correct" if ok else "incorrect", ok, key=attempt_key, close=last)
    if kind == "puzzles":
        card = services.ensure_card(learner, "chess", f"chess:puzzle:{item['id']}")
        if mode == "review" and last:
            services.review_result(card, ok, assisted=act.assisted)
    out = {"correct": ok, "final": last, "tries": act.tries}
    if last:
        out["explain"] = item.get("explain") or item.get("text", "")
        out["solution"] = item["solution_san"]
    return JsonResponse(out)


@learner_required
@require_POST
def save_game(request):
    try:
        body = json.loads(request.body.decode("utf-8")[:20000])
    except (ValueError, UnicodeDecodeError):
        return HttpResponseBadRequest("bad json")
    bot = body.get("bot")
    result = body.get("result")
    moves = body.get("moves", [])
    if bot not in BOT_IDS or result not in ("1-0", "0-1", "1/2-1/2", "*") or not isinstance(moves, list) or len(moves) > 600:
        return HttpResponseBadRequest("bad game")
    if not all(isinstance(m, str) and SAN.match(m) for m in moves):
        return HttpResponseBadRequest("bad moves")
    mode = "assessment" if body.get("mode") == "assessment" else "practice"
    client_id = str(body.get("id", ""))[:40]
    if not client_id:
        return HttpResponseBadRequest("missing id")
    game, created = ChessGame.objects.get_or_create(
        learner=request.learner, client_id=client_id,
        defaults={"bot": bot, "mode": mode, "coached": bool(body.get("coached")) and mode == "practice",
                  "learner_color": "b" if body.get("color") == "b" else "w", "result": result,
                  "reason": str(body.get("reason", ""))[:40], "moves": moves,
                  "mistakes_flagged": max(0, min(int(body.get("mistakes", 0) or 0), 300)), "created_at": services.now()})
    if created:
        services.award(request.learner, "chess_game", 3, f"game:{game.pk}")
    return JsonResponse({"saved": True, "id": game.pk})

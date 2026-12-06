"""Chess Academy: lessons, verified puzzles, games against personality bots.

The rules engine runs in the browser (static/js/chess-engine.js). Puzzle answers
are checked on the server against engine-verified accepted moves
(domain/chess/puzzles.json), so the answer list is never sent to the browser.
"""
import json
import re
from datetime import timedelta

from django.db import IntegrityError, transaction

from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from accounts.access import learner_required, learning_session_id

from .. import services
from ..catalog import CHESS, CHESS_MOTIFS, chess_item, chess_public
from ..models import ChessGame

# Recurring error types found by the post-game review (static/js/chess-coach.js).
# code sent by the browser -> (misconception code, parent/child label, puzzle motifs to practise)
GAME_ERRORS = {
    "hanging_piece": ("CHESS_HANGING_PIECE", "Left a piece where it could be taken", ["hanging_piece", "count_attackers"]),
    "missed_mate": ("CHESS_MISSED_MATE", "Missed a checkmate", ["back_rank", "king_queen_mate", "two_rooks", "smothered_mate"]),
    "allowed_mate": ("CHESS_ALLOWED_MATE", "Allowed a checkmate", ["back_rank", "escape_check"]),
    "missed_win": ("CHESS_MISSED_WIN", "Missed a chance to win material", ["hanging_piece", "double_attack", "fork"]),
    "allowed_fork": ("CHESS_ALLOWED_FORK", "Allowed a fork", ["fork", "pawn_fork", "double_attack"]),
    "lost_material": ("CHESS_LOST_MATERIAL", "Lost material in an exchange", ["count_attackers", "good_trade"]),
    "stalemate": ("CHESS_STALEMATE", "Stalemated the opponent while winning", ["stalemate"]),
}
ERROR_BY_MISCONCEPTION = {v[0]: (k, v[1], v[2]) for k, v in GAME_ERRORS.items()}
GAME_SKILL = "game_review"  # Attempts for game errors use this skill, never a puzzle motif (no effect on puzzle mastery)


def _register_labels():
    """Let the parent dashboard show readable labels for chess error codes (it looks codes up
    in the shared misconception catalogue). Never overrides an existing code."""
    try:
        from domain.math.skills import MISCONCEPTIONS
    except ImportError:  # pragma: no cover
        return
    for code, label, _ in GAME_ERRORS.values():
        MISCONCEPTIONS.setdefault(code, ("Chess: " + label.lower(), None))


_register_labels()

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
                                                         "proj": proj, "motifs": CHESS_MOTIFS, "games": games,
                                                         "recurring": recurring_errors(learner, solved)})


def recurring_errors(learner, solved=frozenset(), days=30):
    """Chess error types from reviewed games in the last `days`, most frequent first,
    each with an unsolved puzzle to practise (targeted practice, Charter §14)."""
    since = services.now() - timedelta(days=days)
    counts = {}
    for code in services.Attempt.objects.filter(learner=learner, subject="chess", skill=GAME_SKILL,
                                                created_at__gte=since).values_list("misconception", flat=True):
        if code in ERROR_BY_MISCONCEPTION:
            counts[code] = counts.get(code, 0) + 1
    out = []
    for code, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        _, label, motifs = ERROR_BY_MISCONCEPTION[code]
        pool = [p for m in motifs for p in CHESS["puzzles"] if p["motif"] == m]
        practice = next((p for p in pool if p["id"] not in solved), pool[0] if pool else None)
        out.append({"code": code, "label": label, "count": n, "puzzle": practice})
    return out


def _record_game_errors(learner, game, errors, session):
    """Store each reviewed error once (idempotent per game and ply) as an Attempt with a
    misconception code, so recurring errors appear on dashboards. No XP is awarded."""
    if not isinstance(errors, list):
        return 0
    learner_parity = 0 if game.learner_color == "w" else 1
    act = None
    made = 0
    for e in errors[:60]:
        if not isinstance(e, dict):
            continue
        code, ply = e.get("code"), e.get("ply")
        if code not in GAME_ERRORS or not isinstance(ply, int) or isinstance(ply, bool):
            continue
        if not (0 <= ply < len(game.moves)) or ply % 2 != learner_parity:
            continue  # only the learner's own moves, on the recorded game
        san = str(e.get("san", ""))
        if san and san != game.moves[ply]:
            continue
        mcode = GAME_ERRORS[code][0]
        key = f"chessgame:{game.pk}:{ply}"
        if services.Attempt.objects.filter(learner=learner, idempotency_key=key).exists():
            continue
        if act is None:
            act = (services.Activity.objects.filter(learner=learner, subject="chess", item_ref=f"game:{game.client_id}").first()
                   or services.Activity.objects.create(
                       learner=learner, subject="chess", skill=GAME_SKILL, mode="independent" if game.mode == "assessment" else "practice",
                       item_ref=f"game:{game.client_id}", family=f"game:{game.client_id}", session=session,
                       fresh=True, content_version=CHESS["version"], created_at=services.now(), closed_at=services.now()))
        try:
            with transaction.atomic():
                services.Attempt.objects.create(
                    learner=learner, activity=act, subject="chess", skill=GAME_SKILL, mode=act.mode, session=act.session,
                    family=act.family, response={"ply": ply, "move": game.moves[ply], "error": code}, status="incorrect",
                    correct=False, assisted=game.coached, fresh=False, misconception=mcode, idempotency_key=key,
                    rule_version="chess-coach-1", created_at=services.now())
            made += 1
        except IntegrityError:
            pass
    return made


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
        body = json.loads(request.body.decode("utf-8")[:40000])
    except (ValueError, UnicodeDecodeError):
        return HttpResponseBadRequest("bad json")
    if not isinstance(body, dict):
        return HttpResponseBadRequest("bad game")
    bot = body.get("bot")
    result = body.get("result")
    moves = body.get("moves", [])
    if bot not in BOT_IDS or result not in ("1-0", "0-1", "1/2-1/2", "*") or not isinstance(moves, list) or len(moves) > 600:
        return HttpResponseBadRequest("bad game")
    if not all(isinstance(m, str) and SAN.match(m) for m in moves):
        return HttpResponseBadRequest("bad moves")
    mode = "assessment" if body.get("mode") == "assessment" else "practice"
    try:
        mistakes = max(0, min(int(body.get("mistakes", 0) or 0), 300))
    except (TypeError, ValueError):
        mistakes = 0
    client_id = str(body.get("id", ""))[:40]
    if not client_id:
        return HttpResponseBadRequest("missing id")
    game, created = ChessGame.objects.get_or_create(
        learner=request.learner, client_id=client_id,
        defaults={"bot": bot, "mode": mode, "coached": bool(body.get("coached")) and mode == "practice",
                  "learner_color": "b" if body.get("color") == "b" else "w", "result": result,
                  "reason": str(body.get("reason", ""))[:40], "moves": moves,
                  "mistakes_flagged": mistakes, "created_at": services.now()})
    if created:
        services.award(request.learner, "chess_game", 3, f"game:{game.pk}")
    recorded = _record_game_errors(request.learner, game, body.get("errors"), learning_session_id(request))
    return JsonResponse({"saved": True, "id": game.pk, "errors_recorded": recorded})

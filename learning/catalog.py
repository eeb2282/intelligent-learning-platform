"""What each academy teaches, for menus, recommendations and dashboards."""
import json
from pathlib import Path

from domain import arabic, math as dmath, reading, writing

CHESS_FILE = Path(__file__).resolve().parents[1] / "domain" / "chess" / "puzzles.json"
CHESS = json.loads(CHESS_FILE.read_text(encoding="utf-8"))
CHESS_MOTIFS = sorted({p["motif"] for p in CHESS["puzzles"]})
CHESS_MOTIF_LABELS = {
    "arabian_mate": "Arabian mate", "back_rank": "Back-rank mate", "discovered_attack": "Discovered attack",
    "f7_attack": "Attacking f7", "fork": "Forks", "hanging_piece": "Free pieces", "king_queen_mate": "King and queen mate",
    "pawn_support": "Pawn support", "pin": "Pins", "promotion": "Promotion", "queen_bishop": "Queen and bishop",
    "skewer": "Skewers", "smothered_mate": "Smothered mate", "two_rooks": "Two-rook mate",
    "piece_moves": "How the pieces move", "capture": "Capturing", "check": "Check", "escape_check": "Escaping check",
    "castling": "Castling", "en_passant": "En passant", "stalemate": "Checkmate, not stalemate",
    "rook_mate": "King and rook mate", "ladder_mate": "Queen and rook ladder",
    "count_attackers": "Counting attackers and defenders", "good_trade": "Good trades", "pawn_fork": "Pawn forks",
    "double_attack": "Double attacks", "double_check": "Double check", "remove_defender": "Removing the defender",
    "deflection": "Deflection", "decoy": "Decoy", "anastasia_mate": "Anastasia's mate", "boden_mate": "Boden's mate",
    "epaulette_mate": "Epaulette mate", "queen_knight_mate": "Queen and knight mate", "queen_rook_mate": "Queen and rook mate",
    "rook_bishop_mate": "Rook and bishop mate", "king_pawn": "King and pawn endings", "opposition": "The opposition",
    "square_rule": "Square of the pawn", "pawn_race": "Pawn races", "breakthrough": "Pawn breakthrough",
    "rook_endgame": "Rook endings", "opening": "Opening principles",
}

# Chess opponents (original characters, levels 1-8). The roster lives in
# static/js/chess-opponents.js between JSON markers, so the browser, the worker and
# the server share one source of truth. Levels are internal settings, not Elo.
CHESS_OPPONENTS_JS = Path(__file__).resolve().parents[1] / "static" / "js" / "chess-opponents.js"


def _load_chess_opponents():
    src = CHESS_OPPONENTS_JS.read_text(encoding="utf-8")
    start, end = "/*ROSTER-JSON-START*/", "/*ROSTER-JSON-END*/"
    roster = json.loads(src[src.index(start) + len(start):src.index(end)])
    keep = ("id", "level", "name", "title", "bio", "portrait", "color", "soft", "greeting")
    return [{k: o[k] for k in keep} for o in sorted(roster, key=lambda o: o["level"])]


CHESS_OPPONENTS = _load_chess_opponents()
CHESS_OPPONENT_BY_ID = {o["id"]: o for o in CHESS_OPPONENTS}
# Games saved before the roster existed (old bots): level beaten -> unlocks, and names for records.
CHESS_LEGACY_BOTS = {"pip": (1, "Pip the Puppy"), "hoot": (2, "Professor Hoot"), "rook": (3, "Captain Rookbeard"), "nova": (4, "Robo Nova")}


def chess_opponent_name(bot_id):
    o = CHESS_OPPONENT_BY_ID.get(bot_id)
    if o:
        return o["name"]
    return CHESS_LEGACY_BOTS.get(bot_id, (0, bot_id))[1]


ARABIC_SKILLS = {
    "comprehension": "فَهْمُ الْمَقْرُوءِ",
    "vocabulary": "الْمُفْرَدَاتُ",
    "grammar": "الْقَوَاعِدُ",
    "sentence_order": "تَرْتِيبُ الْجُمْلَةِ",
    "sentence_writing": "كِتَابَةُ الْجُمْلَةِ",
}

ACADEMIES = {
    "math": {"title": "Mathematics Academy", "icon": "🔢", "url": "math_home",
             "skills": {c: s.title for c, s in dmath.SKILLS.items()}, "version": dmath.skills.CONTENT_VERSION},
    "reading": {"title": "English Reading", "icon": "📖", "url": "reading_home",
                "skills": dict(reading.SKILLS), "version": reading.CONTENT_VERSION},
    "writing": {"title": "Grammar & Creative Writing", "icon": "✏️", "url": "writing_home",
                "skills": {lesson["id"]: lesson["title"] for lesson in writing.LESSONS}, "version": writing.CONTENT_VERSION},
    "arabic": {"title": "أَكَادِيمِيَّةُ اللُّغَةِ الْعَرَبِيَّةِ", "icon": "🌙", "url": "arabic_home", "rtl": True,
               "skills": ARABIC_SKILLS, "version": arabic.CONTENT_VERSION},
    "chess": {"title": "Chess Academy", "icon": "♞", "url": "chess_home",
              "skills": {"rules": "Rules and piece movement", **{m: CHESS_MOTIF_LABELS.get(m, m.replace("_", " ").capitalize()) for m in CHESS_MOTIFS}},
              "version": CHESS["version"]},
}


def chess_item(kind, cid):
    for x in CHESS[kind]:
        if x["id"] == cid:
            return x
    return None


def chess_public(item):
    """Browser-safe view of a puzzle or lesson: no accepted-answer list."""
    return {k: v for k, v in item.items() if k not in ("accept", "solution_san", "explain")}

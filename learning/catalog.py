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
}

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

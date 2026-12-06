"""Chess Academy curriculum: six stages (Pawn to King) for learners aged 6 to 12.

Units follow docs/CURRICULUM_CONTRACT.md. For chess, "grade" holds the stage (1..6)
and unit ids are CH-S<stage>-U<nn>. Refs point at lessons and puzzles in
domain/chess/puzzles_src.json (answers are computed into puzzles.json by
scripts/verify_chess_content.js). Every lesson and puzzle appears in exactly one
unit; a learner moves on to the next stage only after mastering the current one.
"""
import json
from pathlib import Path

STATUS = "unreviewed-original"

STAGES = {1: "Pawn", 2: "Knight", 3: "Bishop", 4: "Rook", 5: "Queen", 6: "King"}

SOURCE = Path(__file__).with_name("puzzles_src.json")
_DATA = json.loads(SOURCE.read_text(encoding="utf-8"))
LESSON_IDS = tuple(x["id"] for x in _DATA["lessons"])
PUZZLE_IDS = tuple(x["id"] for x in _DATA["puzzles"])


def _p(*nums):
    return ["P%d" % n for n in nums]


def _r(a, b):
    return list(range(a, b + 1))


# (stage, strand, title, summary, lesson ids, puzzle ids) in teaching order.
_UNITS = [
    # Stage 1: Pawn - pieces and moves
    (1, "Rules", "Rooks and bishops", "Learn how rooks slide in straight lines and bishops slide on diagonals.",
     ["L1", "L2"], _p(25, 26, 27, 28)),
    (1, "Rules", "Knights, queens and kings", "Jump like a knight, glide like a queen and step like a king.",
     ["L3", "L4", "L10"], _p(29, 30, 31, 45, 32, 33, 46)),
    (1, "Rules", "Pawns and promotion", "Move and capture with pawns, and turn a pawn into a new queen.",
     ["L9", "L13"], _p(34, 50, 35, 36, 21, 49)),
    (1, "Rules", "Check!", "Attack the enemy king with every kind of piece, safely.",
     ["L11"], _p(37, 38, 39, 40, 47, 48, 51)),
    (1, "Rules", "Escaping check", "Get out of check by moving, blocking or capturing.",
     ["L12"], _p(41, 42, 43, 44, 52, 53)),
    # Stage 2: Knight - special rules and mate basics
    (2, "Rules", "Castling", "Castle on both sides and learn when castling is not allowed.",
     ["L6", "L14"], _p(54, 55, 56, 57, 58, 59)),
    (2, "Rules", "En passant", "Capture a pawn that jumps two squares past yours.",
     ["L5"], _p(60, 61, 62)),
    (2, "Checkmate", "Checkmate or stalemate?", "Tell checkmate from stalemate and always choose the win.",
     ["L8", "L15"], _p(63, 70, 71, 7)),
    (2, "Checkmate", "King and queen mates", "Team up your king and queen to checkmate.",
     ["L16"], _p(2, 12, 69)),
    (2, "Checkmate", "Rook mates and ladders", "Checkmate with a rook and king, two rooks, or a queen and rook.",
     ["L17"], _p(64, 73, 74, 6, 14, 65, 66, 72)),
    (2, "Checkmate", "The back rank", "Use a king trapped behind its own pawns.",
     ["L18"], _p(1, 5, 17, 22, 67, 68)),
    # Stage 3: Bishop - winning material
    (3, "Tactics", "What pieces are worth", "Count points and make trades that win value.",
     ["L19", "L22"], _p(82, 83, 84, 85, 86)),
    (3, "Tactics", "Free pieces", "Spot pieces that nobody protects and take them.",
     ["L20"], _p(10, 16, 75, 76, 77, 78, 79)),
    (3, "Tactics", "Attackers and defenders", "Count attackers and defenders before you capture.",
     ["L21"], _p(80, 81)),
    (3, "Tactics", "Knight forks", "Jump your knight onto a square that attacks two pieces.",
     ["L23"], _p(9, 23, 87, 88, 89, 90, 91)),
    (3, "Tactics", "Pawn forks", "Use one small pawn to attack two big pieces.",
     ["L24"], _p(15, 92, 93)),
    (3, "Tactics", "Double attacks", "Attack two things at once with queens, rooks and bishops.",
     ["L25"], _p(13, 94, 95, 96, 97, 98)),
    # Stage 4: Rook - tactics
    (4, "Tactics", "Pins", "Freeze an enemy piece in front of a more valuable one.",
     ["L26"], _p(20, *_r(99, 103))),
    (4, "Tactics", "Skewers", "Attack a big piece and win the one hiding behind it.",
     ["L27"], _p(11, *_r(104, 108))),
    (4, "Tactics", "Discovered attacks", "Move one piece to uncover an attack by another.",
     ["L28"], _p(19, *_r(109, 113))),
    (4, "Tactics", "Double check", "Give check with two pieces at once.",
     ["L29"], _p(114, 115, 116)),
    (4, "Tactics", "Removing the defender", "Capture the guard, then win what it was guarding.",
     ["L30"], _p(117, 118, 119)),
    (4, "Tactics", "Deflection and decoy", "Lure enemy pieces away from their jobs or onto bad squares.",
     ["L31", "L32"], _p(*_r(120, 125))),
    # Stage 5: Queen - mating patterns
    (5, "Checkmate", "Smothered mate", "Checkmate a king that is boxed in by its own pieces.",
     ["L33"], _p(3, *_r(126, 130))),
    (5, "Checkmate", "Knight and rook patterns", "The Arabian mate and Anastasia's mate.",
     ["L34", "L35"], _p(8, *_r(131, 135))),
    (5, "Checkmate", "Bishop patterns", "Boden's mate and other bishop finishes.",
     ["L36"], _p(136, 137, 148, 149)),
    (5, "Checkmate", "Epaulettes and back-rank combinations", "Use the king's own pieces against it.",
     ["L37", "L38"], _p(*_r(138, 142))),
    (5, "Checkmate", "The queen and her helpers", "Mate with the queen supported by a bishop, knight, rook or pawn.",
     ["L39"], _p(4, 18, 24, 143, 144, 145, 146, 147, 150)),
    # Stage 6: King - endgames and strategy
    (6, "Endgames", "King and pawn endings", "Use your king and the opposition to promote a pawn.",
     ["L40", "L41"], _p(*_r(151, 159), 163)),
    (6, "Endgames", "Pawn races", "Use the square of the pawn and win promotion races.",
     ["L42"], _p(160, 161, 162, *_r(164, 168))),
    (6, "Endgames", "Rook endings", "Activate your rook, cut off the king and stop passed pawns.",
     ["L43", "L44"], _p(*_r(169, 174))),
    (6, "Openings", "Opening principles", "Control the centre, develop your pieces and castle early.",
     ["L7", "L45"], _p(*_r(175, 180))),
]


def _build():
    out, count = [], {}
    for stage, strand, title, summary, lessons, puzzles in _UNITS:
        count[stage] = count.get(stage, 0) + 1
        out.append({
            "id": "CH-S%d-U%02d" % (stage, count[stage]),
            "grade": stage,
            "strand": strand,
            "title": title,
            "summary": summary,
            "refs": ["lesson:" + x for x in lessons] + ["puzzle:" + x for x in puzzles],
        })
    return out


CURRICULUM = _build()


def unit_of(ref):
    """The unit that contains a ref such as 'puzzle:P12' (or None)."""
    for u in CURRICULUM:
        if ref in u["refs"]:
            return u
    return None

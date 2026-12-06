import json
import re
import unittest
from collections import Counter
from pathlib import Path

import domain  # noqa: F401
from domain.chess import curriculum as C

DATA = json.loads((Path(__file__).resolve().parents[1] / "domain" / "chess" / "puzzles.json").read_text(encoding="utf-8"))
STRANDS = {"Rules", "Checkmate", "Tactics", "Endgames", "Openings"}


def items():
    for kind, prefix in (("lessons", "lesson"), ("puzzles", "puzzle")):
        for x in DATA[kind]:
            yield prefix + ":" + x["id"], x


class ChessContent(unittest.TestCase):
    def test_ids_unique(self):
        ids = [x["id"] for k in ("lessons", "puzzles") for x in DATA[k]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_accept_lists_and_fields(self):
        for ref, x in items():
            self.assertTrue(x["accept"], ref)
            self.assertEqual(len(x["accept"]), len(x["solution_san"]), ref)
            self.assertIn(x["goal"], ("reach", "mate1", "win"), ref)
            self.assertIn(x.get("level"), range(1, 7), ref)
            if x["goal"] == "reach":
                self.assertTrue(x["targets"], ref)
            for field in ("title", "fen", "hint", "explain"):
                self.assertTrue(x.get(field), (ref, field))
        for x in DATA["puzzles"]:
            self.assertTrue(x.get("motif"), x["id"])
        for x in DATA["lessons"]:
            self.assertTrue(x.get("text") and x.get("task"), x["id"])

    def test_generated_file_matches_source(self):
        src = json.loads(C.SOURCE.read_text(encoding="utf-8"))
        for kind in ("lessons", "puzzles"):
            self.assertEqual([x["id"] for x in src[kind]], [x["id"] for x in DATA[kind]], kind)
            for a, b in zip(src[kind], DATA[kind]):
                self.assertEqual(a["fen"], b["fen"], a["id"])


class ChessCurriculum(unittest.TestCase):
    def test_stages(self):
        from domain.curriculum import CHESS_STAGES
        self.assertEqual(C.STAGES, {1: "Pawn", 2: "Knight", 3: "Bishop", 4: "Rook", 5: "Queen", 6: "King"})
        self.assertEqual(C.STAGES, CHESS_STAGES)

    def test_unit_format(self):
        ids = [u["id"] for u in C.CURRICULUM]
        self.assertEqual(len(ids), len(set(ids)))
        per_stage = Counter(u["grade"] for u in C.CURRICULUM)
        self.assertEqual(sorted(per_stage), [1, 2, 3, 4, 5, 6])
        for stage, n in per_stage.items():
            self.assertTrue(4 <= n <= 6, (stage, n))
        for u in C.CURRICULUM:
            self.assertRegex(u["id"], r"^CH-S[1-6]-U\d\d$")
            self.assertEqual(int(re.match(r"CH-S(\d)", u["id"]).group(1)), u["grade"])
            self.assertIn(u["strand"], STRANDS)
            self.assertTrue(u["title"] and u["summary"] and u["refs"], u["id"])
            kinds = [r.split(":")[0] for r in u["refs"]]
            self.assertEqual(kinds, sorted(kinds), u["id"])  # lessons before puzzles

    def test_refs_exist_and_match_stage(self):
        known = dict(items())
        for u in C.CURRICULUM:
            for r in u["refs"]:
                self.assertIn(r, known, (u["id"], r))
                self.assertEqual(known[r]["level"], u["grade"], (u["id"], r))

    def test_every_item_exactly_once(self):
        seen = Counter(r for u in C.CURRICULUM for r in u["refs"])
        known = set(dict(items()))
        self.assertEqual(set(seen), known)
        self.assertEqual([r for r, n in seen.items() if n != 1], [])

    def test_each_stage_has_lessons_and_puzzles(self):
        for stage in range(1, 7):
            lessons = [x for x in DATA["lessons"] if x["level"] == stage]
            puzzles = [x for x in DATA["puzzles"] if x["level"] == stage]
            self.assertTrue(lessons, stage)
            self.assertGreaterEqual(len(puzzles), 25, stage)

    def test_shared_validator_accepts_chess(self):
        from domain import curriculum
        curriculum.units.cache_clear()
        self.assertEqual([p for p in curriculum.validate() if p.startswith("chess")], [])


if __name__ == "__main__":
    unittest.main()

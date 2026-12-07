"""Check grammar drill-bank modules.

    python3 scripts/drill_bank_check.py g3          # one grade
    python3 scripts/drill_bank_check.py --all
"""
import importlib
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from domain.writing import drills  # noqa: E402


def check_module(name):
    grade = int(name[1:])
    mod = importlib.import_module(f"domain.writing.drill_bank.{name}")
    problems = []
    ids = Counter(d["id"] for d in drills.DRILLS)
    prompts = Counter((d["prompt"].strip().lower(), tuple(o.lower() for o in d["options"])) for d in drills.DRILLS)
    pos = Counter()
    topics = Counter()
    for d in mod.DRILLS:
        t = f"{name}/{d['id']}"
        if not re.fullmatch(rf"D{grade}\d{{3}}", d["id"]):
            problems.append(f"{t}: id must be D{grade}NNN")
        if ids[d["id"]] > 1:
            problems.append(f"{t}: duplicate id")
        if prompts[(d["prompt"].strip().lower(), tuple(o.lower() for o in d["options"]))] > 1:
            problems.append(f"{t}: duplicate item")
        if d["grade"] != grade:
            problems.append(f"{t}: grade must be {grade}")
        if d["topic"] not in mod.TOPIC_NOTES:
            problems.append(f"{t}: topic '{d['topic']}' has no TOPIC_NOTES entry")
        if not 2 <= len(d["options"]) <= 4 or len({o.strip().lower() for o in d["options"]}) != len(d["options"]):
            problems.append(f"{t}: need 2-4 unique options")
        if not 0 <= d["answer"] < len(d["options"]):
            problems.append(f"{t}: answer index out of range")
        if not d["explain"].strip() or not d["prompt"].strip():
            problems.append(f"{t}: prompt and explain are required")
        pos[d["answer"]] += 1
        topics[d["topic"]] += 1
    for topic, n in topics.items():
        if n < 10:
            problems.append(f"{name}: topic '{topic}' has only {n} drills (need at least 10 for practice plus fresh checks)")
    for topic, note in mod.TOPIC_NOTES.items():
        if not note.get("rule") or len(note.get("examples", [])) < 2:
            problems.append(f"{name}: TOPIC_NOTES['{topic}'] needs a rule and at least 2 examples")
    total = sum(pos.values())
    if total and pos.most_common(1)[0][1] / total > 0.4:
        problems.append(f"{name}: answer positions too uneven {dict(pos)}")
    mine = {d["id"] for d in mod.DRILLS}
    covered = Counter()
    for u in mod.UNITS:
        if not re.fullmatch(rf"WR-G{grade}-G\d\d", u["id"]) or u["grade"] != grade:
            problems.append(f"{name}: bad unit id/grade {u['id']}")
        for r in u["refs"]:
            covered[r] += 1
            if not r.startswith("drill:") or r[6:] not in mine:
                problems.append(f"{name}: unit {u['id']} ref {r} is not a drill in this module")
    for did in mine:
        if covered[f"drill:{did}"] != 1:
            problems.append(f"{name}: {did} must be in exactly one unit")
    print(f"{name}: {len(mod.DRILLS)} drills, {len(topics)} topics {dict(topics)}, {len(mod.UNITS)} units, "
          f"answer positions {dict(sorted(pos.items()))}, {len(problems)} problems")
    return problems


def main(argv):
    names = [a for a in argv if not a.startswith("--")]
    if "--all" in argv:
        names = sorted(p.stem for p in (ROOT / "domain" / "writing" / "drill_bank").glob("g*.py") if p.stem[1:].isdigit())
    problems = []
    for n in names:
        problems += check_module(n)
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

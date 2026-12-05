"""Check reading-bank modules and print every question beside its evidence sentences.

    python3 scripts/reading_bank_check.py g1a            # check one module, list problems
    python3 scripts/reading_bank_check.py g1a --show     # also print questions with their evidence
    python3 scripts/reading_bank_check.py --all          # check every bank module

Exit status 1 if any problem is found.
"""
import importlib
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from domain.reading import content  # noqa: E402

WORDS = {1: (25, 80), 2: (50, 130), 3: (110, 220), 4: (160, 300), 5: (230, 400), 6: (280, 480)}
QUESTIONS = {1: (3, 4), 2: (3, 5), 3: (4, 5), 4: (4, 6), 5: (5, 6), 6: (5, 6)}
OPTIONS = {1: (3, 3), 2: (3, 3), 3: (3, 4), 4: (3, 4), 5: (4, 4), 6: (4, 4)}
BAND = {1: "A", 2: "A", 3: "B", 4: "B", 5: "C", 6: "C"}
GENRES = {"fiction", "informational", "poem", "letter", "instructions", "biography", "persuasive", "play", "news",
          "fable", "myth", "diary", "interview", "recipe", "review", "advertisement", "email", "speech"}


def words(p):
    return sum(len(s.split()) for _, s in content.sentences(p))


def check_module(name, show=False):
    m = re.fullmatch(r"g([1-6])([a-z])", name)
    if not m:
        return [f"{name}: module name must look like g1a"]
    grade, part = int(m.group(1)), m.group(2)
    mod = importlib.import_module(f"domain.reading.bank.{name}")
    problems = []
    all_ids = Counter(p["id"] for p in content.PASSAGES)
    all_titles = Counter(p["title"].strip().lower() for p in content.PASSAGES)
    answer_pos = Counter()
    pids = []
    for p in mod.PASSAGES:
        pid = p["id"]
        pids.append(pid)
        tag = f"{name}/{pid}"
        if not re.fullmatch(rf"R{grade}{part}\d\d", pid):
            problems.append(f"{tag}: id must be R{grade}{part}NN")
        if all_ids[pid] > 1:
            problems.append(f"{tag}: duplicate id")
        if all_titles[p["title"].strip().lower()] > 1:
            problems.append(f"{tag}: duplicate title '{p['title']}'")
        if p.get("grade") != grade or p["band"] != BAND[grade]:
            problems.append(f"{tag}: grade/band must be {grade}/{BAND[grade]}")
        if p["genre"] not in GENRES:
            problems.append(f"{tag}: unknown genre {p['genre']}")
        if p["role"] not in ("practice", "transfer"):
            problems.append(f"{tag}: role must be practice or transfer")
        w = words(p)
        lo, hi = WORDS[grade]
        if not lo <= w <= hi:
            problems.append(f"{tag}: {w} words (grade {grade} needs {lo}-{hi})")
        sents = content.sentences(p)
        qs = p["questions"]
        qlo, qhi = QUESTIONS[grade]
        if not qlo <= len(qs) <= qhi:
            problems.append(f"{tag}: {len(qs)} questions (needs {qlo}-{qhi})")
        if not 2 <= len(p["glossary"]) <= 3:
            problems.append(f"{tag}: glossary needs 2-3 entries")
        qids = set()
        for q in qs:
            qt = f"{tag}/{q['id']}"
            if not q["id"].startswith(pid + "q") or q["id"] in qids:
                problems.append(f"{qt}: question id must be {pid}q<n> and unique")
            qids.add(q["id"])
            if q["skill"] not in content.SKILLS:
                problems.append(f"{qt}: unknown skill {q['skill']}")
            olo, ohi = OPTIONS[grade]
            if not olo <= len(q["options"]) <= ohi:
                problems.append(f"{qt}: {len(q['options'])} options (needs {olo}-{ohi})")
            if len({o.strip().lower() for o in q["options"]}) != len(q["options"]):
                problems.append(f"{qt}: options not unique")
            if not 0 <= q["answer"] < len(q["options"]):
                problems.append(f"{qt}: answer index out of range")
            answer_pos[q["answer"]] += 1
            if not q["evidence"] or not all(0 <= i < len(sents) for i in q["evidence"]):
                problems.append(f"{qt}: evidence indices out of range (0-{len(sents) - 1})")
            if q["need_evidence"] != (grade >= 3):
                problems.append(f"{qt}: need_evidence must be {grade >= 3}")
            if show:
                print(f"\n{qt} [{q['skill']}] {q['prompt']}")
                for i, o in enumerate(q["options"]):
                    print(f"   {'*' if i == q['answer'] else ' '} {o}")
                for i in q["evidence"]:
                    if 0 <= i < len(sents):
                        print(f"   [{i}] {sents[i][1]}")
    total = sum(answer_pos.values())
    if total >= 20:
        top_pos, top_n = answer_pos.most_common(1)[0]
        if top_n / total > 0.4:
            problems.append(f"{name}: {top_n}/{total} correct answers are option {top_pos}; vary the position")
    roles = Counter(p["role"] for p in mod.PASSAGES)
    if mod.PASSAGES and (roles["practice"] < len(mod.PASSAGES) * 0.4 or roles["transfer"] < len(mod.PASSAGES) * 0.25):
        problems.append(f"{name}: roles {dict(roles)}; aim for about 60% practice, 40% transfer")
    covered = Counter()
    for u in mod.UNITS:
        if not re.fullmatch(rf"RE-G{grade}-{part.upper()}\d\d", u["id"]):
            problems.append(f"{name}: unit id {u['id']} must be RE-G{grade}-{part.upper()}NN")
        if u["grade"] != grade:
            problems.append(f"{name}: unit {u['id']} grade must be {grade}")
        for r in u["refs"]:
            covered[r] += 1
            if not r.startswith("passage:") or r[8:] not in pids:
                problems.append(f"{name}: unit {u['id']} ref {r} is not a passage in this module")
    for pid in pids:
        if covered[f"passage:{pid}"] != 1:
            problems.append(f"{name}: {pid} must be in exactly one unit (found {covered[f'passage:{pid}']})")
    print(f"{name}: {len(pids)} passages, {len(mod.UNITS)} units, {sum(len(p['questions']) for p in mod.PASSAGES)} questions, "
          f"answer positions {dict(sorted(answer_pos.items()))}, {len(problems)} problems")
    return problems


def main(argv):
    show = "--show" in argv
    names = [a for a in argv if not a.startswith("--")]
    if "--all" in argv:
        names = sorted(p.stem for p in (ROOT / "domain" / "reading" / "bank").glob("g[1-6][a-z].py"))
    problems = []
    for n in names:
        problems += check_module(n, show)
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

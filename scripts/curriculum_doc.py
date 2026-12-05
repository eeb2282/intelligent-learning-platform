"""Write docs/CURRICULUM.md: the full Grade 1-6 scope and sequence, generated from the content itself.

    python3 scripts/curriculum_doc.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from domain import curriculum  # noqa: E402

NAMES = {"math": "Mathematics", "reading": "English Reading", "writing": "Grammar & Creative Writing",
         "arabic": "Arabic (MSA)", "chess": "Chess"}
KIND = {"skill": "skills", "passage": "passages", "lesson": "lessons", "drill": "drills", "letter": "letters",
        "text": "texts", "vocab": "words", "grammar": "grammar items", "order": "sentence puzzles",
        "write": "writing prompts", "puzzle": "puzzles"}


def describe(refs):
    counts = {}
    for r in refs:
        k = r.split(":")[0]
        counts[k] = counts.get(k, 0) + 1
    return ", ".join(f"{n} {KIND.get(k, k)}" for k, n in counts.items())


def main():
    out = ["# Curriculum: scope and sequence (Grade 1 to 6)", "",
           "Generated from the content by `scripts/curriculum_doc.py`. Do not edit by hand.", "",
           "Status: original, **unreviewed** content. Alignment with the Jordanian curriculum (Arabic) and international",
           "primary standards (maths, English) is by outcome and sequence; no textbook text is copied.", ""]
    c = curriculum.counts()
    out += ["| Academy | Units | Activities | Grades |", "|---|---|---|---|"]
    for a in curriculum.ACADEMIES:
        g = c[a]["grades"]
        out.append(f"| {NAMES[a]} | {c[a]['units']} | {c[a]['refs']} | {g[0]}–{g[-1]} |" if g else f"| {NAMES[a]} | 0 | 0 | - |")
    problems = curriculum.validate()
    out += ["", f"Structural check: {'passed' if not problems else str(len(problems)) + ' problems'}.", ""]
    for a in curriculum.ACADEMIES:
        word = "Stage" if a == "chess" else "Grade"
        out += [f"## {NAMES[a]}", ""]
        for grade, units in sorted(curriculum.by_grade(a).items()):
            label = f"{word} {grade}" + (f" ({curriculum.CHESS_STAGES[grade]})" if a == "chess" else "")
            out += [f"### {label}", "", "| Unit | Strand | Title | Contents |", "|---|---|---|---|"]
            for u in units:
                title = u["title"] + (f" ({u['title_en']})" if u.get("title_en") else "")
                out.append(f"| {u['id']} | {u.get('strand', '')} | {title} | {describe(u['refs'])} |")
            out.append("")
    (ROOT / "docs" / "CURRICULUM.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote docs/CURRICULUM.md;", "problems:" if problems else "no problems", *problems[:20], sep="\n")


if __name__ == "__main__":
    main()

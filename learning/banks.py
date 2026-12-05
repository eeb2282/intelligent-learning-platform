"""Item banks for topic practice with mastery gates (Charter mastery rule).

A bank is a pool of multiple-choice items grouped by (level, topic): English grammar drills by grade,
Arabic grammar and spelling items by level. Practice on a topic runs in phases:

1. learn: the rule and worked examples (when the content has them);
2. practice: items with feedback and explanations (assisted: never counts as mastery);
3. check: "check myself" items, one try each, always NEW items (fresh families);
   mastery = REQUIRED_CLEAN correct in a row across REQUIRED_SESSIONS sessions (domain.mastery);
4. delayed: a memory check from the review queue, a week or more later, on another new item.

Each item is its own family, so a repeated item never counts towards mastery.
"""
import hashlib
from dataclasses import dataclass

PRACTICE_CORRECT_BEFORE_CHECK = 3  # correct practice answers before "check myself" starts
MIN_POOL = 6  # a topic needs this many items to support practice plus fresh checks; smaller ones are quick warm-ups


@dataclass(frozen=True)
class Bank:
    key: str          # "drill" or "argrammar"
    subject: str      # Attempt.subject
    rtl: bool
    level_word: str   # "Grade" / "المستوى"

    def items(self):
        if self.key == "drill":
            from domain.writing import drills
            return drills.DRILLS
        from domain import arabic
        return arabic.GRAMMAR

    def level_of(self, item):
        return item.get("grade") if self.key == "drill" else item.get("level", 1)

    def text(self, item):
        """(prompt, options, answer, explanation) in a common shape."""
        if self.key == "drill":
            return item["prompt"], item["options"], item["answer"], item.get("explain", "")
        return item["q"], item["options"], item["answer"], item.get("explain", "") or item.get("explanation", "")

    def pool(self, level, topic):
        return [x for x in self.items() if self.level_of(x) == level and x.get("topic") == topic]

    def topics(self, level):
        """Topics at a level that have enough items to be practised to mastery."""
        seen = []
        for x in self.items():
            if self.level_of(x) == level and x.get("topic") and x["topic"] not in seen:
                seen.append(x["topic"])
        return [t for t in seen if len(self.pool(level, t)) >= MIN_POOL]

    def notes(self, level, topic):
        if self.key == "drill":
            from domain.writing import drills
            return getattr(drills, "TOPIC_NOTES", {}).get((level, topic))
        from domain import arabic
        return getattr(arabic, "GRAMMAR_NOTES", {}).get((level, topic))

    @staticmethod
    def topic_id(topic):
        """Short stable id for a topic (skills are stored in a 40-character field)."""
        return hashlib.sha1(topic.encode("utf-8")).hexdigest()[:10]

    def topic_from_id(self, level, tid):
        return next((t for t in self.topics(level) if self.topic_id(t) == tid), None)

    def skill(self, level, topic):
        return f"{self.key}:{level}:{self.topic_id(topic)}"

    def item_ref(self, item):
        return ("D:" if self.key == "drill" else "G:") + item["id"]

    def card_key(self, level, topic):
        return f"bank:{self.key}:{level}:{self.topic_id(topic)}"

    def find(self, item_id):
        return next((x for x in self.items() if x["id"] == item_id), None)


BANKS = {
    "drill": Bank("drill", "writing", False, "Grade"),
    "argrammar": Bank("argrammar", "arabic", True, "الْمُسْتَوَى"),
}

# Curriculum ref kind -> bank
REF_BANK = {("writing", "drill"): "drill", ("arabic", "grammar"): "argrammar"}


def topic_of_ref(academy, ref):
    """(bank, level, topic) for a drill/grammar ref, or None."""
    kind, _, rid = ref.partition(":")
    bank_key = REF_BANK.get((academy, kind))
    if not bank_key:
        return None
    bank = BANKS[bank_key]
    item = bank.find(rid)
    if not item or not item.get("topic"):
        return None
    level = bank.level_of(item)
    if len(bank.pool(level, item["topic"])) < MIN_POOL:
        return None  # warm-up item: answered once, not mastery-gated
    return bank_key, level, item["topic"]

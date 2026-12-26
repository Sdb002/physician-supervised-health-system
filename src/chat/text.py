"""Text as the plan assistant compares it: one form for a patient's question
and for every name it is looked up against.

English is compared word by word, each word reduced to its singular
("potatoes" is "potato"). Bangla is compared from the start of a word, since
a Bangla noun takes its case and article as a suffix (মাছের, মাছটা are মাছ),
but only with a known suffix after it, so আম (mango) is not found in আমার (my)
and চা (tea) not in চার (four).
"""

import re
import unicodedata
from dataclasses import dataclass

# zero-width (non-)joiners: typed or not, the same word
_JOINERS = dict.fromkeys(map(ord, "‌‍"), None)
_NOT_A_LETTER = re.compile(r"[^0-9a-zঀ-৿]+")


def normalize(text: str) -> str:
    """Lower case, Bangla in one Unicode form, everything but letters and
    digits a single space."""
    text = unicodedata.normalize("NFC", text).translate(_JOINERS).casefold()
    return " ".join(_NOT_A_LETTER.sub(" ", text).split())


def stem(word: str) -> str:
    """An English word in its singular. Bangla is left as it is."""
    if not word.isascii() or len(word) <= 3:
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith(("oes", "shes", "ches", "xes", "sses")):
        return word[:-2]
    if word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def _nfc(words: tuple[str, ...]) -> frozenset[str]:
    return frozenset(unicodedata.normalize("NFC", w) for w in words)


# what may follow a Bangla word and leave it the same word: case endings,
# the articles, the plural. A short word (two letters or fewer: মাছ, ডাল, চা)
# takes only the unmistakable ones, as a longer ending often makes another
# word of it (চা + ই is চাই, "want").
_SHORT_WORD_SUFFIXES = _nfc(("ের", "এর", "য়ের", "টা", "টি", "টুকু", "গুলো", "গুলি"))
_SUFFIXES = _SHORT_WORD_SUFFIXES | _nfc(("র", "ে", "ও", "ই", "কে", "তে", "য়", "রা", "দের"))


def _letters(word: str) -> int:
    """Letters, not the vowel signs and marks written with them."""
    return sum(1 for ch in word if not unicodedata.category(ch).startswith("M"))


@dataclass(frozen=True)
class Phrase:
    """A name or a word as it is looked for: English as its words' stems,
    Bangla as written (normalized)."""
    text: str
    words: tuple[str, ...]  # the stems, English only

    @property
    def is_english(self) -> bool:
        return bool(self.words)


def phrase(text: str) -> Phrase | None:
    norm = normalize(text)
    if not norm:
        return None
    if norm.isascii():
        return Phrase(norm, tuple(stem(w) for w in norm.split()))
    return Phrase(norm, ())


@dataclass(frozen=True)
class Question:
    """A question made ready for looking things up in it."""
    text: str                                   # normalized
    words: tuple[tuple[str, int, int], ...]     # (stem, start, end) for each word

    @property
    def stems(self) -> list[str]:
        return [w for w, _, _ in self.words]


def question(text: str) -> Question:
    norm = normalize(text)
    words = tuple((stem(m.group()), m.start(), m.end()) for m in re.finditer(r"\S+", norm))
    return Question(norm, words)


def find(p: Phrase, q: Question) -> list[tuple[int, int]]:
    """Where a phrase occurs in a question, as (start, end) in its text."""
    spans = []
    if p.is_english:
        n = len(p.words)
        stems = q.stems
        for i in range(len(stems) - n + 1):
            if tuple(stems[i:i + n]) == p.words:
                spans.append((q.words[i][1], q.words[i + n - 1][2]))
        return spans
    last_word = p.text.rsplit(" ", 1)[-1]
    allowed = _SHORT_WORD_SUFFIXES if _letters(last_word) <= 2 else _SUFFIXES
    start = q.text.find(p.text)
    while start != -1:
        end = start + len(p.text)
        word_end = q.text.find(" ", end)
        word_end = len(q.text) if word_end == -1 else word_end
        rest = q.text[end:word_end]
        if (start == 0 or q.text[start - 1] == " ") and (not rest or rest in allowed):
            spans.append((start, word_end))
        start = q.text.find(p.text, start + 1)
    return spans


def has_any(q: Question, phrases: tuple[Phrase, ...]) -> bool:
    return any(find(p, q) for p in phrases)


def phrases(*texts: str) -> tuple[Phrase, ...]:
    return tuple(p for p in map(phrase, texts) if p is not None)

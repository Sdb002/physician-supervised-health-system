"""What a patient can name in a question, and finding it there.

Subjects come from the datasets, not from any one plan: every dish, every
everyday food (src.diet.excluded_foods.everyday_foods: the rice cultivars are
one "Rice"), every exercise, and the kinds of food and exercise a patient
asks about as a whole ("fish", "sweets", "walking"). A question is matched
against their names in English and Bangla, the romanized local names the
food table gives some rows ("Lau", "Ilish"), and a short list of romanized
and everyday Bangla words written for this project (_KINDS, _ALSO_CALLED;
unreviewed). Where two names overlap the longer one wins: "beef curry" is the
dish, "beef" the food.
"""

from dataclasses import dataclass, field, replace
from functools import lru_cache

from src.chat.text import Phrase, Question, find, phrase, question
from src.diet.excluded_foods import everyday_foods
from src.diet.food_db import display_name, food_index, load_foods
from src.diet.recipe import load_recipes
from src.lifestyle.exercise_db import load_exercises

MAX_MENTIONS = 3


@dataclass(frozen=True)
class Subject:
    """Something a patient can ask about, with what identifies it in a plan."""
    key: str            # "dish:BDR-048", "food:F234", "exercise:EX004", "kind:fish"
    kind: str           # dish | food | exercise | food_kind | exercise_kind
    name_en: str
    name_bn: str
    food_ids: frozenset = frozenset()       # food-table rows it is
    recipe_ids: frozenset = frozenset()     # a dish: itself
    exercise_ids: frozenset = frozenset()   # an exercise, or every exercise of a kind
    categories: frozenset = frozenset()     # a kind of food: recipe categories
    food_groups: frozenset = frozenset()    # a kind of food: food-table groups
    dish_words: tuple = ()                  # words that put a dish under it by name
    restriction_tags: frozenset = frozenset()  # a kind of food: the tags of the restrictions it falls under

    def as_dict(self) -> dict:
        return {"key": self.key, "kind": self.kind, "name_en": self.name_en, "name_bn": self.name_bn}


# Kinds of food, as a patient names them: key, English, Bangla, the words
# (English, romanized Bangla, Bangla), recipe categories, food-table groups,
# and the restriction tags that leave the whole kind out.
_KINDS = (
    ("fish", "Fish", "মাছ", ("fish", "mach", "maach", "machh", "মাছ"),
     ("Fish",), ("fish",), ("contains_fish",)),
    ("meat", "Meat", "মাংস", ("meat", "mangsho", "mangso", "mansho", "gosht", "মাংস", "গোশত"),
     ("Meat",), ("meat",), ("contains_meat",)),
    ("egg", "Eggs", "ডিম", ("egg", "dim", "ডিম"), ("Egg",), ("egg",), ("contains_egg",)),
    ("milk", "Milk", "দুধ", ("milk", "dudh", "dairy", "দুধ"), (), ("dairy",), ("contains_dairy",)),
    ("sweet", "Sweets", "মিষ্টি", ("sweet", "dessert", "misti", "mishti", "মিষ্টি", "মিষ্টান্ন"),
     ("Sweet",), ("sweet",), ()),
    ("fruit", "Fruit", "ফল", ("fruit", "fol", "phol", "ফল", "ফলমূল"), (), ("fruit",), ()),
    ("vegetable", "Vegetables", "সবজি",
     ("vegetable", "veg", "sobji", "shobji", "sabji", "torkari", "tarkari", "সবজি", "তরকারি"),
     ("Vegetable",), ("vegetable",), ()),
    ("leafy", "Leafy greens", "শাক", ("leafy", "shak", "saag", "sag", "শাক"), ("Leafy Green",), (), ()),
    ("dal", "Dal", "ডাল", ("dal", "daal", "dhal", "lentil", "ডাল"), ("Dal",), ("legume",), ()),
    ("rice", "Rice", "ভাত", ("rice", "bhat", "bhaat", "vat", "chal", "ভাত", "চাল"), ("Rice & Grain",), (), ()),
    ("bread", "Ruti and bread", "রুটি",
     ("bread", "flatbread", "ruti", "roti", "porota", "paratha", "রুটি", "পরোটা"), ("Bread & Pitha",), (), ()),
    ("bhorta", "Bhorta", "ভর্তা", ("bhorta", "vorta", "ভর্তা"), ("Bhorta",), (), ()),
    ("tea", "Tea", "চা", ("tea", "cha", "চা"), (), (), ()),
)

# Kinds of exercise: key, English, Bangla, the words, and words in the
# exercises' English names that make one of the kind.
_EXERCISE_KINDS = (
    ("walking", "Walking", "হাঁটা", ("walk", "walking", "hata", "hanta", "হাঁটা", "হাঁটব"), ("walk", "walking")),
    ("stretching", "Stretching", "স্ট্রেচিং", ("stretch", "stretching", "স্ট্রেচ", "স্ট্রেচিং"), ("stretch",)),
    ("yoga", "Yoga", "যোগব্যায়াম", ("yoga", "যোগব্যায়াম", "ইয়োগা"), ("yoga",)),
    ("running", "Running", "দৌড়", ("run", "running", "jog", "jogging", "dour", "দৌড়"), ("run", "running", "jog", "jogging")),
    ("cycling", "Cycling", "সাইকেল চালানো", ("cycle", "cycling", "bicycle", "সাইকেল"), ("cycling", "bicycle", "cycle")),
    ("swimming", "Swimming", "সাঁতার", ("swim", "swimming", "satar", "সাঁতার"), ("swim", "swimming")),
)

# Other names for a food or dish, by the English name it is listed under in
# the datasets: romanized Bangla as typed on an English keyboard, and
# everyday Bangla the table's Bangla names leave out (আলু for গোল আলু).
_ALSO_CALLED = {
    "potato": ("alu", "aloo", "আলু"),
    "beef": ("gorur mangsho", "gorur mangso", "gorur", "goru", "গরু"),
    "goat meat": ("khasir mangsho", "khasi", "khashi", "khasir", "খাসি"),
    "chicken": ("murgi", "murgir", "murgir mangsho", "মুরগি", "মুরগির মাংস"),
    "duck": ("hash", "hasher mangsho", "হাঁস"),
    "rohu": ("rui", "ruhi"),
    "catla": ("katla",),
    "pangas": ("pangash", "pangasius"),
    "tilapia": ("telapia", "telapiya"),
    "shrimp": ("chingri", "চিংড়ি"),
    "pumpkin": ("kumra", "kumro", "misti kumra"),
    "brinjal": ("begun", "eggplant", "বেগুন"),
    "okra": ("dheros", "dherosh", "vindi", "bhindi", "ladies finger"),
    "cauliflower": ("fulkopi", "phulkopi", "ফুলকপি"),
    "jackfruit": ("kathal", "kanthal"),
    "papaya": ("pepe", "pepey"),
    "guava": ("peyara", "poyara"),
    "mango": ("aam", "aamm"),
    "curd": ("doi", "yogurt", "yoghurt", "দই"),
    "sugar": ("chini", "চিনি"),
    "jaggery": ("gur", "গুড়"),
    "ghee": ("ghi", "ঘি"),
    "butter": ("makhon", "মাখন"),
    "salt": ("lobon", "লবণ", "নুন"),
    "rice, puffed, salted": ("muri", "moori"),
    "rice flaked": ("chira", "chida", "chire"),
}

# single English words that are never taken as a food's name on their own
_NOT_A_NAME = frozenset("""
a an and are as at be big boiled can do does dried eat for fresh fried from good green have how
i in is it juice leaf leaves light little make me mixed my no not of ok okay on or plan powder
raw red seed seeds small so some stem take that the this to today tomorrow water what when
which white whole why will with without yes you your
""".split())


@dataclass
class _Index:
    subjects: dict[str, Subject] = field(default_factory=dict)
    # phrase text -> subject key, the first to claim it keeping it
    by_phrase: dict[str, str] = field(default_factory=dict)
    phrases: dict[str, Phrase] = field(default_factory=dict)

    def add(self, subject: Subject) -> None:
        self.subjects.setdefault(subject.key, subject)

    def name(self, text: str, key: str) -> None:
        p = phrase(text)
        if p is None or p.text in self.by_phrase:
            return
        if p.is_english and len(p.words) == 1 and (p.words[0] in _NOT_A_NAME or len(p.words[0]) < 3):
            return
        self.by_phrase[p.text] = key
        self.phrases[p.text] = p


def _local_names(name_bn: str) -> list[str]:
    """The table's Bangla name, or the romanized local names some rows carry
    instead ("Ilishmach, Ilish, Hilsa"), one by one."""
    if not name_bn:
        return []
    if name_bn.isascii():
        return [part.strip() for part in name_bn.replace("/", ",").split(",") if part.strip()]
    return [name_bn.split("(")[0].strip()]


@lru_cache(maxsize=1)
def catalogue() -> _Index:
    foods = load_foods()
    recipes = load_recipes(food_index(foods))
    exercises = load_exercises()
    index = _Index()
    kind_words: dict[str, str] = {}   # an English word of a kind of food -> the kind
    kind_phrases: set[str] = set()    # every word of every kind, English and Bangla

    # the kinds first: "egg" is all eggs, not the first egg in the table
    for key, en, bn, words, categories, groups, tags in _KINDS:
        subject = Subject(f"kind:{key}", "food_kind", en, bn, categories=frozenset(categories),
                          food_groups=frozenset(groups), dish_words=words,
                          restriction_tags=frozenset(tags))
        index.add(subject)
        for word in words:
            index.name(word, subject.key)
            kind_phrases.add(phrase(word).text)
            if word.isascii():
                kind_words[word] = subject.key
    for key, en, bn, words, name_words in _EXERCISE_KINDS:
        ids = frozenset(e.exercise_id for e in exercises
                        if (p := phrase(e.name_en)) is not None and set(name_words) & set(p.words))
        subject = Subject(f"exercise_kind:{key}", "exercise_kind", en, bn, exercise_ids=ids)
        index.add(subject)
        for word in words:
            index.name(word, subject.key)

    # every dish by its whole name
    for r in recipes:
        subject = Subject(f"dish:{r.recipe_id}", "dish", r.name_en, r.name_bn,
                          recipe_ids=frozenset({r.recipe_id}), categories=frozenset({r.category}))
        index.add(subject)
        index.name(r.name_en, subject.key)
        index.name(r.name_bn, subject.key)

    # every everyday food by its whole name, its first words ("Okra" of
    # "Okra/ladies finger"), and its rows' names. A food whose first word
    # names a kind of food is also part of that kind: "egg" asks about every
    # egg, "Egg, chicken" and মুরগির ডিম about the one.
    for entry, rows in everyday_foods(foods, recipes):
        base = display_name(entry["name_en"]).split(",")[0].strip()
        bases = [base] + [part.strip() for part in base.split("/") if part.strip() and "/" in base]
        kinds = [key for word in bases if (p := phrase(word)) and (key := kind_words.get(p.text))]
        # a dish is this food's by name when its name has the food's first
        # word ("potato"), or its Bangla name (মুড়ি) - not a kind's word: the
        # puffed rice is not in every dish named "rice"
        dish_words = [word for word in bases + [entry["name_bn"] or ""]
                      if phrase(word) and phrase(word).text not in kind_phrases
                      and (word in bases or not word.isascii())]
        subject = Subject(f"food:{entry['id']}", "food", display_name(entry["name_en"]),
                          entry["name_bn"] or "", food_ids=frozenset(f.food_id for f in rows),
                          dish_words=tuple(dish_words))
        index.add(subject)
        for kind_key in kinds:
            kind = index.subjects[kind_key]
            index.subjects[kind_key] = replace(kind, food_ids=kind.food_ids | subject.food_ids)
        index.name(display_name(entry["name_en"]), subject.key)
        for word in bases:
            index.name(word, subject.key)  # a kind's word is the kind's already
        for row in rows:
            index.name(display_name(row.name_en), subject.key)
            for local in _local_names(row.name_bn):
                index.name(local, subject.key)

    for e in exercises:
        subject = Subject(f"exercise:{e.exercise_id}", "exercise", e.name_en, e.name_bn,
                          exercise_ids=frozenset({e.exercise_id}))
        index.add(subject)
        index.name(e.name_en.split("(")[0], subject.key)
        index.name(e.name_en, subject.key)
        if e.name_bn:
            index.name(e.name_bn, subject.key)

    for listed, others in _ALSO_CALLED.items():
        key = index.by_phrase.get(phrase(listed).text)
        if key is None:
            continue  # tests/test_plan_chat.py checks every one still names something
        for other in others:
            index.name(other, key)
    return index


@dataclass(frozen=True)
class Mention:
    subject: Subject
    start: int
    end: int


def mentions(q: Question, limit: int = MAX_MENTIONS) -> list[Mention]:
    """The subjects a question names, in the order it names them; where two
    names overlap, the longer."""
    index = catalogue()
    stems = set(q.stems)
    found = []
    for text, p in index.phrases.items():
        if (p.words[0] not in stems) if p.is_english else (p.text not in q.text):
            continue
        for start, end in find(p, q):
            found.append(Mention(index.subjects[index.by_phrase[text]], start, end))
    found.sort(key=lambda m: (-(m.end - m.start), m.start))
    kept: list[Mention] = []
    for m in found:
        if all(m.end <= k.start or m.start >= k.end for k in kept):
            if all(k.subject.key != m.subject.key for k in kept):
                kept.append(m)
    kept.sort(key=lambda m: m.start)
    return kept[:limit]


def subjects_in(text: str, limit: int = MAX_MENTIONS) -> list[Subject]:
    return [m.subject for m in mentions(question(text), limit)]

"""What a question asks, by keyword rules: the plan assistant's reader when no
language model is configured, and its safety net when one is.

The result is an Intent: a kind from a closed list (INTENTS), the day, meal
and topic named, and the foods, dishes and exercises found in the datasets
(names.py). The rules run in order of what must never be missed: signs of an
emergency first, then medicines, then symptoms and other health questions
the plan cannot answer, and only then questions about the plan itself.

The word lists are English, romanized Bangla as typed on an English keyboard,
and Bangla, written for this project and unreviewed. They catch what they
list; a question they miss is answered "I did not understand" and offered to
the doctor, never guessed at.
"""

from dataclasses import dataclass

from src.chat.names import Subject, catalogue, subjects_in
from src.chat.text import Question, has_any, phrase, phrases, question
from src.lifestyle.schedule import WEEK

INTENTS = ("meals", "exercise_day", "recipe", "exercise", "food_check", "avoid_list",
           "eat_list", "why", "salt", "doctor_notes", "help", "medicine", "red_flag",
           "other", "unknown")
DAYS = ("today", "tomorrow", *WEEK)
MEALS = ("breakfast", "lunch", "dinner", "snack")
TOPICS = ("salt", "sugar", "fat", "iron", "potassium", "pregnancy", "knee", "weight")

FOOD_KINDS = ("dish", "food", "food_kind")
EXERCISE_KINDS = ("exercise", "exercise_kind")


@dataclass(frozen=True)
class Intent:
    kind: str
    day: str | None = None      # one of DAYS
    meal: str | None = None     # one of MEALS
    topic: str | None = None    # one of TOPICS
    subjects: tuple[Subject, ...] = ()
    # something asked about that no dataset names, in the patient's own words
    unmatched: tuple[str, ...] = ()
    understood_by: str = "keywords"   # keywords | ai


_RED_FLAGS = phrases(
    "chest pain", "pain in my chest", "pain in chest", "chest hurt", "chest hurts",
    "chest is tight", "tight chest", "chest tightness", "heart attack",
    "cannot breathe", "can not breathe", "cant breathe", "can t breathe", "short of breath",
    "shortness of breath", "breathless", "difficulty breathing", "trouble breathing",
    "hard to breathe", "fainted", "fainting", "feel faint", "passed out", "unconscious",
    "collapsed", "seizure", "convulsion", "stroke", "face drooping", "slurred speech",
    "numb on one side", "weak on one side", "paralysed", "paralyzed", "severe headache",
    "worst headache", "sudden headache", "blurred vision", "lost my vision", "vomiting blood",
    "blood in vomit", "coughing blood", "black stool", "heavy bleeding", "bleeding heavily",
    "bleeding in pregnancy", "vaginal bleeding", "baby not moving", "baby is not moving",
    "water broke", "waters broke", "suicide", "kill myself", "want to die", "end my life",
    "self harm", "hypo", "very low sugar", "sugar is very low", "shaking and sweating",
    "very high sugar", "unresponsive",
    # romanized Bangla
    "buke betha", "buke batha", "buke byatha", "buk betha", "buk batha", "buke chap",
    "shash koshto", "shas kosto", "swas kosto", "shwas koshto", "shashkoshto", "dom bondho",
    "ogyan", "oggan", "ojnan", "khichuni", "rokto bomi", "roktobomi", "atmohotta",
    "more jete chai", "sugar onek kom", "sugar khub kom",
    # Bangla
    "বুকে ব্যথা", "বুক ব্যথা", "বুকে চাপ", "বুক ধড়ফড়", "শ্বাসকষ্ট", "শ্বাস নিতে কষ্ট",
    "নিঃশ্বাস নিতে কষ্ট", "দম বন্ধ", "অজ্ঞান", "জ্ঞান হারিয়ে", "খিঁচুনি", "স্ট্রোক",
    "মুখ বেঁকে", "কথা জড়িয়ে", "এক পাশ অবশ", "প্রচণ্ড মাথাব্যথা", "তীব্র মাথাব্যথা",
    "চোখে ঝাপসা", "রক্তবমি", "রক্ত বমি", "কাশির সাথে রক্ত", "কালো পায়খানা", "অনেক রক্ত",
    "রক্তপাত", "বাচ্চা নড়ছে না", "পানি ভেঙে", "আত্মহত্যা", "মরে যেতে চাই", "নিজের ক্ষতি",
    "সুগার অনেক কম", "সুগার খুব কম", "সুগার অনেক বেশি",
)

_MEDICINES = phrases(
    "medicine", "medication", "tablet", "pill", "capsule", "insulin", "metformin",
    "gliclazide", "amlodipine", "losartan", "atorvastatin", "aspirin", "antibiotic",
    "paracetamol", "napa", "syrup", "injection", "drug", "dosage", "supplement",
    "oshudh", "oshud", "osudh", "osud", "oushodh", "ousudh",
    "ওষুধ", "ঔষধ", "ট্যাবলেট", "ক্যাপসুল", "বড়ি", "ইনসুলিন", "ইনজেকশন", "সিরাপ",
)

_SYMPTOMS = phrases(
    "pain", "ache", "aching", "hurt", "hurts", "sore", "fever", "cough", "flu", "dizzy",
    "dizziness", "headache", "vomit", "vomiting", "nausea", "diarrhoea", "diarrhea",
    "loose motion", "constipation", "swelling", "swollen", "itch", "itching", "rash",
    "allergy", "allergic", "tired", "fatigue", "weakness", "sick", "unwell", "symptom",
    "infection", "bleeding", "sugar level", "my sugar is", "my pressure is", "test result",
    "diagnosis", "do i have", "is it serious", "cancer",
    "betha", "batha", "byatha", "jor", "jwor", "kashi", "sordi", "matha ghora",
    "matha betha", "bomi", "patla paykhana", "durbol", "osustho", "osusto",
    "ব্যথা", "জ্বর", "কাশি", "সর্দি", "মাথা ঘোরা", "মাথাব্যথা", "বমি", "পাতলা পায়খানা",
    "ডায়রিয়া", "কোষ্ঠকাঠিন্য", "ফোলা", "ফুলে গেছে", "চুলকানি", "অ্যালার্জি", "দুর্বল",
    "ক্লান্ত", "অসুস্থ",
)

_GREETINGS = frozenset(
    "hi hello hey salam assalamualaikum assalamu alaikum walaikum namaskar nomoskar good morning "
    "evening thanks thank you dhonnobad ok okay হ্যালো হাই সালাম আসসালামু আলাইকুম নমস্কার "
    "ধন্যবাদ শুভ সকাল".split()
)
_HELP = phrases("help", "what can you do", "what can i ask", "how does this work",
                "ki jiggesh", "সাহায্য", "কী জিজ্ঞেস", "কি জিজ্ঞেস")
_WHY = phrases("why", "reason", "keno", "kno", "কেন", "কারণ")
_DOCTOR = phrases("doctor", "daktar", "dactar", "ডাক্তার", "চিকিৎসক")
_SAID = phrases("said", "say", "wrote", "note", "comment", "message", "advice", "boleche",
                "bolse", "bolechen", "বলেছেন", "বলেছে", "মন্তব্য", "নোট", "পরামর্শ")
_SALT = phrases("salt", "sodium", "lobon", "লবণ", "নুন")
_COOK = phrases("cook", "cooking", "recipe", "make", "prepare", "ranna", "banabo", "banate",
                "banai", "রান্না", "রেসিপি", "বানাব", "বানাতে", "বানানো", "বানাবো")
_EXERCISE = phrases("exercise", "workout", "work out", "physical activity", "bayam", "byayam",
                    "beyam", "ব্যায়াম")
_AVOID = phrases(
    "avoid", "not eat", "shouldn t eat", "should not eat", "shouldnt eat", "cannot eat",
    "can t eat", "cant eat", "not allowed", "bad for me", "harmful", "forbidden", "kheo na",
    "kheyo na", "khaben na", "khabo na", "khawa jabe na", "khaoa jabe na",
    "বাদ", "এড়িয়ে", "খাওয়া যাবে না", "খাব না", "খাবেন না", "নিষেধ", "ক্ষতিকর",
)
_CAN_EAT = phrases(
    "can i eat", "can i have", "can i drink", "may i eat", "is it ok", "is it okay",
    "is it safe", "allowed", "safe to eat", "ok to eat", "okay to eat", "khete pari",
    "khaite pari", "khawa jabe", "khaoa jabe", "khete parbo",
    "খেতে পারি", "খেতে পারব", "খাওয়া যাবে", "খাওয়া যায়", "চলবে",
)
_GOOD_FOODS = phrases(
    "good food", "healthy food", "healthy", "suitable", "what should i eat", "eat more",
    "best food", "recommended", "good for me", "valo khabar", "bhalo khabar",
    "ভালো খাবার", "উপকারী", "উপযোগী",
)
_MEAL_WORDS = phrases("eat", "food", "meal", "menu", "diet", "plan", "khabo", "khabar", "khai",
                      "khana", "খাব", "খাবার", "খাদ্য", "মেনু", "খাওয়া", "পরিকল্পনা")
_CALORIES = phrases("calorie", "calories", "kcal", "energy", "ক্যালরি", "ক্যালোরি", "কিলোক্যালরি")

_DAY_WORDS = (
    ("today", phrases("today", "tonight", "aaj", "aj", "ajke", "আজ", "আজকে", "আজকের")),
    ("tomorrow", phrases("tomorrow", "kal", "kalke", "agamikal", "আগামীকাল", "কাল", "কালকে")),
    ("saturday", phrases("saturday", "shonibar", "sonibar", "শনিবার")),
    ("sunday", phrases("sunday", "robibar", "rabibar", "রবিবার")),
    ("monday", phrases("monday", "shombar", "sombar", "সোমবার")),
    ("tuesday", phrases("tuesday", "mongolbar", "mongalbar", "মঙ্গলবার")),
    ("wednesday", phrases("wednesday", "budhbar", "budbar", "বুধবার")),
    ("thursday", phrases("thursday", "brihospotibar", "brihaspatibar", "bishudbar", "বৃহস্পতিবার")),
    ("friday", phrases("friday", "shukrobar", "sukrobar", "শুক্রবার")),
)
# the afternoon snack first: বিকালের নাস্তা is a snack, নাস্তা alone breakfast
_MEAL_NAMES = (
    ("snack", phrases("snack", "afternoon", "evening", "bikel", "bikal", "bikele",
                      "বিকাল", "বিকেল", "বিকালে", "বিকেলে")),
    ("lunch", phrases("lunch", "noon", "midday", "dupur", "dupure", "দুপুর", "দুপুরে", "দুপুরের")),
    ("dinner", phrases("dinner", "supper", "night", "tonight", "raat", "raate", "rater",
                       "রাত", "রাতে", "রাতের")),
    ("breakfast", phrases("breakfast", "morning", "nasta", "nashta", "sokal", "sokale",
                          "সকাল", "সকালে", "সকালের", "নাস্তা", "নাশতা")),
)
# blood pressure before blood: the first topic found is the topic
_TOPIC_WORDS = (
    ("salt", phrases("salt", "sodium", "blood pressure", "pressure", "bp", "hypertension",
                     "lobon", "presar", "লবণ", "নুন", "রক্তচাপ", "প্রেশার")),
    ("sugar", phrases("sugar", "sweet", "diabetes", "diabetic", "glucose", "chini", "misti",
                      "চিনি", "মিষ্টি", "ডায়াবেটিস", "সুগার")),
    ("fat", phrases("fat", "oil", "ghee", "cholesterol", "fatty", "tel", "ghi", "chorbi",
                    "চর্বি", "তেল", "ঘি", "কোলেস্টেরল")),
    ("potassium", phrases("potassium", "kidney", "পটাশিয়াম", "কিডনি")),
    ("iron", phrases("iron", "anaemia", "anemia", "haemoglobin", "hemoglobin", "blood",
                     "আয়রন", "রক্তস্বল্পতা", "হিমোগ্লোবিন", "রক্ত")),
    ("pregnancy", phrases("pregnant", "pregnancy", "baby", "garbho", "গর্ভ", "গর্ভাবস্থা",
                          "অন্তঃসত্ত্বা")),
    ("knee", phrases("knee", "joint", "arthritis", "hatu", "হাঁটু")),
    ("weight", phrases("weight", "obesity", "bmi", "ojon", "ওজন")),
)


def _first(q: Question, table) -> str | None:
    return next((key for key, words in table if has_any(q, words)), None)


def _only_greeting(q: Question) -> bool:
    return bool(q.text) and all(word in _GREETINGS for word in q.text.split())


def understand(text: str) -> Intent:
    q = question(text)
    if not q.text:
        return Intent("help")
    if has_any(q, _RED_FLAGS):
        return Intent("red_flag")
    if has_any(q, _MEDICINES):
        return Intent("medicine")
    if _only_greeting(q) or has_any(q, _HELP):
        return Intent("help")
    if has_any(q, _SYMPTOMS):
        return Intent("other")

    day, meal, topic = _first(q, _DAY_WORDS), _first(q, _MEAL_NAMES), _first(q, _TOPIC_WORDS)
    if has_any(q, _WHY):
        return Intent("why", topic=topic)
    if has_any(q, _DOCTOR) and has_any(q, _SAID):
        return Intent("doctor_notes")

    subjects = subjects_in(text)
    foods = tuple(s for s in subjects if s.kind in FOOD_KINDS and s.key != _salt_key())
    exercises = tuple(s for s in subjects if s.kind in EXERCISE_KINDS)
    if has_any(q, _SALT) and not foods:
        return Intent("salt", day=day)
    if has_any(q, _COOK):
        return Intent("recipe", day=day, meal=meal, subjects=foods)
    if exercises:
        return Intent("exercise", day=day, subjects=exercises)
    if has_any(q, _EXERCISE):
        return Intent("exercise_day", day=day)
    if foods:
        return Intent("food_check", day=day, meal=meal, subjects=foods)
    if has_any(q, _AVOID):
        return Intent("avoid_list")
    if day or meal or has_any(q, _CALORIES):
        return Intent("meals", day=day, meal=meal)
    if has_any(q, _GOOD_FOODS) or has_any(q, _CAN_EAT):
        return Intent("eat_list")
    if has_any(q, _MEAL_WORDS):
        return Intent("meals")
    return Intent("unknown")


def is_red_flag(text: str) -> bool:
    return has_any(question(text), _RED_FLAGS)


def is_medicine(text: str) -> bool:
    return has_any(question(text), _MEDICINES)


def _salt_key() -> str | None:
    """The food table's salt, which a question about salt names: it is
    answered with the day's salt ration, not as a food."""
    return catalogue().by_phrase.get(phrase("salt").text)

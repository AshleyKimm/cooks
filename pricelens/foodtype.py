"""Food type quiz: four either/or axes give a four-letter type, 16 in all (like a personality quiz, for food).
Taste, Texture, Heat, Habit: Dessert/Savory, Rich/Light, Hot/Mild, Explorer/Comfort.

Each axis has three questions, so an axis can never tie: the letter picked two or three times wins. Pure data and
functions; storing the result is accounts.set_food_type.
"""
from __future__ import annotations

from dataclasses import dataclass

# (letter, word) pairs, in the order the letters appear in a type code. Every letter is the first letter of its
# word, and all eight are different, so a code reads straight off: SRHE = Savory, Rich, Hot, Explorer.
# The order is how you'd describe a dish: Taste, Texture, Heat, Habit.
AXES = [
    (("D", "Dessert"), ("S", "Savory")),
    (("R", "Rich"), ("L", "Light")),
    (("H", "Hot"), ("M", "Mild")),
    (("E", "Explorer"), ("C", "Comfort")),
]
AXIS_NAMES = ["Taste", "Texture", "Heat", "Habit"]
# Before Dec 2026 the taste letters were S (sweet) and V (savory). Codes saved then are converted by migration 010.


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    a: tuple[str, str]          # (answer, letter)
    b: tuple[str, str]


# Interleaved so the same axis never comes twice in a row.
QUESTIONS = [
    Question("q1", "Pick a midnight snack.", ("A slice of cake", "D"), ("Leftover pizza", "S")),
    Question("q2", "Your pasta sauce?", ("Creamy alfredo", "R"), ("Fresh tomato and basil", "L")),
    Question("q3", "Hot sauce on the table:", ("Goes on everything", "H"), ("Stays in the bottle", "M")),
    Question("q4", "A new restaurant's menu.", ("I order the dish I've never heard of", "E"),
             ("I find my usual favourite", "C")),
    Question("q5", "Weekend breakfast?", ("Pancakes with syrup", "D"), ("Eggs, bacon and toast", "S")),
    Question("q6", "How should it be cooked?", ("Deep-fried and golden", "R"), ("Grilled or steamed", "L")),
    Question("q7", "Ordering curry, you ask for...", ("Extra hot", "H"), ("Mild, please", "M")),
    Question("q8", "On a trip, you eat at...", ("Street food stalls", "E"), ("A place that feels like home", "C")),
    Question("q9", "At the movies:", ("Candy", "D"), ("Salted popcorn", "S")),
    Question("q10", "Salad dressing?", ("Ranch or Caesar", "R"), ("A squeeze of lemon", "L")),
    Question("q11", "The flavours you crave are...", ("Loud: garlic, chili, pickles", "H"),
             ("Gentle and balanced", "M")),
    Question("q12", "Your grocery list is...", ("Something new every week", "E"), ("The same, and I like it", "C")),
]


@dataclass(frozen=True)
class FoodType:
    code: str
    name: str
    emoji: str
    blurb: str


TYPES = {t.code: t for t in [
    FoodType("DRHE", "Flavour Daredevil", "🌶️", "Hot honey, mango chili, a dessert you can't pronounce: you want it all, and you want it now."),
    FoodType("DRHC", "Hot Honey Loyalist", "🍯", "Sweet heat on the classics: honey-glazed wings and the same perfect order every time."),
    FoodType("DRME", "Pastry Explorer", "🥐", "Every bakery is a museum. Cream-filled, butter-layered and new to you."),
    FoodType("DRMC", "Comfort Dessert Lover", "🍰", "Warm brownies, mac and cheese, grandma's recipes. Food is a hug."),
    FoodType("DLHE", "Tropical Thrill-Seeker", "🥭", "Fresh fruit with chili and lime, and a new market to find it in."),
    FoodType("DLHC", "Chili-Mango Regular", "🍉", "Fruit with a kick, the same way every summer."),
    FoodType("DLME", "Fruit Market Wanderer", "🍓", "Light, sweet and curious: the first in line for a fruit you've never tried."),
    FoodType("DLMC", "Fresh & Sweet Classicist", "🍎", "Berries, yogurt and an apple a day. Simple and good."),
    FoodType("SRHE", "Street Food Hunter", "🌮", "Crispy, spicy, greasy in the best way, from a stall you found down an alley."),
    FoodType("SRHC", "Wing Night Regular", "🍗", "Buffalo wings, extra sauce, your usual table. Why change a winner?"),
    FoodType("SRME", "Cheese Cave Explorer", "🧀", "Rich, savory and adventurous: aged, washed-rind and the weirder the better."),
    FoodType("SRMC", "Comfort Food Classic", "🍝", "Lasagna, fried chicken, mashed potatoes. The classics are classics for a reason."),
    FoodType("SLHE", "Spice Route Traveller", "🍜", "Bright, spicy, fresh and from everywhere: pho, larb, ceviche, kimchi."),
    FoodType("SLHC", "Salsa Loyalist", "🫑", "Fresh and fiery, the way you always make it. Pico de gallo is a food group."),
    FoodType("SLME", "Market Forager", "🥬", "Light and savory, always trying the new vegetable at the farmers' market."),
    FoodType("SLMC", "Clean Plate Classicist", "🥗", "Grilled, seasoned simply, perfectly done. You know what you like."),
]}
assert len(TYPES) == 16


class QuizError(ValueError):
    pass


def score(answers: dict[str, str]) -> str:
    """answers: question id -> "a" or "b", for every question. Returns the four-letter code."""
    missing = [q.id for q in QUESTIONS if answers.get(q.id) not in ("a", "b")]
    if missing:
        raise QuizError(f"answer every question ({len(missing)} left)")
    picked = [(q.a if answers[q.id] == "a" else q.b)[1] for q in QUESTIONS]
    return "".join(x if picked.count(x) >= 2 else y for (x, _), (y, _) in AXES)


def describe(code: str) -> dict | None:
    """The type plus one word per letter ("Savory", "Rich", ...), or None for an unknown code."""
    t = TYPES.get((code or "").upper())
    if t is None:
        return None
    words = [dict(pair)[letter] for pair, letter in zip(AXES, t.code)]
    parts = [{"letter": letter, "word": w, "axis": a} for letter, w, a in zip(t.code, words, AXIS_NAMES)]
    return {"code": t.code, "name": t.name, "emoji": t.emoji, "blurb": t.blurb, "words": words, "parts": parts,
            "spelled": ", ".join(words)}

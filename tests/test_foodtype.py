"""Food type quiz: scoring, the 16 types, saving on an account, the tag on profile pictures, and the demo."""
import itertools
import re

import pytest
from fastapi.testclient import TestClient
from helpers import signed_in

from pricelens import accounts as A
from pricelens import db, foodtype
from pricelens.web.app import create_app


def answers_for(code: str) -> dict[str, str]:
    """Answer every question toward the letters in `code`."""
    return {q.id: "a" if q.a[1] in code else "b" for q in foodtype.QUESTIONS}


# --- scoring -----------------------------------------------------------------------------------------------

def test_sixteen_distinct_types_with_one_letter_per_axis():
    codes = {"".join(c) for c in itertools.product(*[(x, y) for (x, _), (y, _) in foodtype.AXES])}
    assert set(foodtype.TYPES) == codes and len(codes) == 16
    assert len({t.name for t in foodtype.TYPES.values()}) == 16


def test_each_axis_has_three_questions_and_both_letters():
    for (x, _), (y, _) in foodtype.AXES:
        qs = [q for q in foodtype.QUESTIONS if {q.a[1], q.b[1]} == {x, y}]
        assert len(qs) == 3                                     # odd: an axis can't tie
    assert len(foodtype.QUESTIONS) == 12 and len({q.id for q in foodtype.QUESTIONS}) == 12


@pytest.mark.parametrize("code", sorted(foodtype.TYPES))
def test_every_type_is_reachable(code):
    assert foodtype.score(answers_for(code)) == code


def test_majority_wins_per_axis():
    ans = answers_for("DRHE")
    ans["q1"] = "b"                                             # one savory answer out of three: still D (dessert)
    assert foodtype.score(ans)[0] == "D"
    ans["q5"] = "b"                                             # two out of three: S (savory)
    assert foodtype.score(ans)[0] == "S"


def test_every_letter_is_the_first_letter_of_its_word_and_unique():
    letters = [x for pair in foodtype.AXES for x, _ in pair]
    assert len(set(letters)) == 8
    assert all(word[0] == letter for pair in foodtype.AXES for letter, word in pair)
    assert foodtype.AXIS_NAMES == ["Taste", "Texture", "Heat", "Habit"]


@pytest.mark.parametrize("bad", [{}, {"q1": "a"}, answers_for("DRHE") | {"q7": "c"}])
def test_every_question_must_be_answered(bad):
    with pytest.raises(foodtype.QuizError, match="answer every question"):
        foodtype.score(bad)


def test_describe():
    d = foodtype.describe("srhe")
    assert d["code"] == "SRHE" and d["words"] == ["Savory", "Rich", "Hot", "Explorer"]
    assert d["spelled"] == "Savory, Rich, Hot, Explorer"
    assert [(x["letter"], x["axis"]) for x in d["parts"]] == [("S", "Taste"), ("R", "Texture"), ("H", "Heat"),
                                                              ("E", "Habit")]
    assert foodtype.describe("XXXX") is None and foodtype.describe(None) is None


def test_set_food_type_validates():
    c = db.connect(":memory:")
    uid = A.create_user(c, "alex", "password123")
    A.set_food_type(c, uid, "SLMC")
    assert A.get_user(c, uid)["food_type"] == "SLMC"
    with pytest.raises(A.AccountError):
        A.set_food_type(c, uid, "ABCD")
    A.set_food_type(c, uid, None)
    assert A.get_user(c, uid)["food_type"] is None


# --- web ---------------------------------------------------------------------------------------------------

@pytest.fixture
def app(tmp_path):
    db.connect(tmp_path / "data" / "pricelens.db").close()
    return create_app("local", root=tmp_path)


def test_take_the_quiz_and_get_a_tag(app):
    alex = signed_in(TestClient(app), "alex")
    page = alex.get("/food-type").text
    assert page.count('type="radio"') == 24 and 'action="/food-type"' in page and "foodtype.js" not in page
    r = alex.post("/food-type", data=answers_for("SRHE"))
    assert r.url.path == "/food-types/SRHE" and "Street Food Hunter" in r.text and "You&#39;re this type" in r.text
    profile = alex.get("/u/alex").text
    assert '<span class="ftag" title="Food type SRHE: Savory, Rich, Hot, Explorer">SRHE</span>' in profile
    assert "(Savory, Rich, Hot, Explorer)" in profile
    assert "Alex" in r.text                                             # listed under "People with this type"
    sam = signed_in(TestClient(app), "sam")
    assert 'class="ftag"' in sam.get("/people").text                   # others see it too
    assert "1 person" in sam.get("/food-types").text


def test_incomplete_quiz_is_refused(app):
    alex = signed_in(TestClient(app), "alex")
    r = alex.post("/food-type", data={"q1": "a"})
    assert r.url.path == "/food-type" and "11 left" in r.text
    assert 'class="ftag"' not in alex.get("/u/alex").text


def test_remove_and_retake(app):
    alex = signed_in(TestClient(app), "alex")
    assert "Take the food type quiz" in alex.get("/u/alex").text       # invitation on your own profile only
    alex.post("/food-type", data=answers_for("DLMC"))
    assert "Retake the quiz" in alex.get("/settings").text
    alex.post("/food-type/remove")
    assert 'class="ftag"' not in alex.get("/u/alex").text


def test_no_quiz_invitation_on_someone_elses_profile(app):
    signed_in(TestClient(app), "alex")
    sam = signed_in(TestClient(app), "sam")
    assert "Take the food type quiz" not in sam.get("/u/alex").text


def test_unknown_type_page_is_404(app):
    alex = signed_in(TestClient(app), "alex")
    assert alex.get("/food-types/XXXX").status_code == 404
    assert alex.get("/food-types/vrhe").status_code == 404             # one canonical URL per type


def test_demo_quiz_scores_in_the_browser(tmp_path):
    from pathlib import Path

    from pricelens import demo
    out = tmp_path / "demo.db"
    demo.build(Path(__file__).resolve().parents[1], out)
    d = TestClient(create_app("demo", root=tmp_path, db_path=out))
    page = d.get("/food-type").text
    assert "data-client" in page and "foodtype.js" in page and 'action="/food-type"' not in page
    assert len(re.findall(r'data-type="[A-Z]{4}"', page)) == 16          # where the script sends you
    assert d.post("/food-type", data=answers_for("SRHE")).status_code in (404, 405)   # nothing to post to
    assert 'title="Food type SRHE: Savory, Rich, Hot, Explorer"' in d.get("/u/alex").text   # demo users have types
    assert "Nobody yet" not in d.get("/food-types/SRHE").text
    assert d.get("/static/foodtype.js").status_code == 200


def test_food_type_pages_sit_under_the_people_tab(app):
    alex = signed_in(TestClient(app), "alex")
    for url in ("/food-type", "/food-types", "/food-types/SRHE"):
        assert re.search(r'href="/people" aria-current="page"', alex.get(url).text), url


def test_pages_decode_each_letter(app):
    alex = signed_in(TestClient(app), "alex")
    page = alex.get("/food-types/SRHE").text
    assert 'aria-label="SRHE: Savory, Rich, Hot, Explorer"' in page
    assert '<span class="ck" title="Taste: Savory"><b>S</b><small>Savory</small></span>' in page
    for url in ("/food-type", "/food-types"):
        t = alex.get(url).text
        assert 'class="food-key"' in t and "<b>D</b> Dessert" in t and "Habit" in t, url


def test_old_codes_are_converted(tmp_path):
    """Migration 010: sweet S -> D and savory V -> S, each row once."""
    import sqlite3
    path = tmp_path / "old.db"
    c = db.connect(path)
    ids = [A.create_user(c, n, "password123") for n in ("amy", "ben", "cat")]
    c.close()
    raw = sqlite3.connect(path)
    for uid, old in zip(ids, ("SRME", "VRHE", None)):
        raw.execute("UPDATE users SET food_type = ? WHERE id = ?", (old, uid))
    raw.execute("PRAGMA user_version = 9")
    raw.commit()
    raw.close()
    c = db.connect(path)                                                # runs 010 again on the old codes
    assert [A.get_user(c, i)["food_type"] for i in ids] == ["DRME", "SRHE", None]
    c.close()


# --- account menu and quiz history -------------------------------------------------------------------------

def test_history_records_every_take_newest_first(app):
    alex = signed_in(TestClient(app), "alex")
    assert "taken the quiz yet" in alex.get("/").text                   # menu, before the first take
    alex.post("/food-type", data=answers_for("DLMC"))
    alex.post("/food-type", data=answers_for("SRHE"))
    page = alex.get("/food-type/history").text
    assert page.index("Street Food Hunter") < page.index("Fresh &amp; Sweet Classicist")
    assert page.count('class="badge-now"') == 1
    menu = alex.get("/feed").text
    assert 'class="menu-food"' in menu and "Last taken" in menu and 'href="/food-types/SRHE"' in menu
    assert 'href="/food-type/history"' in menu and 'href="/settings"' in menu and 'action="/logout"' in menu


def test_history_is_private_and_can_be_cleared(app):
    alex = signed_in(TestClient(app), "alex")
    alex.post("/food-type", data=answers_for("SRHE"))
    sam = signed_in(TestClient(app), "sam")
    assert "Street Food Hunter" not in sam.get("/food-type/history").text   # only your own
    alex.post("/food-type/history/clear")
    assert "No results yet" in alex.get("/food-type/history").text
    assert 'title="Food type SRHE' in alex.get("/u/alex").text          # the tag stays until taken off


def test_record_food_type_and_migration_backfill():
    c = db.connect(":memory:")
    uid = A.create_user(c, "alex", "password123")
    A.record_food_type(c, uid, "SLME", "2026-12-01 10:00:00")
    A.record_food_type(c, uid, "DRHE", "2026-12-05 10:00:00")
    assert [r["code"] for r in A.food_history(c, uid)] == ["DRHE", "SLME"]
    assert A.get_user(c, uid)["food_type"] == "DRHE"
    with pytest.raises(A.AccountError):
        A.record_food_type(c, uid, "XXXX")


def test_demo_menu_shows_the_demo_user(tmp_path):
    from pathlib import Path

    from pricelens import demo
    out = tmp_path / "demo.db"
    demo.build(Path(__file__).resolve().parents[1], out)
    d = TestClient(create_app("demo", root=tmp_path, db_path=out))
    page = d.get("/").text
    assert 'class="menu-button"' in page and "@alex (demo)" in page and "Last taken Dec 1, 2026" in page
    assert 'href="/settings"' not in page and 'action="/logout"' not in page    # read-only: no account actions
    hist = d.get("/food-type/history").text
    assert "Street Food Hunter" in hist and "Flavour Daredevil" in hist and "Clear history" not in hist


def test_app_is_called_cooks(app):
    page = TestClient(app).get("/login").text
    assert '<a class="brand" href="/">Cooks</a>' in page and "PriceLens" not in page


def test_top_bar_has_four_tabs_and_the_rest_is_in_the_account_menu(app):
    page = signed_in(TestClient(app), "alex").get("/").text
    tabs = re.findall(r'<a class="tab" href="([^"]+)"', page)
    assert tabs == ["/feed", "/", "/recipes", "/groups"]
    menu = page.split('class="menu-panel"')[1].split("</details>")[0]
    for href in ("/receipts", "/people", "/labels", "/settings", "/food-type/history"):
        assert f'href="{href}"' in menu, href
    assert "/theme?t=" not in page.split("<main>")[0]                 # the theme switch moved to Settings

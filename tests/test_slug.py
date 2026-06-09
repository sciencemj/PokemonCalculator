import pytest

from pokemon import PokemonDatabase, form_slugs


@pytest.fixture(scope="module")
def db():
    return PokemonDatabase()


def test_form_slugs_rotom_wash_contains_slug_and_base():
    slugs = form_slugs("Rotom", "Wash Rotom")
    assert "rotom-wash" in slugs
    assert "rotom" in slugs


def test_form_slugs_no_form_is_single_base_slug():
    assert form_slugs("Garchomp", "") == ["garchomp"]


def test_form_slugs_mega_venusaur_extra_word_after_name():
    slugs = form_slugs("Venusaur", "Mega Venusaur")
    assert "venusaur-mega" in slugs


def test_form_slugs_full_order_and_dedup():
    # Per contract: base, name+extra, name+form, form -- in that order, deduped.
    assert form_slugs("Rotom", "Wash Rotom") == [
        "rotom",
        "rotom-wash",
        "rotom-wash-rotom",
        "wash-rotom",
    ]


def test_form_slugs_no_duplicate_when_form_equals_extra():
    # "Mega Venusaur": extra=["Mega"] -> name+extra == name+form, deduped.
    slugs = form_slugs("Venusaur", "Mega Venusaur")
    assert slugs.count("venusaur-mega") == 1
    assert len(slugs) == len(set(slugs))


def test_find_resolves_showdown_slug(db):
    match, _ = db.find("rotom-wash")
    assert match is not None
    assert match.form == "Wash Rotom"


def test_find_base_name_unchanged(db):
    match, _ = db.find("garchomp")
    assert match is not None
    assert match.name == "Garchomp"


def test_find_base_form_precedence_preserved(db):
    # "rotom" must still resolve to the base form (first-wins), not a slug form.
    match, _ = db.find("rotom")
    assert match is not None
    assert match.name == "Rotom"

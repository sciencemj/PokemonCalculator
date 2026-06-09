"""Regional/forme slugs must map to PokeAPI's vocabulary (alolan->alola, drop 'forme').

Bug: CSV form text ('Alolan Raichu', 'Therian Forme') slugged naively yields 404
PokeAPI slugs ('raichu-alolan', 'landorus-therian-forme'), collapsing those
matchups to a false Tie.
"""

import faceoff
from pokemon import form_slugs, pokeapi_form_slug, Pokemon


def _mon(name: str, form: str) -> Pokemon:
    return Pokemon(ndex=1, name=name, form=form, type1="Normal", type2="",
                   hp=1, atk=1, def_=1, spa=1, spd=1, spe=1)


def test_form_slugs_indexes_both_raw_and_normalized():
    s = form_slugs("Raichu", "Alolan Raichu")
    assert "raichu-alola" in s    # the real PokeAPI slug
    assert "raichu-alolan" in s   # raw user spelling still resolvable in the lookup index


def test_pokeapi_form_slug_regional_families():
    assert pokeapi_form_slug("Raichu", "Alolan Raichu") == "raichu-alola"
    assert pokeapi_form_slug("Meowth", "Galarian Meowth") == "meowth-galar"
    assert pokeapi_form_slug("Wooper", "Paldean Wooper") == "wooper-paldea"
    assert pokeapi_form_slug("Growlithe", "Hisuian Growlithe") == "growlithe-hisui"


def test_pokeapi_form_slug_drops_forme_word():
    assert pokeapi_form_slug("Landorus", "Therian Forme") == "landorus-therian"
    assert pokeapi_form_slug("Tornadus", "Therian Forme") == "tornadus-therian"


def test_pokeapi_form_slug_keeps_base_and_known_forms():
    assert pokeapi_form_slug("Garchomp", "") == "garchomp"
    assert pokeapi_form_slug("Rotom", "Wash Rotom") == "rotom-wash"
    assert pokeapi_form_slug("Charizard", "Mega Charizard X") == "charizard-mega-x"


def test_faceoff_pokeapi_slug_delegates_to_normalized():
    assert faceoff.pokeapi_slug(_mon("Raichu", "Alolan Raichu")) == "raichu-alola"
    assert faceoff.pokeapi_slug(_mon("Garchomp", "")) == "garchomp"
    assert faceoff.pokeapi_slug(_mon("Rotom", "Wash Rotom")) == "rotom-wash"

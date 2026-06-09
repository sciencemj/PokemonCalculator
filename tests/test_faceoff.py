"""Face-off simulation: heuristic move selection + bidirectional KO + first strike.

Network is dependency-injected (get_species/get_move), so these tests use canned
data only. Damage/speed/KO math is reused from damage.py & speed.py (not re-derived).
"""

import faceoff
from pokemon import Pokemon
from movedex import MoveData, SpeciesInfo


def _mon(**kw) -> Pokemon:
    base = dict(
        ndex=1, name="X", form="", type1="Normal", type2="",
        hp=100, atk=100, def_=100, spa=100, spd=100, spe=100,
    )
    base.update(kw)
    return Pokemon(**base)


# --- pokeapi_slug ----------------------------------------------------------
def test_pokeapi_slug_base_form():
    assert faceoff.pokeapi_slug(_mon(name="Garchomp", form="")) == "garchomp"


def test_pokeapi_slug_alternate_form():
    assert faceoff.pokeapi_slug(_mon(name="Rotom", form="Wash Rotom")) == "rotom-wash"


# --- first_striker ---------------------------------------------------------
def test_first_striker():
    assert faceoff.first_striker(120, 100) == "A"
    assert faceoff.first_striker(100, 120) == "B"
    assert faceoff.first_striker(100, 100) == "Tie"


# --- decide_winner ---------------------------------------------------------
def test_decide_winner_fewer_hits_wins():
    assert faceoff.decide_winner(2, 3, "A") == "A"


def test_decide_winner_first_breaks_equal_hits():
    assert faceoff.decide_winner(2, 2, "A") == "A"
    assert faceoff.decide_winner(2, 2, "B") == "B"


def test_decide_winner_slower_but_faster_ko():
    # A moves second (first=B) but KOs in 1 while B needs 3 -> A still wins
    assert faceoff.decide_winner(1, 3, "B") == "A"


def test_decide_winner_immunity_none_hits():
    assert faceoff.decide_winner(None, 2, "A") == "B"
    assert faceoff.decide_winner(2, None, "B") == "A"
    assert faceoff.decide_winner(None, None, "Tie") == "Tie"


def test_decide_winner_speed_tie_by_hits():
    assert faceoff.decide_winner(2, 3, "Tie") == "A"
    assert faceoff.decide_winner(3, 3, "Tie") == "Tie"


# --- select_best_move ------------------------------------------------------
def test_select_prefers_stab_super_effective():
    atk = _mon(name="A", type1="Water", atk=50, spa=130)  # special attacker
    dfn = _mon(name="B", type1="Fire")
    cands = [
        MoveData(name="tackle", power=40, type_="Normal", category="Physical"),
        MoveData(name="hydro-pump", power=110, type_="Water", category="Special"),
        MoveData(name="ice-beam", power=90, type_="Ice", category="Special"),
    ]
    choice = faceoff.select_best_move(atk, dfn, cands, [])
    assert choice.move.name == "hydro-pump"
    assert choice.stab is True
    assert choice.effectiveness == 2.0


def test_select_skips_ability_immune_move():
    atk = _mon(name="A", type1="Ground", atk=130, spa=50)
    dfn = _mon(name="B", type1="Steel")  # Ground vs Steel = 2x by the chart
    cands = [
        MoveData(name="earthquake", power=100, type_="Ground", category="Physical"),
        MoveData(name="dragon-claw", power=80, type_="Dragon", category="Physical"),
    ]
    choice = faceoff.select_best_move(atk, dfn, cands, ["levitate"])
    assert choice.move.name == "dragon-claw"  # earthquake nullified by Levitate
    assert choice.immune_ability is None


def test_select_none_when_only_status_moves():
    cands = [MoveData(name="growl", power=0, type_="Normal", category="Status")]
    assert faceoff.select_best_move(_mon(), _mon(), cands, []) is None


# --- simulate (end-to-end with fakes) --------------------------------------
def test_simulate_garchomp_vs_rotom_wash():
    garchomp = _mon(name="Garchomp", form="", type1="Dragon", type2="Ground",
                    hp=108, atk=130, def_=95, spa=80, spd=85, spe=102)
    rotom = _mon(name="Rotom", form="Wash Rotom", type1="Electric", type2="Water",
                 hp=50, atk=65, def_=107, spa=105, spd=107, spe=86)
    species = {
        "garchomp": SpeciesInfo("garchomp", ["sand-veil", "rough-skin"],
                                ["earthquake", "dragon-claw"]),
        "rotom-wash": SpeciesInfo("rotom-wash", ["levitate"],
                                  ["hydro-pump", "thunderbolt"]),
    }
    moves = {
        "earthquake": MoveData("earthquake", 100, "Ground", "Physical"),
        "dragon-claw": MoveData("dragon-claw", 80, "Dragon", "Physical"),
        "hydro-pump": MoveData("hydro-pump", 110, "Water", "Special"),
        "thunderbolt": MoveData("thunderbolt", 90, "Electric", "Special"),
    }
    res = faceoff.simulate(
        garchomp, rotom, level=50,
        get_species=lambda s: species.get(s),
        get_move=lambda s: moves.get(s),
    )

    # Garchomp's Earthquake is nullified by Levitate -> must fall back to Dragon Claw.
    assert res.a_to_b.choice.move.name == "dragon-claw"
    # Rotom-Wash: Thunderbolt is 0 (Garchomp/Ground is immune to Electric) -> Hydro Pump.
    assert res.b_to_a.choice.move.name == "hydro-pump"
    # Garchomp Dragon/Ground only takes neutral (0.5 Dragon * 2.0 Ground) from Water.
    assert res.b_to_a.choice.effectiveness == 1.0
    # Garchomp outspeeds (102 vs 86).
    assert res.first == "A"
    assert res.speed_a > res.speed_b
    # Both 2HKO at the representative spread; faster Garchomp takes it.
    assert res.a_to_b.rep_ko.guaranteed_hits == 2
    assert res.b_to_a.rep_ko.guaranteed_hits == 2
    assert res.winner == "A"
    # Defender ability surfaced for transparency.
    assert res.abilities_b == ["levitate"]

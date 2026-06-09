"""Regression tests for damage correctness bugs found by the verification audit.

(1) min_dmg must follow the canonical roll-first order:
    floor(floor(floor(base*0.85)*stab)*eff), NOT floor(after_eff*0.85).
(2-4) TYPE_CHART corrections (Steel attacking row, Ice->Fire, Bug->Poison).
"""

import damage


# --- (1) min roll floor order ---------------------------------------------
def test_min_dmg_roll_first_order_demo():
    # Garchomp Outrage 120BP, Atk=200 vs Rotom-Wash 0-Def=127, Lv50, STAB, neutral.
    move = damage.Move(power=120, type_="Dragon", category="Physical")
    dr = damage.calc_damage(200, 127, 125, move, stab=True, effectiveness=1.0, level=50)
    assert dr.max_dmg == 127
    assert dr.min_dmg == 108  # canonical; the old floor(after_eff*0.85) gave 107


def test_min_dmg_roll_first_order_super_effective():
    move = damage.Move(power=120, type_="Dragon", category="Physical")
    dr = damage.calc_damage(200, 127, 125, move, stab=True, effectiveness=2.0, level=50)
    assert dr.max_dmg == 254
    assert dr.min_dmg == 216  # canonical; the old order gave 215


def test_min_dmg_unchanged_when_no_stab_no_eff():
    # With stab=False and eff=1.0 both orders agree; guard against over-correction.
    move = damage.Move(power=100, type_="Normal", category="Physical")
    dr = damage.calc_damage(100, 100, 100, move, stab=False, effectiveness=1.0, level=50)
    assert dr.max_dmg == 46
    assert dr.min_dmg == 39


# --- (2) Steel attacking row ----------------------------------------------
def test_steel_attacking_corrected():
    geff = damage.get_effectiveness
    # Wrong before: these should all be neutral 1.0 (not 0.5 / 0.0).
    assert geff("Steel", "Normal", "") == 1.0
    assert geff("Steel", "Grass", "") == 1.0
    assert geff("Steel", "Poison", "") == 1.0   # was 0.0 (would report immune!)
    assert geff("Steel", "Psychic", "") == 1.0
    assert geff("Steel", "Bug", "") == 1.0
    assert geff("Steel", "Dragon", "") == 1.0
    assert geff("Steel", "Dark", "") == 1.0
    assert geff("Steel", "Ghost", "") == 1.0
    # Correct entries must remain.
    assert geff("Steel", "Ice", "") == 2.0
    assert geff("Steel", "Rock", "") == 2.0
    assert geff("Steel", "Fairy", "") == 2.0
    assert geff("Steel", "Fire", "") == 0.5
    assert geff("Steel", "Water", "") == 0.5
    assert geff("Steel", "Electric", "") == 0.5
    assert geff("Steel", "Steel", "") == 0.5


# --- (3) Ice -> Fire --------------------------------------------------------
def test_ice_not_very_effective_vs_fire():
    assert damage.get_effectiveness("Ice", "Fire", "") == 0.5


# --- (4) Bug -> Poison ------------------------------------------------------
def test_bug_not_very_effective_vs_poison():
    assert damage.get_effectiveness("Bug", "Poison", "") == 0.5

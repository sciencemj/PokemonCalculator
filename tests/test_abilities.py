"""Tests for the type-immunity ability table (abilities.py)."""


def test_immunity_for_known_ability():
    import abilities

    assert abilities.immunity_for_ability("levitate") == "Ground"


def test_immunity_for_unknown_ability_is_none():
    import abilities

    assert abilities.immunity_for_ability("intimidate") is None


def test_immune_ability_matches_levitate_for_ground():
    import abilities

    assert abilities.immune_ability("Ground", ["levitate"]) == "levitate"


def test_immune_ability_wrong_type_is_none():
    import abilities

    # Levitate is immune to Ground, not Water.
    assert abilities.immune_ability("Water", ["levitate"]) is None


def test_immune_ability_empty_list_is_none():
    import abilities

    assert abilities.immune_ability("Ground", []) is None


def test_immune_ability_rotom_wash_levitate_truthy():
    import abilities

    # Rotom-Wash has Levitate -> immune to Ground; result must be truthy.
    assert abilities.immune_ability("Ground", ["levitate"])


def test_immune_ability_returns_first_matching_ability():
    import abilities

    # When multiple abilities are present, the matching one is returned even if
    # it isn't first in the list.
    assert abilities.immune_ability("Water", ["levitate", "water-absorb"]) == "water-absorb"


def test_apply_ability_immunity_nullifies_effectiveness():
    import abilities

    assert abilities.apply_ability_immunity(2.0, "Ground", ["levitate"]) == (0.0, "levitate")


def test_apply_ability_immunity_passes_through_when_no_match():
    import abilities

    # Levitate does not block Water; effectiveness is returned unchanged.
    assert abilities.apply_ability_immunity(2.0, "Water", ["levitate"]) == (2.0, None)


def test_apply_ability_immunity_empty_abilities_unchanged():
    import abilities

    assert abilities.apply_ability_immunity(1.0, "Ground", []) == (1.0, None)


def test_apply_ability_immunity_preserves_arbitrary_effectiveness():
    import abilities

    # Non-immune path must not alter the multiplier (e.g. 0.25 stays 0.25).
    assert abilities.apply_ability_immunity(0.25, "Fire", ["sap-sipper"]) == (0.25, None)


def test_table_contains_exactly_the_contracted_abilities():
    import abilities

    assert abilities.TYPE_IMMUNITY_ABILITIES == {
        "levitate": "Ground",
        "earth-eater": "Ground",
        "water-absorb": "Water",
        "storm-drain": "Water",
        "dry-skin": "Water",
        "volt-absorb": "Electric",
        "lightning-rod": "Electric",
        "motor-drive": "Electric",
        "flash-fire": "Fire",
        "well-baked-body": "Fire",
        "sap-sipper": "Grass",
    }


def test_move_type_matching_is_case_sensitive():
    import abilities

    # Lowercase "ground" must NOT match the Capitalized type chart entry.
    assert abilities.immune_ability("ground", ["levitate"]) is None
    assert abilities.apply_ability_immunity(2.0, "ground", ["levitate"]) == (2.0, None)

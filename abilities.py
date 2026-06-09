"""Type-immunity abilities: maps an ability to the move type it nullifies.

Some abilities grant full immunity to a move of a specific type (e.g. Levitate
makes a Pokemon immune to Ground moves). This module exposes a small lookup
table plus helpers to apply that immunity to a damage effectiveness multiplier.

Ability identifiers are lowercase slugs (matching PokeAPI-style naming).
Move/type names are Capitalized to match the game type chart used elsewhere.
"""

# Ability slug -> the move TYPE it grants full immunity to.
TYPE_IMMUNITY_ABILITIES: dict[str, str] = {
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


def immunity_for_ability(ability_slug: str) -> str | None:
    """Return the move type this ability is immune to, or None if unknown."""
    return TYPE_IMMUNITY_ABILITIES.get(ability_slug)


def immune_ability(move_type: str, defender_abilities: list[str]) -> str | None:
    """Return the first defender ability that nullifies move_type, or None.

    Move type matching is exact and case-sensitive (Capitalized), matching the
    game type chart. Ability slugs are compared as-is (lowercase).
    """
    for ability in defender_abilities:
        if TYPE_IMMUNITY_ABILITIES.get(ability) == move_type:
            return ability
    return None


def apply_ability_immunity(
    effectiveness: float,
    move_type: str,
    defender_abilities: list[str],
) -> tuple[float, str | None]:
    """Apply ability-based type immunity to a damage effectiveness multiplier.

    If any defender ability grants immunity to move_type, return (0.0, slug)
    where slug is the responsible ability. Otherwise return (effectiveness,
    None) unchanged.
    """
    ability = immune_ability(move_type, defender_abilities)
    if ability is not None:
        return (0.0, ability)
    return (effectiveness, None)

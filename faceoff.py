"""Face-off simulation: pit two Pokemon against each other by name only.

Pipeline:
  1. Resolve each side's PokeAPI slug, pull abilities + learnset + move metadata
     (movedex, cached).
  2. Heuristically pick each side's best damaging move *against this specific
     opponent* (STAB x base-power x ability-aware type effectiveness).
  3. Reuse the damage engine (damage.generate_damage_matrix / ko_result) for the
     full 3x3 investment grid and a representative headline, and the speed engine
     (speed.calc_speed) for the first-strike call.

The damage/speed/KO FORMULAS are never re-implemented here — only orchestrated.

Representative ("Champions" headline) assumption: both sides built max-offense
(252 EV + boosting nature, so 0 defensive EV) and max-speed. The full grid still
shows every investment combination.
"""

import dataclasses
from collections.abc import Callable

from pokemon import Pokemon, pokeapi_form_slug
from damage import (
    Move,
    DamageMatrix,
    DamageRange,
    KOResult,
    generate_damage_matrix,
    get_effectiveness,
    ko_result,
)
from speed import calc_speed
from movedex import (
    MoveData,
    SpeciesInfo,
    get_move as _default_get_move,
    get_species as _default_get_species,
)
from abilities import apply_ability_immunity

# Representative headline spread (the full grid covers all combinations).
REP_OFFENSE_NATURE = 1.1
REP_SPEED_EV = 252
REP_SPEED_NATURE = 1.1
# Representative grid cell: attacker "252 +Atk/SpA" (row 2) vs defender "No Invest" (col 0).
REP_ATK_ROW = 2
REP_DEF_COL = 0


@dataclasses.dataclass
class MoveChoice:
    move: Move                  # chosen move, ready for the damage engine
    stab: bool
    effectiveness: float        # type multiplier AFTER ability immunity
    immune_ability: str | None  # ability that nullified the CHOSEN move, if any
    score: float                # heuristic ranking score
    considered: int             # number of damaging candidates ranked


@dataclasses.dataclass
class DirectionResult:
    attacker: Pokemon
    defender: Pokemon
    choice: MoveChoice | None       # None if the side has no usable damaging move
    matrix: DamageMatrix | None
    rep_range: DamageRange | None   # representative-spread damage range
    rep_ko: KOResult | None


@dataclasses.dataclass
class FaceoffResult:
    pokemon_a: Pokemon
    pokemon_b: Pokemon
    level: int
    a_to_b: DirectionResult
    b_to_a: DirectionResult
    speed_a: int
    speed_b: int
    first: str                  # "A" | "B" | "Tie"
    winner: str                 # "A" | "B" | "Tie"
    verdict: str                # human-readable Korean summary
    abilities_a: list[str]
    abilities_b: list[str]
    assumptions: list[str]


def pokeapi_slug(pokemon: Pokemon) -> str:
    """PokeAPI slug for a Pokemon (e.g. Wash Rotom -> 'rotom-wash',
    Alolan Raichu -> 'raichu-alola')."""
    return pokeapi_form_slug(pokemon.name, pokemon.form)


def _expected_hits(min_hits: int, max_hits: int) -> int:
    """Representative strike count for a move. The modern 2–5 multi-hit
    distribution averages 3.0; fixed multi-hit and single-hit use their exact
    count."""
    if min_hits >= max_hits:
        return min_hits
    if (min_hits, max_hits) == (2, 5):
        return 3
    return round((min_hits + max_hits) / 2)


def _hits_label(min_hits: int, max_hits: int, effective: int) -> str:
    from i18n import t

    if max_hits <= 1:
        return ""
    if min_hits == max_hits:
        return t("hits_fixed", n=min_hits)
    return t("hits_var", min=min_hits, max=max_hits, eff=effective)


def score_move(
    attacker: Pokemon,
    defender: Pokemon,
    md: MoveData,
    defender_abilities: list[str],
) -> tuple[float, bool, float, str | None]:
    """Rank a single move vs a specific defender.

    Returns (score, stab, effectiveness_after_immunity, immune_ability).
    Multi-hit moves are scored by their expected total output (power × hits).
    """
    base = attacker.atk if md.category == "Physical" else attacker.spa
    stab = md.type_ in (attacker.type1, attacker.type2)
    stab_mult = 1.5 if stab else 1.0
    eff = get_effectiveness(md.type_, defender.type1, defender.type2)
    eff, immune = apply_ability_immunity(eff, md.type_, defender_abilities)
    score = md.power * _expected_hits(md.min_hits, md.max_hits) * base * stab_mult * eff
    return score, stab, eff, immune


def select_best_move(
    attacker: Pokemon,
    defender: Pokemon,
    candidates: list[MoveData],
    defender_abilities: list[str],
) -> MoveChoice | None:
    """Pick the highest-scoring damaging move against this defender, or None."""
    damaging = [c for c in candidates if c.power > 0 and c.category in ("Physical", "Special")]
    if not damaging:
        return None

    ranked = []
    for md in damaging:
        score, stab, eff, immune = score_move(attacker, defender, md, defender_abilities)
        ranked.append((score, stab, eff, immune, md))

    # Highest score, then highest power, then name (deterministic tie-break).
    ranked.sort(key=lambda r: (-r[0], -r[4].power, r[4].name))
    score, stab, eff, immune, md = ranked[0]

    eff_hits = _expected_hits(md.min_hits, md.max_hits)
    return MoveChoice(
        move=Move(
            power=md.power, type_=md.type_, category=md.category, name=md.name,
            name_ko=md.name_ko, hits=eff_hits,
            hits_label=_hits_label(md.min_hits, md.max_hits, eff_hits),
        ),
        stab=stab,
        effectiveness=eff,
        immune_ability=immune,
        score=score,
        considered=len(damaging),
    )


def first_striker(speed_a: int, speed_b: int) -> str:
    if speed_a > speed_b:
        return "A"
    if speed_b > speed_a:
        return "B"
    return "Tie"


def decide_winner(a_hits: int | None, b_hits: int | None, first: str) -> str:
    """Decide a simplified 1v1 from guaranteed KO counts and who moves first.

    a_hits = hits A needs to KO B; b_hits = hits B needs to KO A. None means
    "cannot guarantee a KO" (immunity or insufficient damage).
    """
    if a_hits is None and b_hits is None:
        return "Tie"
    if a_hits is None:
        return "B"
    if b_hits is None:
        return "A"
    if first == "A":
        return "A" if a_hits <= b_hits else "B"
    if first == "B":
        return "B" if b_hits <= a_hits else "A"
    # Speed tie: whoever needs strictly fewer hits; otherwise a coin-flip.
    if a_hits < b_hits:
        return "A"
    if b_hits < a_hits:
        return "B"
    return "Tie"


def _fetch_moves(slugs: list[str], get_move: Callable[[str], MoveData | None]) -> list[MoveData]:
    out: list[MoveData] = []
    for slug in slugs:
        md = get_move(slug)
        if md is not None:
            out.append(md)
    return out


def _direction(
    attacker: Pokemon,
    defender: Pokemon,
    candidates: list[MoveData],
    defender_abilities: list[str],
    level: int,
) -> DirectionResult:
    choice = select_best_move(attacker, defender, candidates, defender_abilities)
    if choice is None:
        return DirectionResult(attacker, defender, None, None, None, None)

    matrix = generate_damage_matrix(
        attacker, defender, choice.move, level=level, effectiveness=choice.effectiveness
    )
    rep_range = matrix.cells[REP_ATK_ROW][REP_DEF_COL]
    rep_ko = ko_result(rep_range.min_dmg, rep_range.max_dmg, matrix.defender_hps[REP_DEF_COL])
    return DirectionResult(attacker, defender, choice, matrix, rep_range, rep_ko)


def _label(pokemon: Pokemon, key: str) -> str:
    return f"{pokemon.display_name}({key})"


def _verdict(result_a: Pokemon, result_b: Pokemon, a_to_b: DirectionResult,
             b_to_a: DirectionResult, first: str, winner: str) -> str:
    from i18n import t, disp

    a_ko = a_to_b.rep_ko.label if a_to_b.rep_ko else t("no_dmg_short")
    b_ko = b_to_a.rep_ko.label if b_to_a.rep_ko else t("no_dmg_short")
    a_name, b_name = disp(result_a), disp(result_b)
    first_name = {"A": a_name, "B": b_name, "Tie": t("first_tie")}[first]
    if winner == "Tie":
        return t("verdict_tie", first=first_name, a=a_name, ako=a_ko, b=b_name, bko=b_ko)
    win_name = a_name if winner == "A" else b_name
    return t("verdict_win", win=win_name, first=first_name,
             a=a_name, b=b_name, ako=a_ko, bko=b_ko)


def simulate(
    pokemon_a: Pokemon,
    pokemon_b: Pokemon,
    level: int = 50,
    *,
    get_species: Callable[[str], SpeciesInfo | None] = _default_get_species,
    get_move: Callable[[str], MoveData | None] = _default_get_move,
    slug_a: str | None = None,
    slug_b: str | None = None,
) -> FaceoffResult:
    slug_a = slug_a or pokeapi_slug(pokemon_a)
    slug_b = slug_b or pokeapi_slug(pokemon_b)

    species_a = get_species(slug_a)
    species_b = get_species(slug_b)
    abilities_a = list(species_a.abilities) if species_a else []
    abilities_b = list(species_b.abilities) if species_b else []
    learn_a = species_a.learnset if species_a else []
    learn_b = species_b.learnset if species_b else []

    cand_a = _fetch_moves(learn_a, get_move)
    cand_b = _fetch_moves(learn_b, get_move)

    a_to_b = _direction(pokemon_a, pokemon_b, cand_a, abilities_b, level)
    b_to_a = _direction(pokemon_b, pokemon_a, cand_b, abilities_a, level)

    speed_a = calc_speed(pokemon_a.spe, ev=REP_SPEED_EV, nature=REP_SPEED_NATURE, level=level)
    speed_b = calc_speed(pokemon_b.spe, ev=REP_SPEED_EV, nature=REP_SPEED_NATURE, level=level)
    first = first_striker(speed_a, speed_b)

    a_hits = a_to_b.rep_ko.guaranteed_hits if a_to_b.rep_ko else None
    b_hits = b_to_a.rep_ko.guaranteed_hits if b_to_a.rep_ko else None
    winner = decide_winner(a_hits, b_hits, first)
    verdict = _verdict(pokemon_a, pokemon_b, a_to_b, b_to_a, first, winner)

    from i18n import t

    assumptions = [
        t("assume_spread", level=level),
        t("assume_move"),
        t("assume_first"),
    ]

    return FaceoffResult(
        pokemon_a=pokemon_a,
        pokemon_b=pokemon_b,
        level=level,
        a_to_b=a_to_b,
        b_to_a=b_to_a,
        speed_a=speed_a,
        speed_b=speed_b,
        first=first,
        winner=winner,
        verdict=verdict,
        abilities_a=abilities_a,
        abilities_b=abilities_b,
        assumptions=assumptions,
    )

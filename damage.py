import dataclasses
import math

from pokemon import Pokemon


# ---------------------------------------------------------------------------
# Type effectiveness chart (Gen VI–IX)
# Only non-1.0 entries stored; missing = 1.0
# ---------------------------------------------------------------------------
TYPE_CHART: dict[str, dict[str, float]] = {
    "Normal":   {"Rock": 0.5, "Ghost": 0.0, "Steel": 0.5},
    "Fire":     {"Fire": 0.5, "Water": 0.5, "Grass": 2.0, "Ice": 2.0,
                 "Bug": 2.0, "Rock": 0.5, "Dragon": 0.5, "Steel": 2.0},
    "Water":    {"Fire": 2.0, "Water": 0.5, "Grass": 0.5, "Ground": 2.0,
                 "Rock": 2.0, "Dragon": 0.5},
    "Electric": {"Water": 2.0, "Electric": 0.5, "Grass": 0.5, "Ground": 0.0,
                 "Flying": 2.0, "Dragon": 0.5},
    "Grass":    {"Fire": 0.5, "Water": 2.0, "Grass": 0.5, "Poison": 0.5,
                 "Ground": 2.0, "Flying": 0.5, "Bug": 0.5, "Rock": 2.0,
                 "Dragon": 0.5, "Steel": 0.5},
    "Ice":      {"Fire": 0.5, "Water": 0.5, "Grass": 2.0, "Ice": 0.5,
                 "Ground": 2.0, "Flying": 2.0, "Dragon": 2.0, "Steel": 0.5},
    "Fighting": {"Normal": 2.0, "Ice": 2.0, "Poison": 0.5, "Flying": 0.5,
                 "Psychic": 0.5, "Bug": 0.5, "Rock": 2.0, "Ghost": 0.0,
                 "Dark": 2.0, "Steel": 2.0, "Fairy": 0.5},
    "Poison":   {"Grass": 2.0, "Poison": 0.5, "Ground": 0.5, "Rock": 0.5,
                 "Ghost": 0.5, "Steel": 0.0, "Fairy": 2.0},
    "Ground":   {"Fire": 2.0, "Electric": 2.0, "Grass": 0.5, "Poison": 2.0,
                 "Flying": 0.0, "Bug": 0.5, "Rock": 2.0, "Steel": 2.0},
    "Flying":   {"Electric": 0.5, "Grass": 2.0, "Fighting": 2.0,
                 "Bug": 2.0, "Rock": 0.5, "Steel": 0.5},
    "Psychic":  {"Fighting": 2.0, "Poison": 2.0, "Psychic": 0.5,
                 "Dark": 0.0, "Steel": 0.5},
    "Bug":      {"Fire": 0.5, "Grass": 2.0, "Fighting": 0.5, "Poison": 0.5,
                 "Flying": 0.5, "Psychic": 2.0, "Ghost": 0.5, "Dark": 2.0,
                 "Steel": 0.5, "Fairy": 0.5},
    "Rock":     {"Fire": 2.0, "Ice": 2.0, "Fighting": 0.5, "Ground": 0.5,
                 "Flying": 2.0, "Bug": 2.0, "Steel": 0.5},
    "Ghost":    {"Normal": 0.0, "Psychic": 2.0, "Ghost": 2.0, "Dark": 0.5},
    "Dragon":   {"Dragon": 2.0, "Steel": 0.5, "Fairy": 0.0},
    "Dark":     {"Fighting": 0.5, "Psychic": 2.0, "Ghost": 2.0,
                 "Dark": 0.5, "Fairy": 0.5},
    "Steel":    {"Fire": 0.5, "Water": 0.5, "Electric": 0.5, "Ice": 2.0,
                 "Rock": 2.0, "Steel": 0.5, "Fairy": 2.0},
    "Fairy":    {"Fire": 0.5, "Fighting": 2.0, "Poison": 0.5,
                 "Dragon": 2.0, "Dark": 2.0, "Steel": 0.5},
}

ALL_TYPES: list[str] = list(TYPE_CHART.keys())


def get_effectiveness(atk_type: str, def_type1: str, def_type2: str) -> float:
    chart = TYPE_CHART.get(atk_type, {})
    e1 = chart.get(def_type1, 1.0)
    e2 = chart.get(def_type2, 1.0) if def_type2 else 1.0
    return e1 * e2


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class Move:
    power: int
    type_: str
    category: str   # "Physical" or "Special"
    name: str = ""
    name_ko: str = ""        # localized Korean name for display
    hits: int = 1            # number of strikes per use (연속기); 1 for single-hit
    hits_label: str = ""     # human label e.g. "2~5회 연속 (3회 가정)"


@dataclasses.dataclass
class AttackerScenario:
    label: str
    ev: int
    nature: float
    nature_label: str


@dataclasses.dataclass
class DefenderScenario:
    label: str
    ev: int
    nature: float
    nature_label: str


@dataclasses.dataclass
class DamageRange:
    min_dmg: int
    max_dmg: int
    min_pct: float
    max_pct: float
    crit_max: int
    crit_max_pct: float


@dataclasses.dataclass
class DamageMatrix:
    attacker: Pokemon
    defender: Pokemon
    move: Move
    level: int
    stab: bool
    effectiveness: float
    attacker_scenarios: list[AttackerScenario]
    defender_scenarios: list[DefenderScenario]
    cells: list[list[DamageRange]]   # [attacker_row][defender_col]
    defender_hps: list[int]          # one per defender scenario (HP doesn't vary with Def EV)


# ---------------------------------------------------------------------------
# Scenario constants
# ---------------------------------------------------------------------------
ATTACKER_SCENARIOS: list[AttackerScenario] = [
    AttackerScenario("No Invest",    ev=0,   nature=1.0, nature_label="Neutral"),
    AttackerScenario("252 Neutral",  ev=252, nature=1.0, nature_label="Neutral"),
    AttackerScenario("252 +Atk/SpA", ev=252, nature=1.1, nature_label="+Atk/SpA"),
]

DEFENDER_SCENARIOS: list[DefenderScenario] = [
    DefenderScenario("No Invest",    ev=0,   nature=1.0, nature_label="Neutral"),
    DefenderScenario("252 Neutral",  ev=252, nature=1.0, nature_label="Neutral"),
    DefenderScenario("252 +Def/SpD", ev=252, nature=1.1, nature_label="+Def/SpD"),
]


# ---------------------------------------------------------------------------
# Stat formulas
# ---------------------------------------------------------------------------
def calc_stat(base: int, iv: int = 31, ev: int = 0,
              nature: float = 1.0, level: int = 50) -> int:
    return math.floor(
        (math.floor((2 * base + iv + math.floor(ev / 4)) * level / 100) + 5)
        * nature
    )


def calc_hp(base: int, iv: int = 31, ev: int = 0, level: int = 50) -> int:
    return (
        math.floor((2 * base + iv + math.floor(ev / 4)) * level / 100)
        + level + 10
    )


# ---------------------------------------------------------------------------
# Core damage calculation
# ---------------------------------------------------------------------------
def calc_damage(
    atk_stat: int,
    def_stat: int,
    defender_hp: int,
    move: Move,
    stab: bool,
    effectiveness: float,
    level: int = 50,
) -> DamageRange:
    # Base damage (three nested floors — game-accurate, do NOT collapse)
    base = (
        math.floor(
            math.floor(
                math.floor(2 * level / 5 + 2) * move.power * atk_stat / def_stat
            ) / 50
        ) + 2
    )

    # Apply STAB then effectiveness with sequential floors (game-accurate order).
    # The random roll (0.85–1.00) is applied to the BASE damage FIRST, then STAB,
    # then type — matching the cartridge / Pokemon Showdown order. Deriving the
    # low roll from the final number (floor(after_eff * 0.85)) is off by ±1.
    stab_val = 1.5 if stab else 1.0

    def _roll(factor: float) -> int:
        rolled = math.floor(base * factor)
        return math.floor(math.floor(rolled * stab_val) * effectiveness)

    # Multi-hit (연속기): each strike is calculated independently, so the total
    # is per-hit damage times the number of hits (min/max bound each roll).
    hits = move.hits if move.hits >= 1 else 1
    per_hit_max = _roll(1.0)
    per_hit_min = _roll(0.85)
    max_dmg = per_hit_max * hits
    min_dmg = per_hit_min * hits

    min_pct = round(min_dmg / defender_hp * 100, 1)
    max_pct = round(max_dmg / defender_hp * 100, 1)

    crit_max = math.floor(per_hit_max * 1.5) * hits
    crit_max_pct = round(crit_max / defender_hp * 100, 1)

    return DamageRange(
        min_dmg=min_dmg,
        max_dmg=max_dmg,
        min_pct=min_pct,
        max_pct=max_pct,
        crit_max=crit_max,
        crit_max_pct=crit_max_pct,
    )


def generate_damage_matrix(
    attacker: Pokemon,
    defender: Pokemon,
    move: Move,
    level: int = 50,
    effectiveness: float | None = None,
) -> DamageMatrix:
    stab = move.type_ in (attacker.type1, attacker.type2)
    if effectiveness is None:
        effectiveness = get_effectiveness(move.type_, defender.type1, defender.type2)

    # HP does not depend on Def/SpD EV — compute once per scenario (all equal)
    defender_hps = [calc_hp(defender.hp, level=level) for _ in DEFENDER_SCENARIOS]

    cells: list[list[DamageRange]] = []
    for a_scen in ATTACKER_SCENARIOS:
        atk_base = attacker.atk if move.category == "Physical" else attacker.spa
        atk_stat = calc_stat(atk_base, ev=a_scen.ev, nature=a_scen.nature, level=level)

        row: list[DamageRange] = []
        for d_idx, d_scen in enumerate(DEFENDER_SCENARIOS):
            def_base = defender.def_ if move.category == "Physical" else defender.spd
            def_stat = calc_stat(def_base, ev=d_scen.ev, nature=d_scen.nature, level=level)

            dr = calc_damage(
                atk_stat=atk_stat,
                def_stat=def_stat,
                defender_hp=defender_hps[d_idx],
                move=move,
                stab=stab,
                effectiveness=effectiveness,
                level=level,
            )
            row.append(dr)
        cells.append(row)

    return DamageMatrix(
        attacker=attacker,
        defender=defender,
        move=move,
        level=level,
        stab=stab,
        effectiveness=effectiveness,
        attacker_scenarios=ATTACKER_SCENARIOS,
        defender_scenarios=DEFENDER_SCENARIOS,
        cells=cells,
        defender_hps=defender_hps,
    )


# ---------------------------------------------------------------------------
# KO determination
# ---------------------------------------------------------------------------
@dataclasses.dataclass
class KOResult:
    guaranteed_hits: int | None   # min hits to KO at the MINIMUM (0.85) roll every time; None if min_dmg <= 0
    best_hits: int | None         # min hits at the MAXIMUM roll every time; None if max_dmg <= 0 (immune/no damage)
    label: str                    # Korean human-readable verdict


def ko_result(min_dmg: int, max_dmg: int, hp: int) -> KOResult:
    from i18n import t

    if max_dmg <= 0:
        return KOResult(None, None, t("ko_none"))

    best = math.ceil(hp / max_dmg)
    guaranteed = math.ceil(hp / min_dmg) if min_dmg > 0 else None

    if guaranteed == 1:
        label = t("ko_ohko")
    elif guaranteed is not None and guaranteed == best:
        label = t("ko_nhko", n=guaranteed)
    elif guaranteed is not None:
        label = t("ko_rangehko", best=best, guar=guaranteed)
    else:
        label = t("ko_minhko", best=best)

    return KOResult(guaranteed_hits=guaranteed, best_hits=best, label=label)

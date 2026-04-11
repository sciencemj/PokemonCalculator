import dataclasses
import math

from pokemon import Pokemon


@dataclasses.dataclass
class SpeedScenario:
    label: str
    iv: int
    ev: int
    nature: float
    nature_label: str
    scarf: bool

    def calc(self, base: int, level: int = 50) -> int:
        stat = math.floor(
            (math.floor((2 * base + self.iv + math.floor(self.ev / 4)) * level / 100) + 5)
            * self.nature
        )
        if self.scarf:
            stat = math.floor(stat * 1.5)
        return stat


# Standard competitive scenarios
SCENARIOS = [
    SpeedScenario("Max Speed + Scarf", iv=31, ev=252, nature=1.1, nature_label="+Spe", scarf=True),
    SpeedScenario("Max Speed", iv=31, ev=252, nature=1.1, nature_label="+Spe", scarf=False),
    SpeedScenario("Neutral Max", iv=31, ev=252, nature=1.0, nature_label="Neutral", scarf=False),
    SpeedScenario("No Investment", iv=31, ev=0, nature=1.0, nature_label="Neutral", scarf=False),
    SpeedScenario("Min Speed", iv=0, ev=0, nature=0.9, nature_label="-Spe", scarf=False),
]


@dataclasses.dataclass
class SpeedRow:
    scenario: SpeedScenario
    speed_a: int
    speed_b: int

    @property
    def faster(self) -> str:
        if self.speed_a > self.speed_b:
            return "A"
        elif self.speed_b > self.speed_a:
            return "B"
        return "Tie"


@dataclasses.dataclass
class OvertakeCell:
    """One cell in the overtake matrix: min EV to outspeed a target, or None if impossible."""
    required_ev: int | None
    result_speed: int | None


@dataclasses.dataclass
class OvertakeMatrix:
    """Matrix showing how pokemon can outspeed opponent at various configurations."""
    pokemon: Pokemon
    opponent: Pokemon
    # row labels = attacker configs (nature + scarf combos)
    row_labels: list[str]
    # col labels = opponent target speed states
    col_labels: list[str]
    col_speeds: list[int]  # actual speed values for each target column
    # cells[row][col] = OvertakeCell
    cells: list[list[OvertakeCell]]


@dataclasses.dataclass
class SpeedComparison:
    pokemon_a: Pokemon
    pokemon_b: Pokemon
    level: int
    rows: list[SpeedRow]
    overtake_a: OvertakeMatrix  # How A can outspeed B
    overtake_b: OvertakeMatrix  # How B can outspeed A


def calc_speed(base: int, iv: int = 31, ev: int = 252, nature: float = 1.1,
               scarf: bool = False, level: int = 50) -> int:
    stat = math.floor(
        (math.floor((2 * base + iv + math.floor(ev / 4)) * level / 100) + 5)
        * nature
    )
    if scarf:
        stat = math.floor(stat * 1.5)
    return stat


def find_min_ev_to_outspeed(base: int, target_speed: int, nature: float,
                            scarf: bool, level: int = 50) -> int | None:
    """Find minimum EV (0-252) needed to reach target_speed + 1."""
    for ev in range(0, 253, 4):
        spd = calc_speed(base, iv=31, ev=ev, nature=nature, scarf=scarf, level=level)
        if spd > target_speed:
            return ev
    return None


ATTACKER_CONFIGS = [
    ("+Spe", 1.1, False),
    ("Neutral", 1.0, False),
    ("+Spe + Scarf", 1.1, True),
    ("Neutral + Scarf", 1.0, True),
]

TARGET_SCENARIOS = [
    ("No Invest", 31, 0, 1.0, False),
    ("Max Speed", 31, 252, 1.1, False),
    ("Max + Scarf", 31, 252, 1.1, True),
]


def generate_overtake_matrix(pokemon: Pokemon, opponent: Pokemon,
                             level: int) -> OvertakeMatrix:
    """Build a matrix: rows=pokemon's configs, cols=opponent's target speed states."""
    col_labels = []
    col_speeds = []
    for label, iv, ev, nature, scarf in TARGET_SCENARIOS:
        spd = calc_speed(opponent.spe, iv=iv, ev=ev, nature=nature, scarf=scarf, level=level)
        col_labels.append(f"{label}\n({spd})")
        col_speeds.append(spd)

    row_labels = [label for label, _, _ in ATTACKER_CONFIGS]
    cells: list[list[OvertakeCell]] = []

    for _, nature, scarf in ATTACKER_CONFIGS:
        row: list[OvertakeCell] = []
        for target_speed in col_speeds:
            ev = find_min_ev_to_outspeed(pokemon.spe, target_speed, nature, scarf, level)
            if ev is not None:
                result_speed = calc_speed(pokemon.spe, iv=31, ev=ev, nature=nature,
                                          scarf=scarf, level=level)
                row.append(OvertakeCell(required_ev=ev, result_speed=result_speed))
            else:
                row.append(OvertakeCell(required_ev=None, result_speed=None))
        cells.append(row)

    return OvertakeMatrix(
        pokemon=pokemon,
        opponent=opponent,
        row_labels=row_labels,
        col_labels=col_labels,
        col_speeds=col_speeds,
        cells=cells,
    )


def compare(pokemon_a: Pokemon, pokemon_b: Pokemon, level: int = 50) -> SpeedComparison:
    rows = []
    for scenario in SCENARIOS:
        speed_a = scenario.calc(pokemon_a.spe, level)
        speed_b = scenario.calc(pokemon_b.spe, level)
        rows.append(SpeedRow(scenario=scenario, speed_a=speed_a, speed_b=speed_b))

    overtake_a = generate_overtake_matrix(pokemon_a, pokemon_b, level)
    overtake_b = generate_overtake_matrix(pokemon_b, pokemon_a, level)

    return SpeedComparison(
        pokemon_a=pokemon_a,
        pokemon_b=pokemon_b,
        level=level,
        rows=rows,
        overtake_a=overtake_a,
        overtake_b=overtake_b,
    )

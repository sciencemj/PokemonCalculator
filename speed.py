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
class OvertakeInfo:
    description: str
    pokemon_name: str
    required_ev: int | None
    required_nature: str
    required_scarf: bool


@dataclasses.dataclass
class SpeedComparison:
    pokemon_a: Pokemon
    pokemon_b: Pokemon
    level: int
    rows: list[SpeedRow]
    overtakes: list[OvertakeInfo]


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


def generate_overtake_analysis(slower: Pokemon, faster: Pokemon,
                               faster_max_speed: int, level: int) -> list[OvertakeInfo]:
    """Figure out what the slower Pokemon needs to outspeed the faster one at max speed."""
    results: list[OvertakeInfo] = []

    configs = [
        ("+Spe", 1.1, False),
        ("+Spe + Scarf", 1.1, True),
        ("Neutral", 1.0, False),
        ("Neutral + Scarf", 1.0, True),
    ]

    for label, nature, scarf in configs:
        ev = find_min_ev_to_outspeed(slower.spe, faster_max_speed, nature, scarf, level)
        if ev is not None:
            speed = calc_speed(slower.spe, iv=31, ev=ev, nature=nature, scarf=scarf, level=level)
            results.append(OvertakeInfo(
                description=f"{slower.display_name} ({label}, {ev}EV) -> {speed} speed",
                pokemon_name=slower.display_name,
                required_ev=ev,
                required_nature=label,
                required_scarf=scarf,
            ))

    return results


def compare(pokemon_a: Pokemon, pokemon_b: Pokemon, level: int = 50) -> SpeedComparison:
    rows = []
    for scenario in SCENARIOS:
        speed_a = scenario.calc(pokemon_a.spe, level)
        speed_b = scenario.calc(pokemon_b.spe, level)
        rows.append(SpeedRow(scenario=scenario, speed_a=speed_a, speed_b=speed_b))

    # Max speed (no scarf) for overtake analysis
    max_a = calc_speed(pokemon_a.spe, iv=31, ev=252, nature=1.1, level=level)
    max_b = calc_speed(pokemon_b.spe, iv=31, ev=252, nature=1.1, level=level)

    overtakes: list[OvertakeInfo] = []
    if max_a > max_b:
        overtakes = generate_overtake_analysis(pokemon_b, pokemon_a, max_a, level)
    elif max_b > max_a:
        overtakes = generate_overtake_analysis(pokemon_a, pokemon_b, max_b, level)

    return SpeedComparison(
        pokemon_a=pokemon_a,
        pokemon_b=pokemon_b,
        level=level,
        rows=rows,
        overtakes=overtakes,
    )

"""generate_damage_matrix should accept an optional effectiveness override so
callers (e.g. the face-off sim) can inject ability-based immunity (Levitate)."""

import damage
from pokemon import Pokemon


def _mon(**kw) -> Pokemon:
    base = dict(
        ndex=1, name="X", form="", type1="Normal", type2="",
        hp=100, atk=100, def_=100, spa=100, spd=100, spe=100,
    )
    base.update(kw)
    return Pokemon(**base)


def test_override_zero_zeros_every_cell():
    atk = _mon(name="A", type1="Ground")
    dfn = _mon(name="B", type1="Flying")  # Ground vs Flying is normally 0 anyway; force via override
    move = damage.Move(power=100, type_="Ground", category="Physical")
    m = damage.generate_damage_matrix(atk, dfn, move, level=50, effectiveness=0.0)
    assert m.effectiveness == 0.0
    for row in m.cells:
        for cell in row:
            assert cell.min_dmg == 0
            assert cell.max_dmg == 0


def test_override_replaces_type_chart_value():
    atk = _mon(name="A", type1="Water")
    dfn = _mon(name="B", type1="Fire")  # Water vs Fire = 2.0 by the chart
    move = damage.Move(power=100, type_="Water", category="Physical")

    default = damage.generate_damage_matrix(atk, dfn, move, level=50)
    assert default.effectiveness == 2.0

    override = damage.generate_damage_matrix(atk, dfn, move, level=50, effectiveness=1.0)
    assert override.effectiveness == 1.0
    assert override.cells[0][0].max_dmg < default.cells[0][0].max_dmg


def test_default_none_is_backward_compatible():
    atk = _mon(name="A", type1="Fire")
    dfn = _mon(name="B", type1="Grass")  # Fire vs Grass = 2.0
    move = damage.Move(power=90, type_="Fire", category="Special")
    m = damage.generate_damage_matrix(atk, dfn, move, level=50)
    assert m.effectiveness == 2.0

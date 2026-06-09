"""Multi-hit (연속기) moves: total damage = per-hit damage x hit count."""

import damage


def test_default_single_hit_unchanged():
    m = damage.Move(power=100, type_="Normal", category="Physical")
    dr = damage.calc_damage(100, 100, 100, m, stab=False, effectiveness=1.0, level=50)
    assert dr.max_dmg == 46
    assert dr.min_dmg == 39


def test_multi_hit_multiplies_total():
    single = damage.Move(power=25, type_="Grass", category="Physical")          # hits=1
    multi = damage.Move(power=25, type_="Grass", category="Physical", hits=3)   # 3-hit

    dr1 = damage.calc_damage(100, 100, 200, single, stab=False, effectiveness=1.0, level=50)
    dr3 = damage.calc_damage(100, 100, 200, multi, stab=False, effectiveness=1.0, level=50)

    assert dr3.min_dmg == dr1.min_dmg * 3
    assert dr3.max_dmg == dr1.max_dmg * 3
    assert dr3.max_pct == round(dr1.max_dmg * 3 / 200 * 100, 1)
    # KO verdict reflects the multi-hit total.
    ko1 = damage.ko_result(dr1.min_dmg, dr1.max_dmg, 200)
    ko3 = damage.ko_result(dr3.min_dmg, dr3.max_dmg, 200)
    assert ko3.guaranteed_hits is not None
    assert ko3.guaranteed_hits <= ko1.guaranteed_hits  # 3 strikes per use -> fewer uses to KO

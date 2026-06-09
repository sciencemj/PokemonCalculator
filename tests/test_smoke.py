"""Smoke test: verify pytest harness and that existing modules import."""


def test_damage_module_imports():
    import damage

    assert hasattr(damage, "calc_damage")
    assert hasattr(damage, "get_effectiveness")


def test_existing_damage_formula_known_value():
    # Sanity anchor on the existing formula so refactors stay honest.
    import damage

    move = damage.Move(power=100, type_="Normal", category="Physical")
    dr = damage.calc_damage(
        atk_stat=100, def_stat=100, defender_hp=100,
        move=move, stab=False, effectiveness=1.0, level=50,
    )
    # base = floor(floor(floor(2*50/5+2)*100*100/100)/50)+2 = floor(floor(22*100)/50)+2
    #      = floor(2200/50)+2 = 44+2 = 46
    assert dr.max_dmg == 46
    assert dr.min_dmg == 39  # floor(46*0.85)

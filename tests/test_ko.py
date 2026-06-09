import damage


def test_clean_nhko_min_equals_best():
    r = damage.ko_result(39, 46, 100)
    assert isinstance(r, damage.KOResult)
    assert r.guaranteed_hits == 3
    assert r.best_hits == 3
    assert r.label == "확정 3타 (3HKO)"


def test_guaranteed_ohko():
    r = damage.ko_result(120, 140, 100)
    assert r.guaranteed_hits == 1
    assert r.best_hits == 1
    assert r.label == "확정 1타 (OHKO)"


def test_random_range_best_below_guaranteed():
    r = damage.ko_result(40, 60, 100)
    assert r.best_hits == 2
    assert r.guaranteed_hits == 3
    assert r.label == "2~3타 (난수 2타)"


def test_no_damage_immune():
    r = damage.ko_result(0, 0, 100)
    assert r.guaranteed_hits is None
    assert r.best_hits is None
    assert r.label == "데미지 없음 (무효)"


def test_min_zero_but_max_positive():
    r = damage.ko_result(0, 1, 100)
    assert r.guaranteed_hits is None
    assert r.best_hits == 100
    assert r.label == "최소 100타 (난수)"

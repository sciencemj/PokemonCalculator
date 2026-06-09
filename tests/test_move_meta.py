"""parse_move also extracts the Korean name and multi-hit (연속기) hit counts."""

import movedex


def test_parse_move_korean_name_and_single_hit():
    data = {
        "name": "outrage", "power": 120,
        "type": {"name": "dragon"}, "damage_class": {"name": "physical"},
        "names": [
            {"name": "역린", "language": {"name": "ko"}},
            {"name": "Outrage", "language": {"name": "en"}},
        ],
        "meta": {"min_hits": None, "max_hits": None},
    }
    md = movedex.parse_move(data)
    assert md.name_ko == "역린"
    assert md.min_hits == 1
    assert md.max_hits == 1


def test_parse_move_multi_hit():
    data = {
        "name": "bullet-seed", "power": 25,
        "type": {"name": "grass"}, "damage_class": {"name": "physical"},
        "names": [{"name": "씨앗기관총", "language": {"name": "ko"}}],
        "meta": {"min_hits": 2, "max_hits": 5},
    }
    md = movedex.parse_move(data)
    assert md.name_ko == "씨앗기관총"
    assert md.min_hits == 2
    assert md.max_hits == 5


def test_parse_move_missing_names_and_meta_defaults():
    data = {
        "name": "earthquake", "power": 100,
        "type": {"name": "ground"}, "damage_class": {"name": "physical"},
    }
    md = movedex.parse_move(data)
    assert md.name_ko == ""
    assert md.min_hits == 1
    assert md.max_hits == 1

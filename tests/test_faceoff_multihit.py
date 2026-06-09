"""Face-off honors multi-hit (연속기) expected output in selection, and carries
the Korean name + hit label onto the chosen Move."""

import faceoff
from pokemon import Pokemon
from movedex import MoveData


def _mon(**kw) -> Pokemon:
    base = dict(ndex=1, name="X", form="", type1="Normal", type2="",
                hp=100, atk=100, def_=100, spa=100, spd=100, spe=100)
    base.update(kw)
    return Pokemon(**base)


def test_expected_hits():
    assert faceoff._expected_hits(1, 1) == 1
    assert faceoff._expected_hits(2, 2) == 2
    assert faceoff._expected_hits(2, 5) == 3   # modern 2-5 distribution, E=3.0
    assert faceoff._expected_hits(10, 10) == 10


def test_select_prefers_multihit_by_expected_output():
    atk = _mon(type1="Normal", atk=120, spa=50)
    dfn = _mon(type1="Normal")
    cands = [
        MoveData("tackle", 40, "Normal", "Physical", name_ko="몸통박치기"),
        MoveData("tail-slap", 25, "Normal", "Physical", name_ko="꼬리치기",
                 min_hits=2, max_hits=5),
    ]
    choice = faceoff.select_best_move(atk, dfn, cands, [])
    # 25 * 3 expected hits = 75 effective > tackle 40 -> tail-slap chosen.
    assert choice.move.name == "tail-slap"
    assert choice.move.name_ko == "꼬리치기"
    assert choice.move.hits == 3
    assert "연속" in choice.move.hits_label


def test_single_hit_move_has_no_hit_label():
    atk = _mon(type1="Normal", atk=120)
    cands = [MoveData("tackle", 40, "Normal", "Physical", name_ko="몸통박치기")]
    choice = faceoff.select_best_move(atk, _mon(type1="Normal"), cands, [])
    assert choice.move.hits == 1
    assert choice.move.hits_label == ""
    assert choice.move.name_ko == "몸통박치기"

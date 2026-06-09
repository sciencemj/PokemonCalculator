"""llm.build_faceoff_prompt summarizes a FaceoffResult for the analyst LLM."""

import faceoff
import llm
from pokemon import Pokemon
from movedex import MoveData, SpeciesInfo


def _mon(**kw) -> Pokemon:
    base = dict(
        ndex=1, name="X", form="", type1="Normal", type2="",
        hp=100, atk=100, def_=100, spa=100, spd=100, spe=100,
    )
    base.update(kw)
    return Pokemon(**base)


def _result() -> faceoff.FaceoffResult:
    garchomp = _mon(name="Garchomp", type1="Dragon", type2="Ground",
                    hp=108, atk=130, def_=95, spa=80, spd=85, spe=102)
    rotom = _mon(name="Rotom", form="Wash Rotom", type1="Electric", type2="Water",
                 hp=50, atk=65, def_=107, spa=105, spd=107, spe=86)
    species = {
        "garchomp": SpeciesInfo("garchomp", ["rough-skin"], ["earthquake", "dragon-claw"]),
        "rotom-wash": SpeciesInfo("rotom-wash", ["levitate"], ["hydro-pump", "thunderbolt"]),
    }
    moves = {
        "earthquake": MoveData("earthquake", 100, "Ground", "Physical"),
        "dragon-claw": MoveData("dragon-claw", 80, "Dragon", "Physical"),
        "hydro-pump": MoveData("hydro-pump", 110, "Water", "Special"),
        "thunderbolt": MoveData("thunderbolt", 90, "Electric", "Special"),
    }
    return faceoff.simulate(
        garchomp, rotom, level=50,
        get_species=lambda s: species.get(s),
        get_move=lambda s: moves.get(s),
    )


def test_build_faceoff_prompt_contains_key_facts():
    prompt = llm.build_faceoff_prompt(_result())
    assert "Garchomp" in prompt
    assert "Rotom" in prompt
    assert "dragon-claw" in prompt   # Garchomp's selected move
    assert "hydro-pump" in prompt    # Rotom-Wash's selected move
    assert "levitate" in prompt      # ability surfaced for the analyst


def test_build_faceoff_prompt_is_string():
    assert isinstance(llm.build_faceoff_prompt(_result()), str)

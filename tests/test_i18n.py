import dataclasses

import i18n
from pokemon import Pokemon


def test_default_language_is_korean():
    assert i18n.get_language() == "ko"


def test_set_and_get_language():
    i18n.set_language("en")
    assert i18n.get_language() == "en"
    i18n.set_language("ko")
    assert i18n.get_language() == "ko"


def test_unknown_language_falls_back_to_default():
    i18n.set_language("fr")
    assert i18n.get_language() == i18n.DEFAULT_LANGUAGE


def test_translate_switches_by_language():
    i18n.set_language("en")
    assert i18n.t("menu_speed") == "Speed Comparison"
    i18n.set_language("ko")
    assert i18n.t("menu_speed") == "스피드 비교"


def test_translate_formats_kwargs():
    i18n.set_language("en")
    assert i18n.t("loaded_db", n=42) == "Loaded 42 Pokemon."


def test_missing_key_returns_key():
    assert i18n.t("definitely_not_a_key") == "definitely_not_a_key"


def _mk(korean=""):
    return Pokemon(
        ndex=1, name="Garchomp", form="", type1="Dragon", type2="Ground",
        hp=108, atk=130, def_=95, spa=80, spd=85, spe=102, korean=korean,
    )


def test_disp_korean_when_ko_and_korean_present():
    i18n.set_language("ko")
    assert i18n.disp(_mk(korean="한카리아스")) == "한카리아스"


def test_disp_english_in_en_mode():
    i18n.set_language("en")
    assert i18n.disp(_mk(korean="한카리아스")) == "Garchomp"


def test_disp_falls_back_to_english_when_no_korean():
    i18n.set_language("ko")
    assert i18n.disp(_mk(korean="")) == "Garchomp"

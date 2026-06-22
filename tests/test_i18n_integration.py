"""Prove the bilingual switch reaches the business-logic labels, not just the
catalog: KO verdicts, multi-hit labels, and the LLM language instruction."""

import i18n
import damage
import faceoff
import llm


def test_ko_result_labels_english():
    i18n.set_language("en")
    assert damage.ko_result(120, 140, 100).label == "Guaranteed OHKO"
    assert damage.ko_result(39, 46, 100).label == "Guaranteed 3HKO"
    assert damage.ko_result(0, 0, 100).label == "No damage (immune)"


def test_ko_result_labels_korean_default():
    # No set_language call -> default ko (conftest reset guarantees it).
    assert damage.ko_result(120, 140, 100).label == "확정 1타 (OHKO)"


def test_hits_label_english():
    i18n.set_language("en")
    assert faceoff._hits_label(2, 5, 3) == "2–5 hits (3 assumed)"
    assert faceoff._hits_label(2, 2, 2) == "2 hits"
    assert faceoff._hits_label(1, 1, 1) == ""


def test_hits_label_korean():
    assert faceoff._hits_label(2, 5, 3) == "2~5회 연속 (3회 가정)"


def test_llm_language_instruction_follows_ui():
    i18n.set_language("en")
    assert "English" in llm._lang_instruction()
    i18n.set_language("ko")
    assert "Korean" in llm._lang_instruction() or "한국어" in llm._lang_instruction()

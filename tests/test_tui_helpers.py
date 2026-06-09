"""Pure input-validation helpers used by the TUI prompts."""

import tui


def test_is_cancel_recognizes_quit_tokens():
    for token in ["q", "Q", "quit", "back", "b", "exit", "cancel", "취소", "  q  "]:
        assert tui._is_cancel(token) is True


def test_is_cancel_rejects_normal_input():
    for token in ["garchomp", "rotom-wash", "1", "", "quitter"]:
        assert tui._is_cancel(token) is False


def test_needs_confirmation_below_threshold():
    assert tui._needs_confirmation(70.0) is True
    assert tui._needs_confirmation(89.9) is True


def test_no_confirmation_at_or_above_threshold():
    assert tui._needs_confirmation(90.0) is False
    assert tui._needs_confirmation(100.0) is False

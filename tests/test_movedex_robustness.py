"""A malformed-but-fresh cache file must not crash; it should be treated as a
miss and refetched. Bug: _read_envelope only checked JSON-parseability, so a
fresh envelope missing 'data' raised KeyError and a non-dict raised TypeError,
crashing the whole TUI through the unguarded simulate() call."""

import json
from datetime import datetime, timezone

import movedex


def _now() -> datetime:
    return datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_read_envelope_rejects_missing_data(tmp_path):
    p = tmp_path / "m.json"
    p.write_text(json.dumps({"fetched_at": _now().isoformat(), "ttl_days": 30}))
    assert movedex._read_envelope(p) is None


def test_read_envelope_rejects_missing_fetched_at(tmp_path):
    p = tmp_path / "m.json"
    p.write_text(json.dumps({"data": {"x": 1}}))
    assert movedex._read_envelope(p) is None


def test_read_envelope_rejects_non_dict(tmp_path):
    for content in ["123", "[1, 2, 3]", '"hi"', "true", "null"]:
        p = tmp_path / "n.json"
        p.write_text(content)
        assert movedex._read_envelope(p) is None


def test_read_envelope_accepts_well_formed(tmp_path):
    env = {"fetched_at": _now().isoformat(), "ttl_days": 30, "data": {"name": "earthquake"}}
    p = tmp_path / "ok.json"
    p.write_text(json.dumps(env))
    assert movedex._read_envelope(p) == env


def test_get_move_recovers_from_fresh_malformed_cache(tmp_path):
    # Fresh file missing 'data' must not crash; it should refetch and succeed.
    (tmp_path / "move_earthquake.json").write_text(
        json.dumps({"fetched_at": _now().isoformat(), "ttl_days": 30})
    )
    raw = {"name": "earthquake", "power": 100,
           "type": {"name": "ground"}, "damage_class": {"name": "physical"}}
    md = movedex.get_move("earthquake", fetch=lambda url: raw, cache_dir=tmp_path, now=_now())
    assert md is not None
    assert md.power == 100
    assert md.type_ == "Ground"

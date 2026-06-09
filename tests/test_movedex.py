"""Tests for movedex.py — a PokeAPI client with local JSON caching.

Network is never hit: tests inject a fake `fetch(url) -> dict` via the
dependency-injection seam exposed by get_move / get_species.
"""

import json
from datetime import datetime, timedelta, timezone

import movedex

FIXED_NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

EARTHQUAKE_JSON = {
    "name": "earthquake",
    "power": 100,
    "type": {"name": "ground"},
    "damage_class": {"name": "physical"},
}
GARCHOMP_JSON = {
    "name": "garchomp",
    "abilities": [
        {"ability": {"name": "sand-veil"}, "is_hidden": False},
        {"ability": {"name": "rough-skin"}, "is_hidden": True},
    ],
    "moves": [
        {"move": {"name": "earthquake"}},
        {"move": {"name": "dragon-claw"}},
    ],
}


class RecordingFetch:
    """Fake fetch that records calls and returns a canned payload."""

    def __init__(self, payload):
        self.payload = payload
        self.calls: list[str] = []

    def __call__(self, url):
        self.calls.append(url)
        return self.payload


class RaisingFetch:
    """Fake fetch that records calls and always raises (simulates network down)."""

    def __init__(self):
        self.calls: list[str] = []

    def __call__(self, url):
        self.calls.append(url)
        raise RuntimeError("network is down")


def _write_cache(cache_dir, filename, *, raw, fetched_at, ttl_days=30):
    cache_dir.mkdir(parents=True, exist_ok=True)
    envelope = {
        "fetched_at": fetched_at.isoformat(),
        "ttl_days": ttl_days,
        "data": raw,
    }
    (cache_dir / filename).write_text(json.dumps(envelope))


def test_parse_move_normal():
    data = {
        "name": "earthquake",
        "power": 100,
        "type": {"name": "ground"},
        "damage_class": {"name": "physical"},
    }
    md = movedex.parse_move(data)
    assert md.name == "earthquake"
    assert md.power == 100
    assert md.type_ == "Ground"
    assert md.category == "Physical"


def test_parse_move_status_null_power():
    data = {
        "name": "toxic",
        "power": None,
        "type": {"name": "poison"},
        "damage_class": {"name": "status"},
    }
    md = movedex.parse_move(data)
    assert md.name == "toxic"
    assert md.power == 0          # null power coerced to 0
    assert md.type_ == "Poison"
    assert md.category == "Status"


def test_parse_species():
    data = {
        "name": "garchomp",
        "abilities": [
            {"ability": {"name": "sand-veil"}, "is_hidden": False},
            {"ability": {"name": "rough-skin"}, "is_hidden": True},
        ],
        "moves": [
            {"move": {"name": "earthquake"}},
            {"move": {"name": "dragon-claw"}},
        ],
    }
    sp = movedex.parse_species(data)
    assert sp.name == "garchomp"
    assert sp.abilities == ["sand-veil", "rough-skin"]   # PokeAPI order preserved
    assert sp.learnset == ["earthquake", "dragon-claw"]


def test_get_move_fresh_cache_hit_avoids_fetch(tmp_path):
    _write_cache(
        tmp_path,
        "move_earthquake.json",
        raw=EARTHQUAKE_JSON,
        fetched_at=FIXED_NOW - timedelta(days=1),  # 1 day old, ttl 30 -> fresh
    )
    fetch = RaisingFetch()  # would blow up if called
    md = movedex.get_move(
        "earthquake", fetch=fetch, cache_dir=tmp_path, now=FIXED_NOW, ttl_days=30
    )
    assert md == movedex.MoveData("earthquake", 100, "Ground", "Physical")
    assert fetch.calls == []  # cache hit: network never touched


def test_get_move_cache_miss_fetches_and_writes_envelope(tmp_path):
    fetch = RecordingFetch(EARTHQUAKE_JSON)
    md = movedex.get_move(
        "earthquake", fetch=fetch, cache_dir=tmp_path, now=FIXED_NOW, ttl_days=30
    )
    assert md == movedex.MoveData("earthquake", 100, "Ground", "Physical")
    assert fetch.calls == ["https://pokeapi.co/api/v2/move/earthquake"]

    cache_file = tmp_path / "move_earthquake.json"
    assert cache_file.exists()
    env = json.loads(cache_file.read_text())
    assert env["data"] == EARTHQUAKE_JSON
    assert env["ttl_days"] == 30
    assert env["fetched_at"] == FIXED_NOW.isoformat()


def test_get_species_cache_miss_fetches_and_writes(tmp_path):
    fetch = RecordingFetch(GARCHOMP_JSON)
    sp = movedex.get_species(
        "garchomp", fetch=fetch, cache_dir=tmp_path, now=FIXED_NOW, ttl_days=30
    )
    assert sp == movedex.SpeciesInfo(
        "garchomp", ["sand-veil", "rough-skin"], ["earthquake", "dragon-claw"]
    )
    assert fetch.calls == ["https://pokeapi.co/api/v2/pokemon/garchomp"]
    cache_file = tmp_path / "pokemon_garchomp.json"
    assert cache_file.exists()
    assert json.loads(cache_file.read_text())["data"] == GARCHOMP_JSON


def test_get_move_ttl_expired_triggers_refetch(tmp_path):
    # Stale (40 days old, ttl 30) cache holding a DIFFERENT payload.
    stale_payload = {
        "name": "earthquake",
        "power": 999,                      # bogus old value
        "type": {"name": "ground"},
        "damage_class": {"name": "physical"},
    }
    _write_cache(
        tmp_path,
        "move_earthquake.json",
        raw=stale_payload,
        fetched_at=FIXED_NOW - timedelta(days=40),
        ttl_days=30,
    )
    fetch = RecordingFetch(EARTHQUAKE_JSON)  # fresh, correct payload
    md = movedex.get_move(
        "earthquake", fetch=fetch, cache_dir=tmp_path, now=FIXED_NOW, ttl_days=30
    )
    # Refetched -> correct power, and network WAS touched.
    assert md.power == 100
    assert fetch.calls == ["https://pokeapi.co/api/v2/move/earthquake"]
    # Cache overwritten with fresh data + fresh timestamp.
    env = json.loads((tmp_path / "move_earthquake.json").read_text())
    assert env["data"] == EARTHQUAKE_JSON
    assert env["fetched_at"] == FIXED_NOW.isoformat()


def test_get_move_exactly_at_ttl_boundary_is_stale(tmp_path):
    # fetched_at + ttl_days == now -> NOT fresh (strict less-than), refetch.
    _write_cache(
        tmp_path,
        "move_earthquake.json",
        raw=EARTHQUAKE_JSON,
        fetched_at=FIXED_NOW - timedelta(days=30),
        ttl_days=30,
    )
    fetch = RecordingFetch(EARTHQUAKE_JSON)
    movedex.get_move(
        "earthquake", fetch=fetch, cache_dir=tmp_path, now=FIXED_NOW, ttl_days=30
    )
    assert fetch.calls == ["https://pokeapi.co/api/v2/move/earthquake"]


def test_get_move_fetch_failure_falls_back_to_stale_cache(tmp_path):
    # Stale cache present, network down -> serve stale data rather than fail.
    _write_cache(
        tmp_path,
        "move_earthquake.json",
        raw=EARTHQUAKE_JSON,
        fetched_at=FIXED_NOW - timedelta(days=365),  # very stale
        ttl_days=30,
    )
    fetch = RaisingFetch()
    md = movedex.get_move(
        "earthquake", fetch=fetch, cache_dir=tmp_path, now=FIXED_NOW, ttl_days=30
    )
    assert md == movedex.MoveData("earthquake", 100, "Ground", "Physical")
    assert fetch.calls == ["https://pokeapi.co/api/v2/move/earthquake"]  # tried


def test_get_species_fetch_failure_falls_back_to_stale_cache(tmp_path):
    _write_cache(
        tmp_path,
        "pokemon_garchomp.json",
        raw=GARCHOMP_JSON,
        fetched_at=FIXED_NOW - timedelta(days=365),
        ttl_days=30,
    )
    fetch = RaisingFetch()
    sp = movedex.get_species(
        "garchomp", fetch=fetch, cache_dir=tmp_path, now=FIXED_NOW, ttl_days=30
    )
    assert sp == movedex.SpeciesInfo(
        "garchomp", ["sand-veil", "rough-skin"], ["earthquake", "dragon-claw"]
    )
    assert fetch.calls == ["https://pokeapi.co/api/v2/pokemon/garchomp"]


def test_get_move_returns_none_when_no_cache_and_fetch_fails(tmp_path):
    fetch = RaisingFetch()
    md = movedex.get_move(
        "earthquake", fetch=fetch, cache_dir=tmp_path, now=FIXED_NOW, ttl_days=30
    )
    assert md is None
    assert fetch.calls == ["https://pokeapi.co/api/v2/move/earthquake"]
    # No cache file written on failure.
    assert not (tmp_path / "move_earthquake.json").exists()


def test_get_species_returns_none_when_no_cache_and_fetch_fails(tmp_path):
    fetch = RaisingFetch()
    sp = movedex.get_species(
        "garchomp", fetch=fetch, cache_dir=tmp_path, now=FIXED_NOW, ttl_days=30
    )
    assert sp is None

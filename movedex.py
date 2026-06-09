"""PokeAPI client with local JSON caching.

Pure parsers (`parse_move`, `parse_species`) turn raw PokeAPI JSON dicts into
typed dataclasses. The `get_move` / `get_species` helpers add a TTL'd on-disk
cache layer on top, with a dependency-injected `fetch(url) -> dict` seam so the
network is the only thing that needs mocking in tests.
"""

import dataclasses
import json
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx

BASE_URL = "https://pokeapi.co/api/v2"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parent / "data" / "cache" / "pokeapi"
_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


@dataclasses.dataclass
class MoveData:
    name: str        # slug, e.g. "earthquake"
    power: int       # base power; 0 for status / null-power moves
    type_: str       # Capitalized to match the game type chart, e.g. "Ground"
    category: str    # "Physical" | "Special" | "Status"
    name_ko: str = ""   # localized Korean name, "" if PokeAPI has none
    min_hits: int = 1   # multi-hit (연속기) lower bound; 1 for single-strike moves
    max_hits: int = 1   # multi-hit upper bound


@dataclasses.dataclass
class SpeciesInfo:
    name: str              # slug, e.g. "garchomp"
    abilities: list[str]   # ability slugs in PokeAPI order
    learnset: list[str]    # move slugs the species can learn


def parse_move(data: dict) -> MoveData:
    """Parse a PokeAPI ``/move/{name}`` JSON dict into a :class:`MoveData`."""
    names = data.get("names") or []
    name_ko = next(
        (n["name"] for n in names if n.get("language", {}).get("name") == "ko"),
        "",
    )
    meta = data.get("meta") or {}
    return MoveData(
        name=data["name"],
        power=data["power"] or 0,
        type_=data["type"]["name"].capitalize(),
        category=data["damage_class"]["name"].capitalize(),
        name_ko=name_ko,
        min_hits=meta.get("min_hits") or 1,
        max_hits=meta.get("max_hits") or 1,
    )


def parse_species(data: dict) -> SpeciesInfo:
    """Parse a PokeAPI ``/pokemon/{name}`` JSON dict into a :class:`SpeciesInfo`."""
    return SpeciesInfo(
        name=data["name"],
        abilities=[a["ability"]["name"] for a in data["abilities"]],
        learnset=[m["move"]["name"] for m in data["moves"]],
    )


# ---------------------------------------------------------------------------
# Network + cache layer
# ---------------------------------------------------------------------------

Fetch = Callable[[str], dict]


def _default_fetch(url: str) -> dict:
    """Real network fetch against PokeAPI. The DI seam for tests replaces this."""
    headers = {"User-Agent": _USER_AGENT}
    response = httpx.get(url, headers=headers, timeout=20.0)
    response.raise_for_status()
    return response.json()


def _read_envelope(path: Path) -> dict | None:
    """Return the cache envelope at ``path``, or ``None`` if missing/corrupt.

    Validates SHAPE, not just JSON-parseability: a partial write (disk full /
    SIGKILL between write_text starting and finishing), an externally edited
    file, or a future format change must be treated as a miss and refetched,
    never crash a downstream ``envelope["data"]`` / ``envelope["fetched_at"]``.
    """
    if not path.exists():
        return None
    try:
        env = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(env, dict) or "fetched_at" not in env or "data" not in env:
        return None
    return env


def _is_fresh(envelope: dict, now: datetime, ttl_days: int) -> bool:
    """True if ``envelope`` was fetched within ``ttl_days`` of ``now``."""
    try:
        fetched_at = datetime.fromisoformat(envelope["fetched_at"])
    except (KeyError, ValueError):
        return False
    return now < fetched_at + timedelta(days=ttl_days)


def _write_envelope(path: Path, raw: dict, now: datetime, ttl_days: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    envelope = {
        "fetched_at": now.isoformat(),
        "ttl_days": ttl_days,
        "data": raw,
    }
    path.write_text(json.dumps(envelope))


def _get_cached(
    kind: str,
    name: str,
    parser: Callable[[dict], Any],
    *,
    fetch: Fetch,
    cache_dir: Path,
    now: datetime | None,
    ttl_days: int,
):
    """Shared cache-then-fetch flow for moves and species.

    Cache hit (fresh)  -> parse from disk, no network.
    Cache miss/stale   -> fetch, write cache, parse.
    Fetch fails        -> fall back to stale cache if present, else ``None``.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    cache_dir = Path(cache_dir)
    url = f"{BASE_URL}/{kind}/{name}"
    path = cache_dir / f"{kind}_{name}.json"

    envelope = _read_envelope(path)
    if envelope is not None and _is_fresh(envelope, now, ttl_days):
        return parser(envelope["data"])

    try:
        raw = fetch(url)
    except Exception:
        # Network failed: fall back to a stale cache if we have one.
        if envelope is not None and "data" in envelope:
            return parser(envelope["data"])
        return None

    _write_envelope(path, raw, now, ttl_days)
    return parser(raw)


def get_move(
    name: str,
    *,
    fetch: Fetch = _default_fetch,
    cache_dir: Path | str = DEFAULT_CACHE_DIR,
    now: datetime | None = None,
    ttl_days: int = 30,
) -> MoveData | None:
    """Fetch (or load from cache) a move by slug. ``None`` on total failure."""
    return _get_cached(
        "move", name, parse_move,
        fetch=fetch, cache_dir=Path(cache_dir), now=now, ttl_days=ttl_days,
    )


def get_species(
    name: str,
    *,
    fetch: Fetch = _default_fetch,
    cache_dir: Path | str = DEFAULT_CACHE_DIR,
    now: datetime | None = None,
    ttl_days: int = 30,
) -> SpeciesInfo | None:
    """Fetch (or load from cache) a species by slug. ``None`` on total failure."""
    return _get_cached(
        "pokemon", name, parse_species,
        fetch=fetch, cache_dir=Path(cache_dir), now=now, ttl_days=ttl_days,
    )

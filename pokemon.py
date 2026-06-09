import csv
import dataclasses
import os
import re

from rapidfuzz import process, fuzz


DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# CSV form vocabulary -> PokeAPI slug vocabulary (e.g. "Alolan Raichu" is
# "raichu-alola" on PokeAPI, and "Therian Forme" drops the "forme" word).
_FORM_ALIASES = {
    "alolan": "alola",
    "galarian": "galar",
    "hisuian": "hisui",
    "paldean": "paldea",
}
_FORM_DROP = {"forme", "form"}


def _normalize_form_word(word: str) -> str | None:
    """Map a CSV form word to PokeAPI vocabulary, or None to drop it."""
    lw = word.lower()
    if lw in _FORM_DROP:
        return None
    return _FORM_ALIASES.get(lw, word)


def _extra_form_words(name: str, form: str) -> list[str]:
    """Form words not already present in the base name (e.g. ['Wash'])."""
    name_words = {w.lower() for w in name.split()}
    return [w for w in form.split() if w.lower() not in name_words]


def pokeapi_form_slug(name: str, form: str) -> str:
    """Canonical PokeAPI slug for a species/form.

    e.g. ("Garchomp", "") -> "garchomp", ("Rotom", "Wash Rotom") -> "rotom-wash",
    ("Raichu", "Alolan Raichu") -> "raichu-alola", ("Landorus", "Therian Forme")
    -> "landorus-therian".
    """
    base = _slugify(name)
    if not form:
        return base
    norm = [nw for w in _extra_form_words(name, form)
            if (nw := _normalize_form_word(w)) is not None]
    if norm:
        return _slugify(name + " " + " ".join(norm))
    return base


def form_slugs(name: str, form: str) -> list[str]:
    """Return de-duplicated, lowercase, hyphenated slug keys for a Pokemon.

    Always includes slugify(name). When ``form`` is non-empty, also includes
    the base name plus the "extra" form words in BOTH the raw CSV spelling
    (e.g. "raichu-alolan") and the normalized PokeAPI spelling (e.g.
    "raichu-alola"), then the full name+form and the form alone — so a user can
    type either spelling and the lookup still resolves.
    """
    slugs: list[str] = [_slugify(name)]

    if form:
        extra = _extra_form_words(name, form)
        norm_extra = [nw for w in extra if (nw := _normalize_form_word(w)) is not None]
        if extra:
            slugs.append(_slugify(name + " " + " ".join(extra)))
        if norm_extra and norm_extra != extra:
            slugs.append(_slugify(name + " " + " ".join(norm_extra)))
        slugs.append(_slugify(name + " " + form))
        slugs.append(_slugify(form))

    seen: set[str] = set()
    result: list[str] = []
    for slug in slugs:
        if slug and slug not in seen:
            seen.add(slug)
            result.append(slug)
    return result


@dataclasses.dataclass
class Pokemon:
    ndex: int
    name: str
    form: str
    type1: str
    type2: str
    hp: int
    atk: int
    def_: int
    spa: int
    spd: int
    spe: int
    korean: str = ""

    @property
    def display_name(self) -> str:
        if self.form:
            return f"{self.name} ({self.form})"
        return self.name

    @property
    def display_name_kr(self) -> str:
        if self.korean:
            return f"{self.display_name} / {self.korean}"
        return self.display_name


def load_pokemon() -> list[Pokemon]:
    stats_path = os.path.join(DATA_DIR, "pokemon_stats.csv")
    korean_path = os.path.join(DATA_DIR, "korean_names.csv")

    # Load Korean name mapping: ndex -> korean
    korean_map: dict[int, str] = {}
    with open(korean_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            korean_map[int(row["ndex"])] = row["korean"]

    # Load stats and merge Korean names
    pokemon_list: list[Pokemon] = []
    with open(stats_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ndex = int(row["ndex"])
            p = Pokemon(
                ndex=ndex,
                name=row["name"],
                form=row["form"],
                type1=row["type1"],
                type2=row["type2"],
                hp=int(row["hp"]),
                atk=int(row["atk"]),
                def_=int(row["def"]),
                spa=int(row["spa"]),
                spd=int(row["spd"]),
                spe=int(row["spe"]),
                korean=korean_map.get(ndex, ""),
            )
            pokemon_list.append(p)

    return pokemon_list


class PokemonDatabase:
    def __init__(self) -> None:
        self.pokemon_list = load_pokemon()
        self._name_map: dict[str, Pokemon] = {}
        self._search_choices: list[str] = []
        self._choice_to_pokemon: dict[str, Pokemon] = {}
        self._build_index()

    def _build_index(self) -> None:
        for p in self.pokemon_list:
            # Map by display name (English)
            key = p.display_name.lower()
            self._name_map[key] = p
            self._search_choices.append(p.display_name)
            self._choice_to_pokemon[p.display_name] = p

            # Map by base name without form (first match wins = base form)
            base_key = p.name.lower()
            if base_key not in self._name_map:
                self._name_map[base_key] = p

            # Map by Showdown-style hyphenated slugs (do not overwrite existing
            # keys, so base-form precedence above is preserved).
            for slug in form_slugs(p.name, p.form):
                if slug not in self._name_map:
                    self._name_map[slug] = p

            # Map by Korean name
            if p.korean:
                kr_key = p.korean.lower()
                if kr_key not in self._name_map:
                    self._name_map[kr_key] = p
                    self._search_choices.append(p.korean)
                    self._choice_to_pokemon[p.korean] = p

    def exact_lookup(self, name: str) -> Pokemon | None:
        return self._name_map.get(name.strip().lower())

    def fuzzy_search(self, query: str, limit: int = 5) -> list[tuple[Pokemon, float]]:
        results = process.extract(
            query.strip(),
            self._search_choices,
            scorer=fuzz.WRatio,
            limit=limit,
        )
        out = []
        for choice, score, _ in results:
            out.append((self._choice_to_pokemon[choice], score))
        return out

    def find(self, query: str) -> tuple[Pokemon | None, list[tuple[Pokemon, float]]]:
        """Try exact match first, then fuzzy. Returns (match, candidates)."""
        exact = self.exact_lookup(query)
        if exact:
            return exact, []

        candidates = self.fuzzy_search(query)
        if candidates and candidates[0][1] >= 80:
            return candidates[0][0], candidates
        return None, candidates

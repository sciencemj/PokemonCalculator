import csv
import dataclasses
import os

from rapidfuzz import process, fuzz


DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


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

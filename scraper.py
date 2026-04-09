"""
Scraper for Pokemon stats and Korean names.

Task 1: Scrapes https://pokemondb.net/pokedex/all for base stats.
Task 2: Scrapes https://bulbapedia.bulbagarden.net/wiki/List_of_Korean_Pok%C3%A9mon_names
        for Korean names.

Outputs:
  data/pokemon_stats.csv  — ndex, name, form, type1, type2, hp, atk, def, spa, spd, spe
  data/korean_names.csv   — ndex, english, korean
"""

import csv
import logging
import time
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PokemonScraper/1.0; +research)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

DATA_DIR = Path(__file__).parent / "data"


# ---------------------------------------------------------------------------
# Task 1: Pokemon stats
# ---------------------------------------------------------------------------

def scrape_pokemon_stats(client: httpx.Client) -> list[dict]:
    """Scrape all Pokemon base stats from pokemondb.net/pokedex/all."""
    url = "https://pokemondb.net/pokedex/all"
    logger.info("Fetching %s", url)
    response = client.get(url, timeout=30)
    response.raise_for_status()
    logger.info("Response: %d  (%d bytes)", response.status_code, len(response.content))

    soup = BeautifulSoup(response.text, "html.parser")
    table = soup.find("table", id="pokedex")
    if table is None:
        raise RuntimeError("Could not find #pokedex table on pokemondb.net")

    rows = table.find("tbody").find_all("tr")
    logger.info("Found %d rows in the stats table", len(rows))

    records: list[dict] = []
    for row in rows:
        cells = row.find_all("td")
        if len(cells) < 10:
            continue

        # Column 0: national dex number (padded string like "0001")
        ndex_span = cells[0].find("span", class_="infocard-cell-data")
        ndex = int(ndex_span.text.strip()) if ndex_span else int(cells[0].get("data-sort-value", 0))

        # Column 1: name cell — <a> is the base name, optional <small> is the form
        name_cell = cells[1]
        name = name_cell.find("a", class_="ent-name").text.strip()
        small_tag = name_cell.find("small")
        form = small_tag.text.strip() if small_tag else ""

        # Column 2: type(s)
        type_links = cells[2].find_all("a")
        type1 = type_links[0].text.strip() if len(type_links) >= 1 else ""
        type2 = type_links[1].text.strip() if len(type_links) >= 2 else ""

        # Columns 4-9: HP, Atk, Def, Sp.Atk, Sp.Def, Speed (column 3 is Total, skip)
        hp  = int(cells[4].text.strip())
        atk = int(cells[5].text.strip())
        def_ = int(cells[6].text.strip())
        spa = int(cells[7].text.strip())
        spd = int(cells[8].text.strip())
        spe = int(cells[9].text.strip())

        records.append({
            "ndex":  ndex,
            "name":  name,
            "form":  form,
            "type1": type1,
            "type2": type2,
            "hp":    hp,
            "atk":   atk,
            "def":   def_,
            "spa":   spa,
            "spd":   spd,
            "spe":   spe,
        })

    return records


def save_pokemon_stats(records: list[dict], path: Path) -> None:
    """Write pokemon stats records to CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["ndex", "name", "form", "type1", "type2", "hp", "atk", "def", "spa", "spd", "spe"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
    logger.info("Saved %d records to %s", len(records), path)


# ---------------------------------------------------------------------------
# Task 2: Korean names
# ---------------------------------------------------------------------------

def scrape_korean_names(client: httpx.Client) -> list[dict]:
    """Scrape Korean Pokemon names from Bulbapedia via the MediaWiki parse API.

    The wiki page itself returns 403 for automated requests, but the API
    endpoint (w/api.php?action=parse) is publicly accessible and returns the
    fully-rendered HTML fragment we need.
    """
    api_url = "https://bulbapedia.bulbagarden.net/w/api.php"
    params = {
        "action": "parse",
        "page": "List of Korean Pokémon names",
        "prop": "text",
        "format": "json",
        "disablelimitreport": "1",
    }
    logger.info("Fetching Bulbapedia page via MediaWiki API: %s", api_url)
    response = client.get(api_url, params=params, timeout=60)
    response.raise_for_status()
    logger.info("Response: %d  (%d bytes)", response.status_code, len(response.content))

    html = response.json()["parse"]["text"]["*"]
    soup = BeautifulSoup(html, "html.parser")

    # The page uses tables with class "roundtable".
    # Each table has:
    #   Row 0 (header): Ndex | MS | English | Korean
    #   Row 1 (sub-header): colspan labels under Korean (Hangul / Revised / McCune / Official)
    #   Rows 2+: data rows with ndex (#0001), sprite, english name, hangul, ...
    tables = soup.find_all("table", class_="roundtable")
    if not tables:
        raise RuntimeError("Could not find roundtable tables on Bulbapedia page")

    logger.info("Found %d generation tables", len(tables))

    records: list[dict] = []
    seen_ndex: set[int] = set()

    for table in tables:
        rows = table.find_all("tr")
        for row in rows:
            cells = row.find_all(["th", "td"])
            if not cells:
                continue

            # Data rows start with the ndex cell like "#0001"
            ndex_text = cells[0].text.strip()
            if not ndex_text.startswith("#"):
                continue

            try:
                ndex = int(ndex_text.lstrip("#").strip())
            except ValueError:
                continue

            # Deduplicate — some forms appear multiple times
            if ndex in seen_ndex:
                continue
            seen_ndex.add(ndex)

            # Column indices: 0=ndex, 1=sprite, 2=English, 3=Hangul (first Korean col)
            if len(cells) < 4:
                continue

            english = cells[2].text.strip()
            korean  = cells[3].text.strip()

            records.append({
                "ndex":    ndex,
                "english": english,
                "korean":  korean,
            })

    # Sort by ndex for a clean output
    records.sort(key=lambda r: r["ndex"])
    return records


def save_korean_names(records: list[dict], path: Path) -> None:
    """Write Korean name records to CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["ndex", "english", "korean"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
    logger.info("Saved %d records to %s", len(records), path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    stats_path  = DATA_DIR / "pokemon_stats.csv"
    korean_path = DATA_DIR / "korean_names.csv"

    with httpx.Client(headers=HEADERS, follow_redirects=True) as client:
        # --- Task 1 ---
        print("=== Task 1: Scraping Pokemon stats ===")
        stats = scrape_pokemon_stats(client)
        save_pokemon_stats(stats, stats_path)
        print(f"  pokemon_stats.csv: {len(stats)} rows written")

        # Polite delay between requests
        logger.info("Waiting 1 second before next request...")
        time.sleep(1)

        # --- Task 2 ---
        print("=== Task 2: Scraping Korean names ===")
        korean = scrape_korean_names(client)
        save_korean_names(korean, korean_path)
        print(f"  korean_names.csv: {len(korean)} rows written")

    print("\nDone. CSV files saved to:", DATA_DIR)


if __name__ == "__main__":
    main()

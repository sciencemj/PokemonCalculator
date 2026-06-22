# Pokémon Calculator

A Rich-powered terminal (TUI) tool for competitive Pokémon analysis: speed
comparison, damage calculation, and full 1v1 face-off simulation — each with
optional LLM commentary. **Fully bilingual (English / 한국어)**: pick a UI
language at startup or with `--lang`, and the whole interface — menus, prompts,
tables, KO verdicts, face-off rationale, and even the AI commentary — renders in
that language. Accepts English **or** Korean names (with typo correction).

## Features

1. **Speed Comparison** — head-to-head speed across standard competitive
   spreads, plus an "overtake matrix" showing the EV investment each side needs
   to outspeed the other (neutral / +nature / Choice Scarf).
2. **Damage Calculation** — Gen VI–IX damage as a 3×3 grid (attacker × defender
   investment), with damage ranges, %HP, and a **guaranteed N-hit KO** verdict
   per cell. Supports multi-hit (연속기) moves.
3. **Face-off Simulation** — enter **two names only**; the tool auto-loads each
   Pokémon's stats/types (local CSV) and abilities + learnset + move data
   (PokéAPI, cached), heuristically picks each side's best move vs the opponent,
   and reports **bidirectional damage, who strikes first, and who KOs in how
   many hits** — with the selected-move rationale, assumptions, and formula
   printed for cross-verification.

Every mode can append an optional AI analysis (Gemini or local Ollama).

## Install & Run

```bash
# Install dependencies (uv-managed; includes the dev group: pytest)
uv sync

# Run
uv run python main.py

# Options
uv run python main.py --lang en     # English UI (skip the startup prompt)
uv run python main.py --lang ko      # Korean UI
uv run python main.py --level 100   # Level 100 (default 50)
uv run python main.py --llm gemini  # Force Gemini (needs GEMINI_API_KEY)
uv run python main.py --llm ollama  # Force Ollama (needs `ollama pull gemma4:e2b`)
uv run python main.py --llm none    # Disable AI analysis
uv run python main.py --scrape      # Re-scrape base stats + Korean names

# Tests
uv run pytest -q
```

On launch (without `--lang`) you'll be asked to choose **English / 한국어**.
At the menu pick `1` (speed), `2` (damage), or `3` (face-off). Type `q` /
Ctrl-C at a name prompt to cancel back to the menu.

> **Languages** — all user-facing strings live in `i18n.py` (a `{key: {en, ko}}`
> catalog) and render via `i18n.t(...)`; `i18n.disp(pokemon)` shows the name in
> the active language. Competitive jargon (No Invest, 252 +Atk, Max Speed, STAB)
> stays English in both modes on purpose. Default language is Korean.

## How the face-off works

```
names → PokemonDatabase.find (fuzzy + slug-aware)  → stats / types (data/*.csv)
                                                    → abilities + learnset + move metadata (PokéAPI, cached)
        → heuristic move pick (STAB × power × expected-hits × type effectiveness, ability-immunity aware)
        → reuse calc_damage / calc_speed for both directions
        → damage grid + guaranteed N-hit KO + first-strike + verdict
```

- **Move selection** is pure expected damage; immune moves (type-chart or
  ability, e.g. Levitate vs Ground) score 0 and are skipped. Multi-hit moves are
  scored by expected hits (2–5 → 3).
- **Assumptions** (printed in the output): Level, both sides max-offense (252
  EV / +nature, 0 defensive EV), max speed (252/+nature); guaranteed KO uses the
  minimum (0.85) roll; first strike is raw Speed only (no priority/Trick Room).

## Data sources

- **Base stats / types** — `data/pokemon_stats.csv` (scraped from
  [pokemondb.net](https://pokemondb.net/pokedex/all)).
- **Korean names** — `data/korean_names.csv` (scraped from Bulbapedia).
- **Abilities, learnsets, move power/type/category, Korean move names** —
  [PokéAPI](https://pokeapi.co), cached under `data/cache/pokeapi/`
  (gitignored, 30-day TTL; falls back to stale cache when offline).
- The Pokémon Champions usage site `champs.pokedb.tokyo` is **not** scraped: its
  robots.txt disallows AI crawlers (incl. ClaudeBot), so move choice uses the
  PokéAPI heuristic instead of usage rates.

## Key formulas

- **Stat (non-HP):** `floor((floor((2·Base + IV + floor(EV/4)) · Level/100) + 5) · Nature)`
- **HP:** `floor((2·Base + IV + floor(EV/4)) · Level/100) + Level + 10`
- **Damage base:** `floor(floor(floor(2·L/5+2) · Power · Atk / Def) / 50) + 2`,
  then STAB and effectiveness as separate floors. The random roll (0.85–1.00) is
  applied to the **base** first (cartridge/Showdown order), so
  `min_dmg = floor(floor(floor(base·0.85)·STAB)·eff)`.

## Testing

`uv run pytest -q` — the suite covers the stat/damage/KO math, type-chart and
ability immunity, the move-selection heuristic and 1v1 verdict, slug
resolution, and the PokéAPI cache (network is dependency-injected, never hit in
tests).

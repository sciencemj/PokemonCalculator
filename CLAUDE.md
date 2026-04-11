# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run the app
uv run python main.py

# With options
uv run python main.py --level 100        # Level 100 instead of 50
uv run python main.py --llm gemini       # Force Gemini (requires GEMINI_API_KEY env var)
uv run python main.py --llm ollama       # Force Ollama (requires `ollama pull gemma4:e2b`)
uv run python main.py --llm none         # Disable AI analysis
uv run python main.py --scrape           # Re-scrape Pokemon data from pokemondb.net and bulbapedia

# Install dependencies
uv sync
```

No test suite exists yet.

## Architecture

The app is a Rich TUI with two calculation modes (speed comparison and damage calculation), each followed by optional LLM analysis.

**Data flow:**
```
main.py → tui.py (prompts) → speed.py or damage.py (calc) → llm.py (analysis) → tui.py (display)
```

**Module responsibilities:**

- `pokemon.py` — `Pokemon` dataclass, CSV loading from `data/`, fuzzy search via `rapidfuzz.WRatio`. `PokemonDatabase.find()` returns `(exact_match | None, candidates)`. Single-type Pokemon have `type2 = ""`.
- `speed.py` — Gen III–IX stat formula. `compare()` returns `SpeedComparison` with 5 scenario rows plus two `OvertakeMatrix` instances (A→B and B→A). `OvertakeMatrix` is a 4×3 grid: 4 attacker nature/scarf configs × 3 opponent speed states (No Invest / Max Speed / Max+Scarf).
- `damage.py` — Gen VI–IX damage formula with sequential `math.floor` calls (do NOT collapse). `generate_damage_matrix()` returns a `DamageMatrix` with a 3×3 grid: 3 attacker investment levels × 3 defender investment levels. `defender_hps` are constant across columns (HP is unaffected by Def/SpD EV). TYPE_CHART only stores non-1.0 entries; missing entries default to 1.0.
- `tui.py` — All Rich display and user prompts. No business logic.
- `llm.py` — `analyze(result, provider)` dispatches on `isinstance(result, SpeedComparison)` to `build_prompt` or `build_damage_prompt`. LLM provider auto-detects: Gemini if `GEMINI_API_KEY` is set, else Ollama (`gemma4:e2b`). Ollama failures return `None` silently.
- `scraper.py` — One-time scraper; saves `data/pokemon_stats.csv` (1,219 rows) and `data/korean_names.csv` (1,025 rows).
- `main.py` — `asyncio.run(main_loop(...))` entry point. `speed_loop` and `damage_loop` are async to support `await analyze(...)`.

## Key formulas

**Stat (non-HP):** `floor((floor((2*base + iv + floor(ev/4)) * level/100) + 5) * nature)`

**HP:** `floor((2*base + iv + floor(ev/4)) * level/100) + level + 10` (no nature modifier)

**Damage base:** `floor(floor(floor(2*L/5+2) * power * atk / def) / 50) + 2`
Apply STAB then effectiveness with **separate** `floor` calls: `floor(base * 1.5)` then `floor(result * effectiveness)`.

## Presentation

`decks/user-guide/` contains 8 HTML slides (720×405px, dark-neon-miami style). SVG coordinates must stay within the 720×405 frame — use Cohen-Sutherland line clipping for lines and convert out-of-frame shapes to clipped paths before export.

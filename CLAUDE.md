# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run the app
uv run python main.py

# With options
uv run python main.py --lang en          # English UI (default lang is Korean; without --lang the app asks at startup)
uv run python main.py --lang ko          # Korean UI
uv run python main.py --level 100        # Level 100 instead of 50
uv run python main.py --llm gemini       # Force Gemini (requires GEMINI_API_KEY env var)
uv run python main.py --llm ollama       # Force Ollama (requires `ollama pull gemma4:e2b`)
uv run python main.py --llm none         # Disable AI analysis
uv run python main.py --scrape           # Re-scrape Pokemon data from pokemondb.net and bulbapedia

# Install dependencies (incl. dev group: pytest)
uv sync

# Run tests
uv run pytest -q
```

Tests live in `tests/` (pytest; `pythonpath = ["."]` so modules import flat). Network is dependency-injected (`fetch`/`get_move`/`get_species`), so tests never hit PokéAPI. `tests/conftest.py` resets the i18n language to its default (`ko`) before/after every test so a test that switches to English can't leak into the Korean-label assertions.

## Architecture

The app is a Rich TUI with three modes — speed comparison (`1`), damage calculation (`2`), and face-off simulation (`3`) — each followed by optional LLM analysis.

**Data flow:**
```
main.py → tui.py (prompts) → speed.py / damage.py / faceoff.py (calc) → llm.py (analysis) → tui.py (display)
                                                       └─ movedex.py (PokéAPI, cached) + abilities.py
```

**Module responsibilities:**

- `pokemon.py` — `Pokemon` dataclass, CSV loading from `data/`, fuzzy search via `rapidfuzz.WRatio`. `PokemonDatabase.find()` returns `(exact_match | None, candidates)`. Single-type Pokemon have `type2 = ""`. `form_slugs()` indexes hyphenated Showdown-style slugs (e.g. `rotom-wash`) and `pokeapi_form_slug()` returns the canonical PokéAPI slug (normalizes regional vocab: `alolan`→`alola`, `galarian`→`galar`, `hisuian`→`hisui`, `paldean`→`paldea`, drops `forme`).
- `speed.py` — Gen III–IX stat formula. `compare()` returns `SpeedComparison` with 5 scenario rows plus two `OvertakeMatrix` instances (A→B and B→A). `OvertakeMatrix` is a 4×3 grid: 4 attacker nature/scarf configs × 3 opponent speed states (No Invest / Max Speed / Max+Scarf).
- `damage.py` — Gen VI–IX damage formula with sequential `math.floor` calls (do NOT collapse). `generate_damage_matrix(..., effectiveness=None)` returns a `DamageMatrix` 3×3 grid (3 attacker × 3 defender investment levels); pass `effectiveness` to override the type multiplier (used by face-off to inject ability immunity). `defender_hps` are constant across columns (HP is unaffected by Def/SpD EV). `TYPE_CHART` only stores non-1.0 entries; missing entries default to 1.0. `ko_result(min_dmg, max_dmg, hp)` → `KOResult` is the single source of KO verdicts (guaranteed N-hit at the min roll). `Move` carries `name_ko`, `hits` (multi-hit/연속기 count) and `hits_label`; `calc_damage` multiplies per-hit damage by `move.hits`.
- `abilities.py` — `TYPE_IMMUNITY_ABILITIES` table (Levitate→Ground, Water/Volt Absorb, Flash Fire, etc.). `apply_ability_immunity(eff, move_type, defender_abilities)` zeroes a multiplier when an ability grants immunity.
- `movedex.py` — PokéAPI client (httpx) with TTL'd JSON cache under `data/cache/pokeapi/` (gitignored, default 30-day TTL). `get_move`/`get_species` take an injectable `fetch` seam; on network failure they fall back to stale cache, else `None`. `_read_envelope` validates envelope shape so a partial/corrupt cache file is a miss, not a crash. `MoveData` also carries `name_ko` (Korean name from PokéAPI `names`) and `min_hits`/`max_hits` (multi-hit moves).
- `faceoff.py` — Face-off simulation. `simulate(a, b, level)` pulls each side's learnset + abilities (movedex), heuristically picks the best damaging move vs the opponent (`select_best_move`: STAB × power × `_expected_hits` × ability-aware effectiveness; immune moves score 0), reuses `calc_damage`/`calc_speed` for bidirectional damage + first-strike, and returns a `FaceoffResult` (per-direction grid, representative KO, `decide_winner` verdict, assumptions). Multi-hit moves use expected hits (2–5 → 3); selection is pure expected damage, so high-BP one-shot moves (Explosion, Giga Impact) can outrank multi-hit. No damage/speed formula is re-implemented here.
- `i18n.py` — Bilingual (en/ko) layer. `STRINGS` is a `{key: {"en":..., "ko":...}}` catalog; `t(key, **kw)` renders the active language (EN fallback, then raw key) and `.format(**kw)`s. `set_language`/`get_language`/`reset_language` flip a module-global; **default is `ko`** (so existing tests/labels are unchanged when no language is chosen). `disp(pokemon)` returns the Korean name in ko mode (English fallback) and the English `display_name` in en mode. Competitive jargon labels (No Invest, 252 +Atk, Max Speed, STAB, scenario `label`s in speed.py/damage.py) stay English in BOTH modes by design — only prose is translated. `damage.ko_result`, `faceoff._hits_label`/`_verdict`/assumptions, and `llm._lang_instruction` all route through `t()`.
- `tui.py` — All Rich display and user prompts. No business logic; all strings via `i18n.t()` and names via `i18n.disp()`. `prompt_pokemon` returns `Pokemon | None` (cancel via `q`/Ctrl-C/Ctrl-D), confirms low-score fuzzy matches, and damage cells carry a guaranteed-KO tag. `prompt_language()` asks EN/한국어 at startup. `show_faceoff` renders the face-off (selection rationale, immunity notes, grids, assumptions).
- `llm.py` — `analyze(result, provider)` dispatches by `isinstance` to `build_prompt` (SpeedComparison) / `build_faceoff_prompt` (FaceoffResult) / `build_damage_prompt` (DamageMatrix). Each prompt ends with `_lang_instruction()` so the model answers in the active UI language. LLM provider auto-detects: Gemini if `GEMINI_API_KEY` is set, else Ollama (`gemma4:e2b`). Ollama failures return `None` silently.
- `scraper.py` — One-time scraper; saves `data/pokemon_stats.csv` (1,219 rows) and `data/korean_names.csv` (1,025 rows).
- `main.py` — `asyncio.run(main_loop(...))` entry point. Resolves UI language first (`--lang` wins, else `prompt_language()`), then loads the DB. `speed_loop` / `damage_loop` / `faceoff_loop` are async to support `await analyze(...)`; each returns to the menu on a `None` (cancelled) prompt.

## Key formulas

**Stat (non-HP):** `floor((floor((2*base + iv + floor(ev/4)) * level/100) + 5) * nature)`

**HP:** `floor((2*base + iv + floor(ev/4)) * level/100) + level + 10` (no nature modifier)

**Damage base:** `floor(floor(floor(2*L/5+2) * power * atk / def) / 50) + 2`
Apply STAB then effectiveness with **separate** `floor` calls: `floor(base * 1.5)` then `floor(result * effectiveness)`.

**Damage roll (cartridge/Showdown order):** the random roll is applied to the **base damage first**, then STAB, then effectiveness — NOT to the final number. So `min_dmg = floor(floor(floor(base*0.85)*stab)*eff)` (roll 0.85) and `max_dmg` uses roll 1.00. Deriving the low roll as `floor(max_dmg*0.85)` is off by ±1 and mismatches external calculators.

**Type chart:** `TYPE_CHART` is keyed by ATTACKING type (Gen VI–IX). Steel attacking is 2× {Ice, Rock, Fairy}, ½× {Fire, Water, Electric, Steel}; Ice is ½× vs Fire; Bug is ½× vs Poison. Capitalize PokéAPI type slugs to match these keys.

## Presentation

`decks/user-guide/` contains 8 HTML slides (720×405px, dark-neon-miami style). SVG coordinates must stay within the 720×405 frame — use Cohen-Sutherland line clipping for lines and convert out-of-frame shapes to clipped paths before export.

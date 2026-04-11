# Pokemon Calculator — User Guide

## Meta
- **Topic**: How to use the PokemonCalculator TUI tool for competitive play
- **Target Audience**: Competitive Pokemon players
- **Tone/Mood**: Clear, practical, slightly fun
- **Style**: dark-neon-miami
- **Slide Count**: 8 slides
- **Aspect Ratio**: 16:9

## Slide Composition

### Slide 1 - Cover
- **Type**: Cover
- **Title**: Pokemon Calculator
- **Subtitle**: Speed & Damage Calculator for Competitive Play

### Slide 2 - Getting Started
- **Type**: Content
- **Key Message**: Install and launch in one command
- **Details**:
  - Prerequisites: Python 3.14+, uv
  - Install deps: `uv sync`
  - Run: `uv run python main.py`
  - Optional flags: `--level 100`, `--llm ollama`, `--llm none`

### Slide 3 - Main Menu
- **Type**: Content
- **Key Message**: Two modes — Speed and Damage
- **Details**:
  - Mode 1: Speed Comparison — compare who outspeeds who
  - Mode 2: Damage Calculation — how much damage a move deals
  - Pokemon name input accepts English or Korean (한국어)
  - Fuzzy matching handles typos automatically

### Slide 4 - Speed Comparison
- **Type**: Content
- **Key Message**: Know exactly who outspeeds who under any condition
- **Details**:
  - Enter two Pokemon names
  - See 5 scenarios: Max+Scarf, Max Speed, Neutral Max, No Invest, Min Speed
  - Color-coded: green = faster, red = slower
  - Overtake matrix: what EV/nature/item is needed to flip the speed order

### Slide 5 - Overtake Matrix
- **Type**: Content
- **Key Message**: The overtake table answers "what does the slower Pokemon need?"
- **Details**:
  - Rows: attacker configs (+Spe, Neutral, +Spe+Scarf, Neutral+Scarf)
  - Columns: opponent's speed state (No Invest, Max Speed, Max+Scarf)
  - Each cell: minimum EV needed, resulting speed — or X if impossible
  - Both directions shown: A→B and B→A

### Slide 6 - Damage Calculation
- **Type**: Content
- **Key Message**: See damage ranges across every investment scenario at a glance
- **Details**:
  - Enter attacker, defender, move (name, power, type, category)
  - 3×3 matrix: attacker investment (rows) × defender investment (columns)
  - Each cell: min–max damage and % of HP
  - Color coding: green = OHKO possible, yellow = 2HKO range
  - Bonus crit row: max damage on critical hit

### Slide 7 - LLM Analysis & Setup
- **Type**: Content
- **Key Message**: AI adds competitive context after every calculation
- **Details**:
  - Auto-detects provider: Gemini API (set GEMINI_API_KEY) or Ollama (local)
  - Gemini: fastest, no setup beyond API key
  - Ollama: fully offline, run `ollama pull gemma4:e2b` first
  - Disable with `--llm none` if not needed

### Slide 8 - Closing
- **Type**: Closing
- **Message**: Calculate smarter. Win faster.
- **Sub-message**: github.com/sciencemj — uv run python main.py

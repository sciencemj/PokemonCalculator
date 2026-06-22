from __future__ import annotations

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from speed import SpeedComparison
    from damage import DamageMatrix
    from faceoff import FaceoffResult


def _lang_instruction() -> str:
    """Tell the model which language to answer in, matching the UI."""
    from i18n import get_language

    if get_language() == "ko":
        return "Respond in Korean (한국어로 답변하세요)."
    return "Respond in English."


def build_prompt(comp: SpeedComparison) -> str:
    lines = [
        f"You are a competitive Pokemon analyst. Analyze this speed comparison:",
        f"",
        f"Pokemon A: {comp.pokemon_a.display_name} (Base Speed: {comp.pokemon_a.spe}, Type: {comp.pokemon_a.type1}/{comp.pokemon_a.type2 or '-'})",
        f"Pokemon B: {comp.pokemon_b.display_name} (Base Speed: {comp.pokemon_b.spe}, Type: {comp.pokemon_b.type1}/{comp.pokemon_b.type2 or '-'})",
        f"Level: {comp.level}",
        f"",
        f"Speed Comparison Table:",
    ]

    for row in comp.rows:
        faster = (
            "A wins"
            if row.faster == "A"
            else ("B wins" if row.faster == "B" else "Tie")
        )
        lines.append(
            f"  {row.scenario.label}: A={row.speed_a}, B={row.speed_b} ({faster})"
        )

    for matrix in [comp.overtake_a, comp.overtake_b]:
        lines.append("")
        lines.append(f"Overtake matrix: {matrix.pokemon.display_name} trying to outspeed {matrix.opponent.display_name}")
        header = "Config \\ Target | " + " | ".join(matrix.col_labels).replace("\n", " ")
        lines.append(f"  {header}")
        for row_idx, row_label in enumerate(matrix.row_labels):
            cells = []
            for cell in matrix.cells[row_idx]:
                if cell.required_ev is None:
                    cells.append("X")
                else:
                    cells.append(f"{cell.required_ev}EV->{cell.result_speed}")
            lines.append(f"  {row_label} | " + " | ".join(cells))

    lines.extend(
        [
            "",
            "Provide a concise analysis (3-5 sentences) covering:",
            "1. Which is naturally faster and practical implications",
            "2. What the slower one needs to outspeed (Scarf, EV, etc.)",
            "3. Trick Room considerations if relevant",
            "4. Brief competitive advice for this speed matchup",
            "",
            _lang_instruction(),
        ]
    )

    return "\n".join(lines)


def build_damage_prompt(matrix: DamageMatrix) -> str:
    eff_labels = {
        0.0: "immune (0×)", 0.25: "quarter (0.25×)", 0.5: "not very effective (0.5×)",
        1.0: "neutral (1×)", 2.0: "super effective (2×)", 4.0: "hyper effective (4×)",
    }
    eff_label = eff_labels.get(matrix.effectiveness, f"{matrix.effectiveness}×")

    lines = [
        "You are a competitive Pokemon analyst. Analyze this damage calculation:",
        "",
        f"Attacker: {matrix.attacker.display_name} "
        f"(Type: {matrix.attacker.type1}/{matrix.attacker.type2 or '-'}, "
        f"Atk: {matrix.attacker.atk}, SpA: {matrix.attacker.spa})",
        f"Defender: {matrix.defender.display_name} "
        f"(Type: {matrix.defender.type1}/{matrix.defender.type2 or '-'}, "
        f"HP: {matrix.defender.hp}, Def: {matrix.defender.def_}, SpD: {matrix.defender.spd})",
        f"Move: {matrix.move.name or 'Custom'} | {matrix.move.type_} | "
        f"{matrix.move.category} | Power {matrix.move.power}",
        f"STAB: {'Yes (1.5×)' if matrix.stab else 'No'}",
        f"Type effectiveness: {eff_label}",
        f"Defender HP (Lv{matrix.level}): {matrix.defender_hps[0]}",
        "",
        "Damage Matrix (min–max / %HP):",
        "  Attacker config \\ Defender config | "
        + " | ".join(s.label for s in matrix.defender_scenarios),
    ]

    for row_idx, a_scen in enumerate(matrix.attacker_scenarios):
        cell_strs = []
        for col_idx in range(len(matrix.defender_scenarios)):
            dr = matrix.cells[row_idx][col_idx]
            cell_strs.append(f"{dr.min_dmg}–{dr.max_dmg} ({dr.min_pct}%–{dr.max_pct}%)")
        lines.append(f"  {a_scen.label} | " + " | ".join(cell_strs))

    lines.extend([
        "",
        "Provide a concise analysis (3-5 sentences) covering:",
        "1. How threatening this move is (OHKO / 2HKO potential)",
        "2. What investment the attacker needs to secure a KO",
        "3. What investment the defender needs to survive",
        "4. Brief competitive advice for this matchup",
        "",
        _lang_instruction(),
    ])

    return "\n".join(lines)


def build_faceoff_prompt(result: "FaceoffResult") -> str:
    a, b = result.pokemon_a, result.pokemon_b
    lines = [
        "You are a competitive Pokemon analyst. Analyze this 1v1 face-off:",
        "",
        f"Pokemon A: {a.display_name} (Type {a.type1}/{a.type2 or '-'}, "
        f"Spe {a.spe}, abilities {result.abilities_a or '-'})",
        f"Pokemon B: {b.display_name} (Type {b.type1}/{b.type2 or '-'}, "
        f"Spe {b.spe}, abilities {result.abilities_b or '-'})",
        f"Level: {result.level}",
        f"Speed: A={result.speed_a}, B={result.speed_b}, first strike = {result.first}",
        f"Engine verdict: winner = {result.winner}",
        "",
    ]

    for label, d in (("A->B", result.a_to_b), ("B->A", result.b_to_a)):
        if d.choice is None:
            lines.append(f"{label}: no usable damaging move found")
            continue
        c = d.choice
        ko = d.rep_ko.label if d.rep_ko else "-"
        immune = f" (immune via {c.immune_ability})" if c.immune_ability else ""
        lines.append(
            f"{label}: {d.attacker.display_name} uses {c.move.name} "
            f"[{c.move.type_} {c.move.category} pow {c.move.power}] "
            f"STAB={'Y' if c.stab else 'N'} eff={c.effectiveness}x{immune} "
            f"-> representative KO: {ko}"
        )

    lines.extend([
        "",
        "Assumptions: " + " ".join(result.assumptions),
        "",
        "Provide a concise analysis (3-5 sentences): who wins and why, the role "
        "of speed and abilities (e.g. Levitate-style immunities), and one piece "
        "of competitive advice. Note that each side's move is a single heuristic "
        "pick (highest STAB x power x type-effectiveness), not a full moveset.",
        "",
        _lang_instruction(),
    ])
    return "\n".join(lines)


async def _call_gemini(prompt: str) -> str:
    from google import genai

    api_key = os.environ.get("GEMINI_API_KEY", "")
    client = genai.Client(api_key=api_key)
    response = await client.aio.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=prompt,
    )
    return response.text or "(No response from Gemini)"


async def _call_ollama(prompt: str) -> str:
    import ollama

    client = ollama.AsyncClient()
    response = await client.chat(
        model="gemma4:e2b",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.message.content or "(No response from Ollama)"


async def analyze(
    result: "SpeedComparison | DamageMatrix | FaceoffResult",
    provider: str | None = None,
) -> str | None:
    from speed import SpeedComparison
    from faceoff import FaceoffResult

    if isinstance(result, SpeedComparison):
        prompt = build_prompt(result)
    elif isinstance(result, FaceoffResult):
        prompt = build_faceoff_prompt(result)
    else:
        prompt = build_damage_prompt(result)

    if provider is None:
        provider = "gemini" if os.environ.get("GEMINI_API_KEY") else "ollama"

    if provider == "gemini":
        return await _call_gemini(prompt)
    elif provider == "ollama":
        try:
            return await _call_ollama(prompt)
        except Exception:
            return None
    return None

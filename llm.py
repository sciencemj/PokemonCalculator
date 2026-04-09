import os

from speed import SpeedComparison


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

    if comp.overtakes:
        lines.append("")
        lines.append("Overtake options for the slower Pokemon:")
        for o in comp.overtakes:
            lines.append(f"  - {o.description}")

    lines.extend(
        [
            "",
            "Provide a concise analysis (3-5 sentences) covering:",
            "1. Which is naturally faster and practical implications",
            "2. What the slower one needs to outspeed (Scarf, EV, etc.)",
            "3. Trick Room considerations if relevant",
            "4. Brief competitive advice for this speed matchup",
        ]
    )

    return "\n".join(lines)


async def analyze_with_gemini(comp: SpeedComparison) -> str:
    from google import genai

    api_key = os.environ.get("GEMINI_API_KEY", "")
    client = genai.Client(api_key=api_key)
    response = await client.aio.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=build_prompt(comp),
    )
    return response.text or "(No response from Gemini)"


async def analyze_with_ollama(comp: SpeedComparison) -> str:
    import ollama

    client = ollama.AsyncClient()
    response = await client.chat(
        model="gemma4:e2b",
        messages=[{"role": "user", "content": build_prompt(comp)}],
    )
    return response.message.content or "(No response from Ollama)"


async def analyze(comp: SpeedComparison, provider: str | None = None) -> str | None:
    """Run LLM analysis. Returns None if no provider is available."""
    if provider is None:
        if os.environ.get("GEMINI_API_KEY"):
            provider = "gemini"
        else:
            provider = "ollama"

    if provider == "gemini":
        return await analyze_with_gemini(comp)
    elif provider == "ollama":
        try:
            return await analyze_with_ollama(comp)
        except Exception:
            return None
    return None

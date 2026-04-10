import argparse
import asyncio

from pokemon import PokemonDatabase
from speed import compare
from damage import generate_damage_matrix
from tui import (
    console,
    show_welcome,
    show_main_menu,
    prompt_pokemon,
    prompt_move,
    show_pokemon_info,
    show_comparison_table,
    show_overtake_analysis,
    show_damage_key_info,
    show_damage_table,
    show_llm_analysis,
    ask_continue,
)
from llm import analyze


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pokemon Calculator")
    parser.add_argument("--level", type=int, default=50, help="Pokemon level (default: 50)")
    parser.add_argument("--llm", choices=["gemini", "ollama", "none"], default=None,
                        help="LLM provider (default: auto-detect)")
    parser.add_argument("--scrape", action="store_true", help="Run scraper to update data")
    return parser.parse_args()


async def speed_loop(db: PokemonDatabase, level: int, llm_provider: str | None) -> bool:
    pokemon_a = prompt_pokemon(db, "Enter first Pokemon (EN/KR)")
    pokemon_b = prompt_pokemon(db, "Enter second Pokemon (EN/KR)")

    show_pokemon_info(pokemon_a, pokemon_b)

    comp = compare(pokemon_a, pokemon_b, level=level)
    show_comparison_table(comp)
    show_overtake_analysis(comp)

    if llm_provider != "none":
        with console.status("[bold magenta]Generating AI analysis...[/]"):
            analysis = await analyze(comp, provider=llm_provider)
        show_llm_analysis(analysis)
    else:
        show_llm_analysis(None)

    return ask_continue()


async def damage_loop(db: PokemonDatabase, level: int, llm_provider: str | None) -> bool:
    attacker = prompt_pokemon(db, "Enter attacker (EN/KR)")
    defender = prompt_pokemon(db, "Enter defender (EN/KR)")

    show_pokemon_info(attacker, defender)

    move = prompt_move()
    matrix = generate_damage_matrix(attacker, defender, move, level=level)

    show_damage_key_info(matrix)
    show_damage_table(matrix)

    if llm_provider != "none":
        with console.status("[bold magenta]Generating AI analysis...[/]"):
            analysis = await analyze(matrix, provider=llm_provider)
        show_llm_analysis(analysis)
    else:
        show_llm_analysis(None)

    return ask_continue()


async def main_loop(db: PokemonDatabase, level: int, llm_provider: str | None) -> None:
    show_welcome()

    while True:
        choice = show_main_menu()

        if choice == "1":
            should_continue = await speed_loop(db, level, llm_provider)
        else:
            should_continue = await damage_loop(db, level, llm_provider)

        if not should_continue:
            console.print("\n[bold cyan]Thanks for using Pokemon Calculator![/]\n")
            break


def main() -> None:
    args = parse_args()

    if args.scrape:
        import scraper
        scraper.main()

    console.print("[dim]Loading Pokemon database...[/]")
    db = PokemonDatabase()
    console.print(f"[dim]Loaded {len(db.pokemon_list)} Pokemon.[/]\n")

    asyncio.run(main_loop(db, level=args.level, llm_provider=args.llm))


if __name__ == "__main__":
    main()

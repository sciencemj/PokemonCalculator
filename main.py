import argparse
import asyncio

from pokemon import PokemonDatabase
from speed import compare
from damage import generate_damage_matrix
from faceoff import simulate
from i18n import t, set_language, LANGUAGES
from tui import (
    console,
    show_welcome,
    show_main_menu,
    prompt_pokemon,
    prompt_move,
    prompt_language,
    show_pokemon_info,
    show_comparison_table,
    show_overtake_analysis,
    show_damage_key_info,
    show_damage_table,
    show_faceoff,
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
    parser.add_argument("--lang", choices=list(LANGUAGES), default=None,
                        help="UI language: en or ko (default: ask at startup)")
    return parser.parse_args()


async def speed_loop(db: PokemonDatabase, level: int, llm_provider: str | None) -> bool:
    pokemon_a = prompt_pokemon(db, t("prompt_first"))
    if pokemon_a is None:
        return True
    pokemon_b = prompt_pokemon(db, t("prompt_second"))
    if pokemon_b is None:
        return True

    show_pokemon_info(pokemon_a, pokemon_b)

    comp = compare(pokemon_a, pokemon_b, level=level)
    show_comparison_table(comp)
    show_overtake_analysis(comp)

    if llm_provider != "none":
        with console.status(f"[bold magenta]{t('ai_generating')}[/]"):
            analysis = await analyze(comp, provider=llm_provider)
        show_llm_analysis(analysis)
    else:
        show_llm_analysis(None)

    return ask_continue()


async def damage_loop(db: PokemonDatabase, level: int, llm_provider: str | None) -> bool:
    attacker = prompt_pokemon(db, t("prompt_attacker"))
    if attacker is None:
        return True
    defender = prompt_pokemon(db, t("prompt_defender"))
    if defender is None:
        return True

    show_pokemon_info(attacker, defender)

    move = prompt_move()
    matrix = generate_damage_matrix(attacker, defender, move, level=level)

    show_damage_key_info(matrix)
    show_damage_table(matrix)

    if llm_provider != "none":
        with console.status(f"[bold magenta]{t('ai_generating')}[/]"):
            analysis = await analyze(matrix, provider=llm_provider)
        show_llm_analysis(analysis)
    else:
        show_llm_analysis(None)

    return ask_continue()


async def faceoff_loop(db: PokemonDatabase, level: int, llm_provider: str | None) -> bool:
    pokemon_a = prompt_pokemon(db, t("prompt_first"))
    if pokemon_a is None:
        return True
    pokemon_b = prompt_pokemon(db, t("prompt_second"))
    if pokemon_b is None:
        return True

    show_pokemon_info(pokemon_a, pokemon_b)

    try:
        with console.status(f"[bold cyan]{t('faceoff_loading')}[/]"):
            result = simulate(pokemon_a, pokemon_b, level=level)
    except Exception as exc:  # network/data failure must not crash the TUI
        console.print(f"[red]{t('faceoff_failed', exc=exc)}[/]")
        return ask_continue()
    show_faceoff(result)

    if llm_provider != "none":
        with console.status(f"[bold magenta]{t('ai_generating')}[/]"):
            analysis = await analyze(result, provider=llm_provider)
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
        elif choice == "2":
            should_continue = await damage_loop(db, level, llm_provider)
        else:
            should_continue = await faceoff_loop(db, level, llm_provider)

        if not should_continue:
            console.print(f"\n[bold cyan]{t('thanks')}[/]\n")
            break


def main() -> None:
    args = parse_args()

    if args.scrape:
        import scraper
        scraper.main()

    # Language: explicit --lang wins, otherwise ask once at startup.
    set_language(args.lang if args.lang else prompt_language())

    console.print(f"[dim]{t('loading_db')}[/]")
    db = PokemonDatabase()
    console.print(f"[dim]{t('loaded_db', n=len(db.pokemon_list))}[/]\n")

    asyncio.run(main_loop(db, level=args.level, llm_provider=args.llm))


if __name__ == "__main__":
    main()

from rich.console import Console
from rich.columns import Columns
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.markdown import Markdown
from rich.prompt import Prompt, Confirm

from pokemon import Pokemon, PokemonDatabase
from speed import SpeedComparison

console = Console()


def show_welcome() -> None:
    title = Text("Pokemon Speed Calculator", style="bold cyan")
    subtitle = Text("Compare speed stats between two Pokemon", style="dim")
    content = Text.assemble(title, "\n", subtitle)
    console.print(Panel(content, border_style="cyan", padding=(1, 2)))
    console.print()


def prompt_pokemon(db: PokemonDatabase, label: str) -> Pokemon:
    while True:
        query = Prompt.ask(f"[bold yellow]{label}[/]")
        if not query.strip():
            continue

        match, candidates = db.find(query)
        if match:
            # Show what we matched
            if candidates and candidates[0][1] < 100:
                console.print(f"  [dim]Matched:[/] [bold]{match.display_name_kr}[/] [dim](score: {candidates[0][1]:.0f})[/]")
            else:
                console.print(f"  [dim]Found:[/] [bold]{match.display_name_kr}[/]")
            return match

        if candidates:
            console.print("  [yellow]Pokemon not found. Did you mean:[/]")
            for i, (p, score) in enumerate(candidates[:5], 1):
                console.print(f"    [bold]{i}.[/] {p.display_name_kr} [dim](score: {score:.0f})[/]")

            choice = Prompt.ask("  [yellow]Enter number to select, or type again[/]", default="")
            if choice.isdigit() and 1 <= int(choice) <= len(candidates[:5]):
                selected = candidates[int(choice) - 1][0]
                console.print(f"  [dim]Selected:[/] [bold]{selected.display_name_kr}[/]")
                return selected
        else:
            console.print("  [red]Pokemon not found. Try again.[/]")


def show_pokemon_info(pokemon_a: Pokemon, pokemon_b: Pokemon) -> None:
    def make_panel(p: Pokemon) -> Panel:
        lines = [
            f"[bold]{p.display_name_kr}[/]",
            f"[dim]#{p.ndex:04d}[/]",
            f"Type: {p.type1}" + (f" / {p.type2}" if p.type2 else ""),
            f"",
            f"HP:  {p.hp:>3}  Atk: {p.atk:>3}  Def: {p.def_:>3}",
            f"SpA: {p.spa:>3}  SpD: {p.spd:>3}  [bold cyan]Spe: {p.spe:>3}[/]",
        ]
        return Panel("\n".join(lines), border_style="blue", width=42)

    console.print()
    console.print(Columns([make_panel(pokemon_a), make_panel(pokemon_b)], padding=2))


def show_comparison_table(comp: SpeedComparison) -> None:
    table = Table(
        title=f"Speed Comparison (Lv.{comp.level})",
        title_style="bold cyan",
        border_style="blue",
        show_lines=True,
    )

    table.add_column("Scenario", style="bold", min_width=20)
    table.add_column(
        f"{comp.pokemon_a.display_name}\n(Base: {comp.pokemon_a.spe})",
        justify="center", min_width=14,
    )
    table.add_column(
        f"{comp.pokemon_b.display_name}\n(Base: {comp.pokemon_b.spe})",
        justify="center", min_width=14,
    )
    table.add_column("Faster", justify="center", min_width=8)

    for row in comp.rows:
        label = f"{row.scenario.label}\n[dim]{row.scenario.nature_label}, {row.scenario.ev}EV" + (", Scarf" if row.scenario.scarf else "") + "[/]"

        if row.faster == "A":
            sa = f"[bold green]{row.speed_a}[/]"
            sb = f"[red]{row.speed_b}[/]"
            faster = f"[bold green]← {comp.pokemon_a.name}[/]"
        elif row.faster == "B":
            sa = f"[red]{row.speed_a}[/]"
            sb = f"[bold green]{row.speed_b}[/]"
            faster = f"[bold green]{comp.pokemon_b.name} →[/]"
        else:
            sa = f"[yellow]{row.speed_a}[/]"
            sb = f"[yellow]{row.speed_b}[/]"
            faster = "[yellow]Tie[/]"

        table.add_row(label, sa, sb, faster)

    console.print()
    console.print(table)


def show_overtake_analysis(comp: SpeedComparison) -> None:
    if not comp.overtakes:
        console.print()
        console.print(Panel(
            "[yellow]Both Pokemon have the same base speed - no overtake analysis needed.[/]",
            title="Overtake Analysis",
            border_style="yellow",
        ))
        return

    # Determine which is slower
    slower_name = comp.overtakes[0].pokemon_name

    table = Table(
        title=f"How can {slower_name} outspeed?",
        title_style="bold yellow",
        border_style="yellow",
    )
    table.add_column("Configuration", style="bold")
    table.add_column("Min EV Needed", justify="center")
    table.add_column("Result", style="dim")

    for o in comp.overtakes:
        ev_str = f"{o.required_ev}" if o.required_ev is not None else "Impossible"
        table.add_row(o.required_nature, ev_str, o.description)

    console.print()
    console.print(table)


def show_llm_analysis(analysis: str | None) -> None:
    console.print()
    if analysis:
        console.print(Panel(
            Markdown(analysis),
            title="[bold magenta]AI Analysis[/]",
            border_style="magenta",
            padding=(1, 2),
        ))
    else:
        console.print(Panel(
            "[dim]LLM analysis unavailable. Set GEMINI_API_KEY or run Ollama locally.[/]",
            title="AI Analysis",
            border_style="dim",
        ))


def ask_continue() -> bool:
    console.print()
    return Confirm.ask("[bold]Compare another pair?[/]", default=True)

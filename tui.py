from rich.console import Console
from rich.columns import Columns
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.markdown import Markdown
from rich.prompt import Prompt, Confirm

from pokemon import Pokemon, PokemonDatabase
from speed import SpeedComparison, OvertakeMatrix
from damage import DamageMatrix, Move, ALL_TYPES

console = Console()


def show_welcome() -> None:
    title = Text("Pokemon Calculator", style="bold cyan")
    subtitle = Text("Speed comparison and damage calculation tool", style="dim")
    content = Text.assemble(title, "\n", subtitle)
    console.print(Panel(content, border_style="cyan", padding=(1, 2)))
    console.print()


def show_main_menu() -> str:
    console.print(Panel(
        "[bold]1.[/] Speed Comparison\n[bold]2.[/] Damage Calculation",
        title="[bold cyan]Main Menu[/]",
        border_style="cyan",
        padding=(1, 2),
    ))
    return Prompt.ask("[bold yellow]Select mode[/]", choices=["1", "2"], default="1")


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


def _render_overtake_matrix(matrix: OvertakeMatrix) -> Table:
    table = Table(
        title=f"{matrix.pokemon.display_name} → {matrix.opponent.display_name} 추월 조건",
        title_style="bold yellow",
        border_style="yellow",
        show_lines=True,
    )

    table.add_column(
        f"{matrix.pokemon.display_name}\n(Base: {matrix.pokemon.spe})",
        style="bold", min_width=16,
    )
    for label in matrix.col_labels:
        table.add_column(
            f"vs {matrix.opponent.name}\n{label}",
            justify="center", min_width=12,
        )

    for row_idx, row_label in enumerate(matrix.row_labels):
        cells = []
        for cell in matrix.cells[row_idx]:
            if cell.required_ev is None:
                cells.append("[bold red]X[/]")
            else:
                cells.append(f"[green]{cell.required_ev}EV[/]\n[dim]→ {cell.result_speed}[/]")
        table.add_row(row_label, *cells)

    return table


def show_overtake_analysis(comp: SpeedComparison) -> None:
    console.print()
    console.print(_render_overtake_matrix(comp.overtake_a))
    console.print()
    console.print(_render_overtake_matrix(comp.overtake_b))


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


def prompt_move() -> Move:
    console.print("\n[bold cyan]Move Details[/]")

    name = Prompt.ask("[bold yellow]Move name (optional)[/]", default="")

    while True:
        power_str = Prompt.ask("[bold yellow]Move power[/]")
        if power_str.isdigit() and 1 <= int(power_str) <= 999:
            power = int(power_str)
            break
        console.print("  [red]Enter a number between 1 and 999.[/]")

    category = Prompt.ask(
        "[bold yellow]Category[/]",
        choices=["Physical", "Special"],
        default="Physical",
    )

    # Show types as numbered list
    type_list = "  ".join(f"[dim]{i+1}.[/]{t}" for i, t in enumerate(ALL_TYPES))
    console.print(f"  [dim]Types:[/] {type_list}")
    while True:
        type_input = Prompt.ask("[bold yellow]Move type (name or number)[/]")
        if type_input.isdigit() and 1 <= int(type_input) <= len(ALL_TYPES):
            type_ = ALL_TYPES[int(type_input) - 1]
            break
        elif type_input.title() in ALL_TYPES:
            type_ = type_input.title()
            break
        else:
            console.print(f"  [red]Unknown type. Enter a name (e.g. Fire) or number 1–{len(ALL_TYPES)}.[/]")

    return Move(power=power, type_=type_, category=category, name=name)


def show_damage_key_info(matrix: DamageMatrix) -> None:
    eff_labels = {
        0.0: "[bold red]No effect (0×)[/]",
        0.25: "[red]Quarter damage (¼×)[/]",
        0.5: "[red]Not very effective (½×)[/]",
        1.0: "[white]Neutral (1×)[/]",
        2.0: "[bold green]Super effective (2×)[/]",
        4.0: "[bold green]Hyper effective (4×)[/]",
    }
    eff_label = eff_labels.get(matrix.effectiveness, f"[white]{matrix.effectiveness}×[/]")
    stab_label = "[bold green]STAB (1.5×)[/]" if matrix.stab else "[dim]No STAB[/]"
    move_name = matrix.move.name or "Custom Move"
    lines = [
        f"[bold]Move:[/]          {move_name}  [{matrix.move.type_}]  {matrix.move.category}  Power {matrix.move.power}",
        f"[bold]STAB:[/]          {stab_label}",
        f"[bold]Effectiveness:[/] {eff_label}",
        f"[bold]Defender HP:[/]   {matrix.defender_hps[0]}  (base {matrix.defender.hp})",
    ]
    console.print()
    console.print(Panel("\n".join(lines), title="[bold cyan]Matchup Info[/]", border_style="cyan", padding=(1, 2)))


def show_damage_table(matrix: DamageMatrix) -> None:
    table = Table(
        title=f"Damage: {matrix.attacker.display_name} → {matrix.defender.display_name}  (Lv.{matrix.level})",
        title_style="bold cyan",
        border_style="blue",
        show_lines=True,
    )

    # First column: attacker scenarios
    table.add_column(
        f"[bold]{matrix.attacker.display_name}[/]\n↓Atk config  /  Def config→",
        style="bold",
        min_width=20,
    )

    # Defender scenario columns
    hp = matrix.defender_hps[0]
    for d_scen in matrix.defender_scenarios:
        table.add_column(
            f"[bold]{matrix.defender.display_name}[/]\n{d_scen.label}\nHP: {hp}",
            justify="center",
            min_width=16,
        )

    # Data rows
    for row_idx, a_scen in enumerate(matrix.attacker_scenarios):
        row_label = f"{a_scen.label}\n[dim]{a_scen.nature_label}[/]"
        cells = []
        for col_idx in range(len(matrix.defender_scenarios)):
            dr = matrix.cells[row_idx][col_idx]
            # Color: green if max >= 100% (OHKO), yellow if max >= 50% (potential 2HKO)
            if dr.max_pct >= 100.0:
                color = "bold green"
            elif dr.max_pct >= 50.0:
                color = "yellow"
            else:
                color = "white"
            cells.append(
                f"[{color}]{dr.min_dmg}–{dr.max_dmg}[/]\n"
                f"[dim]{dr.min_pct}%–{dr.max_pct}%[/]"
            )
        table.add_row(row_label, *cells)

    # Crit row (max attacker scenario)
    crit_cells = []
    for col_idx in range(len(matrix.defender_scenarios)):
        dr = matrix.cells[-1][col_idx]
        color = "bold green" if dr.crit_max_pct >= 100.0 else "yellow"
        crit_cells.append(
            f"[{color}]≤{dr.crit_max}[/]\n"
            f"[dim]≤{dr.crit_max_pct}%[/]"
        )
    table.add_row("[bold yellow]252 +Atk/SpA\n+ Crit[/]", *crit_cells)

    console.print()
    console.print(table)


def ask_continue() -> bool:
    console.print()
    return Confirm.ask("[bold]Calculate again?[/]", default=True)

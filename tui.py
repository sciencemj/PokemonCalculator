from rich.console import Console
from rich.columns import Columns
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.markdown import Markdown
from rich.prompt import Prompt, Confirm

from pokemon import Pokemon, PokemonDatabase
from speed import SpeedComparison, OvertakeMatrix
from damage import DamageMatrix, Move, ALL_TYPES, ko_result
from faceoff import FaceoffResult, DirectionResult
from abilities import immunity_for_ability
from i18n import t, disp

console = Console()

# Input-validation tuning
CANCEL_TOKENS = {"q", "quit", "b", "back", "exit", "cancel", "취소"}
CONFIRM_SCORE_THRESHOLD = 90  # fuzzy match scores below this ask for confirmation


def _is_cancel(text: str) -> bool:
    """True if the user typed a cancel/back token."""
    return text.strip().lower() in CANCEL_TOKENS


def _needs_confirmation(score: float) -> bool:
    """True if a fuzzy match score is uncertain enough to confirm with the user."""
    return score < CONFIRM_SCORE_THRESHOLD


def show_welcome() -> None:
    title = Text(t("app_title"), style="bold cyan")
    subtitle = Text(t("app_subtitle"), style="dim")
    content = Text.assemble(title, "\n", subtitle)
    console.print(Panel(content, border_style="cyan", padding=(1, 2)))
    console.print()


def show_main_menu() -> str:
    console.print(Panel(
        f"[bold]1.[/] {t('menu_speed')}\n"
        f"[bold]2.[/] {t('menu_damage')}\n"
        f"[bold]3.[/] {t('menu_faceoff')}  [dim]{t('menu_faceoff_hint')}[/]",
        title=f"[bold cyan]{t('menu_title')}[/]",
        border_style="cyan",
        padding=(1, 2),
    ))
    return Prompt.ask(f"[bold yellow]{t('menu_select')}[/]", choices=["1", "2", "3"], default="1")


def prompt_pokemon(db: PokemonDatabase, label: str) -> Pokemon | None:
    """Prompt for a Pokemon. Returns None if the user cancels (q / Ctrl-C / Ctrl-D)."""
    while True:
        try:
            query = Prompt.ask(f"[bold yellow]{label}[/] [dim]{t('cancel_hint')}[/]")
        except (EOFError, KeyboardInterrupt):
            console.print(f"  [dim]{t('cancelled')}[/]")
            return None

        if _is_cancel(query):
            console.print(f"  [dim]{t('cancelled')}[/]")
            return None
        if not query.strip():
            console.print(f"  [red]{t('need_name')}[/]")
            continue

        match, candidates = db.find(query)
        if match:
            score = candidates[0][1] if candidates else 100.0
            # Confirm uncertain fuzzy matches instead of silently accepting a typo.
            if candidates and _needs_confirmation(score):
                accept = Confirm.ask(
                    "  [yellow]" + t("confirm_match", q=query, name=disp(match), score=f"{score:.0f}") + "[/]",
                    default=True,
                )
                if not accept:
                    console.print(f"  [dim]{t('retry_input')}[/]")
                    continue
                console.print(f"  [dim]{t('matched')}[/] [bold]{disp(match)}[/]")
            elif candidates and score < 100:
                console.print(f"  [dim]{t('matched')}[/] [bold]{disp(match)}[/] [dim]({t('score', score=f'{score:.0f}')})[/]")
            else:
                console.print(f"  [dim]{t('found')}[/] [bold]{disp(match)}[/]")
            return match

        if candidates:
            console.print(f"  [yellow]{t('not_found_suggest')}[/]")
            for i, (p, score) in enumerate(candidates[:5], 1):
                console.print(f"    [bold]{i}.[/] {disp(p)} [dim]({t('score', score=f'{score:.0f}')})[/]")

            choice = Prompt.ask(f"  [yellow]{t('pick_number')}[/]", default="")
            if _is_cancel(choice):
                console.print(f"  [dim]{t('cancelled')}[/]")
                return None
            if choice.isdigit() and 1 <= int(choice) <= len(candidates[:5]):
                selected = candidates[int(choice) - 1][0]
                console.print(f"  [dim]{t('selected')}[/] [bold]{disp(selected)}[/]")
                return selected
        else:
            console.print(f"  [red]{t('no_match')}[/]")


def show_pokemon_info(pokemon_a: Pokemon, pokemon_b: Pokemon) -> None:
    def make_panel(p: Pokemon) -> Panel:
        lines = [
            f"[bold]{disp(p)}[/]",
            f"[dim]#{p.ndex:04d}[/]",
            f"{t('type')}: {p.type1}" + (f" / {p.type2}" if p.type2 else ""),
            f"",
            f"HP:  {p.hp:>3}  Atk: {p.atk:>3}  Def: {p.def_:>3}",
            f"SpA: {p.spa:>3}  SpD: {p.spd:>3}  [bold cyan]Spe: {p.spe:>3}[/]",
        ]
        return Panel("\n".join(lines), border_style="blue", width=42)

    console.print()
    console.print(Columns([make_panel(pokemon_a), make_panel(pokemon_b)], padding=2))


def show_comparison_table(comp: SpeedComparison) -> None:
    table = Table(
        title=t("speed_title", level=comp.level),
        title_style="bold cyan",
        border_style="blue",
        show_lines=True,
    )

    table.add_column(t("col_scenario"), style="bold", min_width=20)
    table.add_column(
        f"{disp(comp.pokemon_a)}\n({t('base')}: {comp.pokemon_a.spe})",
        justify="center", min_width=14,
    )
    table.add_column(
        f"{disp(comp.pokemon_b)}\n({t('base')}: {comp.pokemon_b.spe})",
        justify="center", min_width=14,
    )
    table.add_column(t("col_faster"), justify="center", min_width=8)

    for row in comp.rows:
        label = f"{row.scenario.label}\n[dim]{row.scenario.nature_label}, {row.scenario.ev}EV" + (", Scarf" if row.scenario.scarf else "") + "[/]"

        if row.faster == "A":
            sa = f"[bold green]{row.speed_a}[/]"
            sb = f"[red]{row.speed_b}[/]"
            faster = f"[bold green]← {disp(comp.pokemon_a)}[/]"
        elif row.faster == "B":
            sa = f"[red]{row.speed_a}[/]"
            sb = f"[bold green]{row.speed_b}[/]"
            faster = f"[bold green]{disp(comp.pokemon_b)} →[/]"
        else:
            sa = f"[yellow]{row.speed_a}[/]"
            sb = f"[yellow]{row.speed_b}[/]"
            faster = f"[yellow]{t('tie')}[/]"

        table.add_row(label, sa, sb, faster)

    console.print()
    console.print(table)


def _render_overtake_matrix(matrix: OvertakeMatrix) -> Table:
    table = Table(
        title=t("overtake_title", a=disp(matrix.pokemon), b=disp(matrix.opponent)),
        title_style="bold yellow",
        border_style="yellow",
        show_lines=True,
    )

    table.add_column(
        f"{disp(matrix.pokemon)}\n({t('base')}: {matrix.pokemon.spe})",
        style="bold", min_width=16,
    )
    for label in matrix.col_labels:
        table.add_column(
            f"vs {disp(matrix.opponent)}\n{label}",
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
            title=f"[bold magenta]{t('ai_analysis')}[/]",
            border_style="magenta",
            padding=(1, 2),
        ))
    else:
        console.print(Panel(
            f"[dim]{t('ai_unavailable')}[/]",
            title=t("ai_analysis"),
            border_style="dim",
        ))


def prompt_move() -> Move:
    console.print(f"\n[bold cyan]{t('move_details')}[/]")

    name = Prompt.ask(f"[bold yellow]{t('move_name_opt')}[/]", default="")

    while True:
        power_str = Prompt.ask(f"[bold yellow]{t('move_power')}[/]")
        if power_str.isdigit() and 1 <= int(power_str) <= 999:
            power = int(power_str)
            break
        console.print(f"  [red]{t('power_range')}[/]")

    category = Prompt.ask(
        f"[bold yellow]{t('category')}[/]",
        choices=["Physical", "Special"],
        default="Physical",
    )

    # Show types as numbered list
    type_list = "  ".join(f"[dim]{i+1}.[/]{ty}" for i, ty in enumerate(ALL_TYPES))
    console.print(f"  [dim]{t('types_label')}[/] {type_list}")
    while True:
        type_input = Prompt.ask(f"[bold yellow]{t('move_type_prompt')}[/]")
        if type_input.isdigit() and 1 <= int(type_input) <= len(ALL_TYPES):
            type_ = ALL_TYPES[int(type_input) - 1]
            break
        elif type_input.title() in ALL_TYPES:
            type_ = type_input.title()
            break
        else:
            console.print(f"  [red]{t('unknown_type', n=len(ALL_TYPES))}[/]")

    while True:
        hits_str = Prompt.ask(f"[bold yellow]{t('hits_prompt')}[/]", default="1")
        if hits_str.isdigit() and 1 <= int(hits_str) <= 10:
            hits = int(hits_str)
            break
        console.print(f"  [red]{t('hits_range')}[/]")
    hits_label = t("hits_fixed", n=hits) if hits > 1 else ""

    return Move(power=power, type_=type_, category=category, name=name,
                hits=hits, hits_label=hits_label)


def show_damage_key_info(matrix: DamageMatrix) -> None:
    eff_label = _effectiveness_label(matrix.effectiveness)
    stab_label = f"[bold green]{t('stab_yes')}[/]" if matrix.stab else f"[dim]{t('stab_no')}[/]"
    move_name = matrix.move.name or t("custom_move")
    if matrix.move.name_ko:
        move_name += f" / {matrix.move.name_ko}"
    hits_suffix = f"  ({matrix.move.hits_label})" if matrix.move.hits_label else ""
    lines = [
        f"[bold]{t('ki_move')}[/] {move_name}  [{matrix.move.type_}]  {matrix.move.category}  {t('power')} {matrix.move.power}{hits_suffix}",
        f"[bold]{t('ki_stab')}[/] {stab_label}",
        f"[bold]{t('ki_eff')}[/] {eff_label}",
        f"[bold]{t('ki_def_hp')}[/] {matrix.defender_hps[0]}  ({t('ki_base', n=matrix.defender.hp)})",
    ]
    console.print()
    console.print(Panel("\n".join(lines), title=f"[bold cyan]{t('matchup_info')}[/]", border_style="cyan", padding=(1, 2)))


def _ko_tag(min_dmg: int, max_dmg: int, hp: int) -> str:
    """Short, colored 'guaranteed N-hit KO' tag for a damage cell."""
    res = ko_result(min_dmg, max_dmg, hp)
    if res.guaranteed_hits is None:
        if res.best_hits is None:
            return f"[dim]{t('kotag_immune')}[/]"
        return f"[yellow]{t('kotag_random', n=res.best_hits)}[/]"
    if res.guaranteed_hits == 1:
        return f"[bold green]{t('kotag_ohko')}[/]"
    if res.best_hits is not None and res.best_hits < res.guaranteed_hits:
        return f"[green]{t('kotag_range', best=res.best_hits, guar=res.guaranteed_hits)}[/]"
    return f"[green]{t('kotag_guaranteed', n=res.guaranteed_hits)}[/]"


def _build_damage_table(matrix: DamageMatrix) -> Table:
    table = Table(
        title=t("dmg_title", a=disp(matrix.attacker), b=disp(matrix.defender), level=matrix.level),
        title_style="bold cyan",
        border_style="blue",
        show_lines=True,
    )

    # First column: attacker scenarios
    table.add_column(
        f"[bold]{disp(matrix.attacker)}[/]\n{t('dmg_axes')}",
        style="bold",
        min_width=20,
    )

    # Defender scenario columns
    hp = matrix.defender_hps[0]
    for d_scen in matrix.defender_scenarios:
        table.add_column(
            f"[bold]{disp(matrix.defender)}[/]\n{d_scen.label}\nHP: {hp}",
            justify="center",
            min_width=16,
        )

    # Data rows: min–max / %HP / guaranteed-KO verdict
    for row_idx, a_scen in enumerate(matrix.attacker_scenarios):
        row_label = f"{a_scen.label}\n[dim]{a_scen.nature_label}[/]"
        cells = []
        for col_idx in range(len(matrix.defender_scenarios)):
            dr = matrix.cells[row_idx][col_idx]
            dhp = matrix.defender_hps[col_idx]
            # Color the damage line by best-case %, KO tag uses the guaranteed (min-roll) verdict.
            if dr.max_pct >= 100.0:
                color = "bold green"
            elif dr.max_pct >= 50.0:
                color = "yellow"
            else:
                color = "white"
            cells.append(
                f"[{color}]{dr.min_dmg}–{dr.max_dmg}[/]\n"
                f"[dim]{dr.min_pct}%–{dr.max_pct}%[/]\n"
                f"{_ko_tag(dr.min_dmg, dr.max_dmg, dhp)}"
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
    table.add_row(f"[bold yellow]{t('crit_row')}[/]", *crit_cells)
    return table


def show_damage_table(matrix: DamageMatrix) -> None:
    console.print()
    console.print(_build_damage_table(matrix))


# ---------------------------------------------------------------------------
# Face-off simulation display
# ---------------------------------------------------------------------------
def _effectiveness_label(eff: float) -> str:
    styles = {
        0.0: ("bold red", "eff_0"),
        0.25: ("red", "eff_025"),
        0.5: ("red", "eff_05"),
        1.0: ("white", "eff_1"),
        2.0: ("bold green", "eff_2"),
        4.0: ("bold green", "eff_4"),
    }
    if eff in styles:
        style, key = styles[eff]
        return f"[{style}]{t(key)}[/]"
    return f"[white]{eff}×[/]"


def _direction_panel(direction: DirectionResult, defender_abilities: list[str]) -> None:
    attacker, defender = direction.attacker, direction.defender
    console.print()
    console.rule(f"[bold cyan]{disp(attacker)} → {disp(defender)}[/]")

    if direction.choice is None:
        console.print(f"  [red]{t('no_move')}[/]")
        return

    c = direction.choice
    stab_label = f"[green]{t('stab_short_yes')}[/]" if c.stab else f"[dim]{t('stab_short_no')}[/]"
    name_disp = c.move.name + (f" / {c.move.name_ko}" if c.move.name_ko else "")
    hits_disp = f"  [yellow]·{c.move.hits_label}[/]" if c.move.hits_label else ""
    console.print(
        f"  [bold]{t('chosen_move')}[/] [bold]{name_disp}[/]  [{c.move.type_}]  {c.move.category}  {t('power')} {c.move.power}{hits_disp}"
    )
    console.print(
        f"  [bold]{t('rationale')}[/] "
        + t("rationale_body", stab=stab_label, eff=_effectiveness_label(c.effectiveness), n=c.considered)
    )

    # Transparency: ability-based immunity that steered the selection.
    atk_types = [ty for ty in (attacker.type1, attacker.type2) if ty]
    for ab in defender_abilities:
        imm = immunity_for_ability(ab)
        if imm and imm in atk_types:
            console.print(f"  [yellow]{t('ability_steered', ab=ab, type=imm)}[/]")
    if c.immune_ability:
        console.print(f"  [bold red]{t('ability_immune', ab=c.immune_ability)}[/]")

    if direction.matrix is not None:
        console.print(_build_damage_table(direction.matrix))
    if direction.rep_range is not None and direction.rep_ko is not None:
        r = direction.rep_range
        console.print(
            "  [bold green]"
            + t("rep_line", min=r.min_dmg, max=r.max_dmg, minp=r.min_pct, maxp=r.max_pct, ko=direction.rep_ko.label)
            + "[/]"
        )


def show_faceoff(result: FaceoffResult) -> None:
    a, b = result.pokemon_a, result.pokemon_b

    console.print()
    console.print(Panel(
        f"[bold]{disp(a)}[/]    [dim]vs[/]    [bold]{disp(b)}[/]\n"
        f"[dim]{t('faceoff_format', level=result.level)}[/]",
        title=f"[bold magenta]{t('faceoff_title')}[/]",
        border_style="magenta",
        padding=(1, 2),
    ))

    first_name = {"A": disp(a), "B": disp(b), "Tie": t("first_tie")}[result.first]
    console.print(Panel(
        f"[bold yellow]{result.verdict}[/]\n"
        f"[dim]" + t("speed_line", a=disp(a), sa=result.speed_a, b=disp(b), sb=result.speed_b, first=first_name) + "[/]",
        title=f"[bold]{t('verdict_title')}[/]",
        border_style="yellow",
        padding=(1, 2),
    ))

    console.print(
        f"[dim]" + t("abilities_line", a=disp(a), aa=", ".join(result.abilities_a) or "-",
                      b=disp(b), bb=", ".join(result.abilities_b) or "-") + "[/]"
    )

    _direction_panel(result.a_to_b, result.abilities_b)
    _direction_panel(result.b_to_a, result.abilities_a)

    console.print()
    console.print(Panel(
        "\n".join(f"• {x}" for x in result.assumptions)
        + f"\n• {t('formula_note')}",
        title=f"[bold]{t('assumptions_title')}[/]",
        border_style="dim",
        padding=(1, 2),
    ))


def ask_continue() -> bool:
    console.print()
    return Confirm.ask(f"[bold]{t('again')}[/]", default=True)


def prompt_language() -> str:
    """Ask the user to pick a UI language at startup. Returns 'en' or 'ko'."""
    console.print(Panel(
        "[bold]1.[/] English\n[bold]2.[/] 한국어",
        title="[bold cyan]Language / 언어[/]",
        border_style="cyan",
        padding=(1, 2),
    ))
    try:
        choice = Prompt.ask("[bold yellow]Language / 언어[/]", choices=["1", "2"], default="2")
    except (EOFError, KeyboardInterrupt):
        return "ko"
    return "en" if choice == "1" else "ko"

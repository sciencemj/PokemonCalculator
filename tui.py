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
    title = Text("Pokemon Calculator", style="bold cyan")
    subtitle = Text("Speed comparison and damage calculation tool", style="dim")
    content = Text.assemble(title, "\n", subtitle)
    console.print(Panel(content, border_style="cyan", padding=(1, 2)))
    console.print()


def show_main_menu() -> str:
    console.print(Panel(
        "[bold]1.[/] Speed Comparison\n"
        "[bold]2.[/] Damage Calculation\n"
        "[bold]3.[/] Face-off Simulation  [dim](이름만 입력 → 자동 기술선택·양방향 대면)[/]",
        title="[bold cyan]Main Menu[/]",
        border_style="cyan",
        padding=(1, 2),
    ))
    return Prompt.ask("[bold yellow]Select mode[/]", choices=["1", "2", "3"], default="1")


def prompt_pokemon(db: PokemonDatabase, label: str) -> Pokemon | None:
    """Prompt for a Pokemon. Returns None if the user cancels (q / Ctrl-C / Ctrl-D)."""
    while True:
        try:
            query = Prompt.ask(f"[bold yellow]{label}[/] [dim]('q'로 취소)[/]")
        except (EOFError, KeyboardInterrupt):
            console.print("  [dim]취소됨 — 메뉴로 돌아갑니다.[/]")
            return None

        if _is_cancel(query):
            console.print("  [dim]취소됨 — 메뉴로 돌아갑니다.[/]")
            return None
        if not query.strip():
            console.print("  [red]이름을 입력하세요 (영문/한글), 또는 'q'로 취소.[/]")
            continue

        match, candidates = db.find(query)
        if match:
            score = candidates[0][1] if candidates else 100.0
            # Confirm uncertain fuzzy matches instead of silently accepting a typo.
            if candidates and _needs_confirmation(score):
                accept = Confirm.ask(
                    f"  [yellow]'{query}' → [bold]{match.display_name_kr}[/] "
                    f"[dim](유사도 {score:.0f})[/] 이게 맞나요?[/]",
                    default=True,
                )
                if not accept:
                    console.print("  [dim]다시 입력하세요.[/]")
                    continue
                console.print(f"  [dim]Matched:[/] [bold]{match.display_name_kr}[/]")
            elif candidates and score < 100:
                console.print(f"  [dim]Matched:[/] [bold]{match.display_name_kr}[/] [dim](유사도 {score:.0f})[/]")
            else:
                console.print(f"  [dim]Found:[/] [bold]{match.display_name_kr}[/]")
            return match

        if candidates:
            console.print("  [yellow]포켓몬을 찾지 못했습니다. 이걸 찾으셨나요:[/]")
            for i, (p, score) in enumerate(candidates[:5], 1):
                console.print(f"    [bold]{i}.[/] {p.display_name_kr} [dim](유사도 {score:.0f})[/]")

            choice = Prompt.ask("  [yellow]번호를 입력해 선택, 다시 입력, 또는 'q' 취소[/]", default="")
            if _is_cancel(choice):
                console.print("  [dim]취소됨 — 메뉴로 돌아갑니다.[/]")
                return None
            if choice.isdigit() and 1 <= int(choice) <= len(candidates[:5]):
                selected = candidates[int(choice) - 1][0]
                console.print(f"  [dim]Selected:[/] [bold]{selected.display_name_kr}[/]")
                return selected
        else:
            console.print("  [red]일치하는 포켓몬이 없습니다. 철자를 확인하거나 'q'로 취소하세요.[/]")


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

    while True:
        hits_str = Prompt.ask("[bold yellow]연속 타수 (단타=1)[/]", default="1")
        if hits_str.isdigit() and 1 <= int(hits_str) <= 10:
            hits = int(hits_str)
            break
        console.print("  [red]1~10 사이 숫자를 입력하세요.[/]")
    hits_label = f"{hits}회 연속" if hits > 1 else ""

    return Move(power=power, type_=type_, category=category, name=name,
                hits=hits, hits_label=hits_label)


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
    if matrix.move.name_ko:
        move_name += f" / {matrix.move.name_ko}"
    hits_suffix = f"  ({matrix.move.hits_label})" if matrix.move.hits_label else ""
    lines = [
        f"[bold]Move:[/]          {move_name}  [{matrix.move.type_}]  {matrix.move.category}  Power {matrix.move.power}{hits_suffix}",
        f"[bold]STAB:[/]          {stab_label}",
        f"[bold]Effectiveness:[/] {eff_label}",
        f"[bold]Defender HP:[/]   {matrix.defender_hps[0]}  (base {matrix.defender.hp})",
    ]
    console.print()
    console.print(Panel("\n".join(lines), title="[bold cyan]Matchup Info[/]", border_style="cyan", padding=(1, 2)))


def _ko_tag(min_dmg: int, max_dmg: int, hp: int) -> str:
    """Short, colored 'guaranteed N-hit KO' tag for a damage cell."""
    res = ko_result(min_dmg, max_dmg, hp)
    if res.guaranteed_hits is None:
        if res.best_hits is None:
            return "[dim]무효[/]"
        return f"[yellow]난수 {res.best_hits}타[/]"
    if res.guaranteed_hits == 1:
        return "[bold green]확정 1타(OHKO)[/]"
    if res.best_hits is not None and res.best_hits < res.guaranteed_hits:
        return f"[green]{res.best_hits}~{res.guaranteed_hits}타[/]"
    return f"[green]확정 {res.guaranteed_hits}타[/]"


def _build_damage_table(matrix: DamageMatrix) -> Table:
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
    table.add_row("[bold yellow]252 +Atk/SpA\n+ Crit[/]", *crit_cells)
    return table


def show_damage_table(matrix: DamageMatrix) -> None:
    console.print()
    console.print(_build_damage_table(matrix))


# ---------------------------------------------------------------------------
# Face-off simulation display
# ---------------------------------------------------------------------------
def _effectiveness_label(eff: float) -> str:
    labels = {
        0.0: "[bold red]무효 (0×)[/]",
        0.25: "[red]반의반 (¼×)[/]",
        0.5: "[red]반감 (½×)[/]",
        1.0: "[white]보통 (1×)[/]",
        2.0: "[bold green]효과적 (2×)[/]",
        4.0: "[bold green]매우 효과적 (4×)[/]",
    }
    return labels.get(eff, f"[white]{eff}×[/]")


def _direction_panel(direction: DirectionResult, defender_abilities: list[str]) -> None:
    attacker, defender = direction.attacker, direction.defender
    console.print()
    console.rule(f"[bold cyan]{attacker.display_name} → {defender.display_name}[/]")

    if direction.choice is None:
        console.print("  [red]사용 가능한 공격기를 찾지 못했습니다 (데이터 누락 또는 변화기만 보유).[/]")
        return

    c = direction.choice
    stab_label = "[green]STAB(1.5×)[/]" if c.stab else "[dim]STAB 없음[/]"
    name_disp = c.move.name + (f" / {c.move.name_ko}" if c.move.name_ko else "")
    hits_disp = f"  [yellow]·{c.move.hits_label}[/]" if c.move.hits_label else ""
    console.print(
        f"  [bold]선택 기술:[/] [bold]{name_disp}[/]  [{c.move.type_}]  {c.move.category}  위력 {c.move.power}{hits_disp}"
    )
    console.print(
        f"  [bold]선택 근거:[/] {stab_label} · 타입 상성 {_effectiveness_label(c.effectiveness)} · "
        f"공격기 후보 {c.considered}개 중 (STAB×위력×상성) 최고 점수"
    )

    # Transparency: ability-based immunity that steered the selection.
    atk_types = [t for t in (attacker.type1, attacker.type2) if t]
    for ab in defender_abilities:
        imm = immunity_for_ability(ab)
        if imm and imm in atk_types:
            console.print(f"  [yellow]⚠ 상대 특성 '{ab}' → {imm} 기술 무효, 다른 타입 기술을 선택함[/]")
    if c.immune_ability:
        console.print(f"  [bold red]⚠ 선택 기술이 상대 특성 '{c.immune_ability}'에 무효 — 유효한 다른 공격기 없음[/]")

    if direction.matrix is not None:
        console.print(_build_damage_table(direction.matrix))
    if direction.rep_range is not None and direction.rep_ko is not None:
        r = direction.rep_range
        console.print(
            f"  [bold]대표 가정(252+공격 vs 무방어 투자):[/] {r.min_dmg}–{r.max_dmg} "
            f"({r.min_pct}%–{r.max_pct}%)  →  [bold green]{direction.rep_ko.label}[/]"
        )


def show_faceoff(result: FaceoffResult) -> None:
    a, b = result.pokemon_a, result.pokemon_b

    console.print()
    console.print(Panel(
        f"[bold]{a.display_name_kr}[/]    [dim]vs[/]    [bold]{b.display_name_kr}[/]\n"
        f"[dim]Lv.{result.level}  ·  포맷: Champions (표준 가정)[/]",
        title="[bold magenta]Face-off Simulation[/]",
        border_style="magenta",
        padding=(1, 2),
    ))

    first_name = {"A": a.display_name, "B": b.display_name, "Tie": "동시(스피드 동률)"}[result.first]
    console.print(Panel(
        f"[bold yellow]{result.verdict}[/]\n"
        f"[dim]스피드(252/+성격): {a.display_name} {result.speed_a}  vs  "
        f"{b.display_name} {result.speed_b}  →  선공 {first_name}[/]",
        title="[bold]판정[/]",
        border_style="yellow",
        padding=(1, 2),
    ))

    console.print(
        f"[dim]특성(가정): {a.display_name} = {', '.join(result.abilities_a) or '-'}  /  "
        f"{b.display_name} = {', '.join(result.abilities_b) or '-'}[/]"
    )

    _direction_panel(result.a_to_b, result.abilities_b)
    _direction_panel(result.b_to_a, result.abilities_a)

    console.print()
    console.print(Panel(
        "\n".join(f"• {x}" for x in result.assumptions)
        + "\n• 데미지 공식: 기존 calc_damage 재사용(floor 연쇄, STAB→상성 순차 floor). 외부 계산기 교차검증용.",
        title="[bold]적용 가정 · 공식[/]",
        border_style="dim",
        padding=(1, 2),
    ))


def ask_continue() -> bool:
    console.print()
    return Confirm.ask("[bold]Calculate again?[/]", default=True)

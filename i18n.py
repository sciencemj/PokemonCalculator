"""Minimal i18n layer: a bilingual (en/ko) string catalog plus a global
language switch used across the TUI, face-off verdicts and LLM prompts.

Design:
  * `set_language("en"|"ko")` flips a module-global; `t(key, **kw)` renders the
    catalog entry for the active language and `.format(**kw)`s in any values.
  * `disp(pokemon)` returns the Pokemon name in the active language (Korean name
    when available in ko mode, English display name otherwise).
  * Default language is Korean so the existing behaviour/tests are unchanged
    when no language is selected; competitive jargon labels (No Invest, 252 +Atk,
    Max Speed, STAB ...) stay English in BOTH modes on purpose.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pokemon import Pokemon

LANGUAGES = ("en", "ko")
DEFAULT_LANGUAGE = "ko"

_lang = DEFAULT_LANGUAGE


def set_language(lang: str) -> None:
    """Set the active language. Unknown values fall back to the default."""
    global _lang
    _lang = lang if lang in LANGUAGES else DEFAULT_LANGUAGE


def get_language() -> str:
    return _lang


def reset_language() -> None:
    """Restore the default language (used by tests to avoid leakage)."""
    set_language(DEFAULT_LANGUAGE)


def t(key: str, **kwargs) -> str:
    """Translate `key` into the active language, formatting in `kwargs`.

    Falls back to English, then to the raw key, so a missing entry is visible
    rather than fatal.
    """
    entry = STRINGS.get(key)
    if entry is None:
        return key.format(**kwargs) if kwargs else key
    text = entry.get(_lang) or entry.get("en") or key
    return text.format(**kwargs) if kwargs else text


def disp(pokemon: "Pokemon") -> str:
    """Pokemon name in the active language.

    ko: Korean name (with form), falling back to the English display name when
    no Korean name is known. en: the English display name.
    """
    if _lang == "ko" and getattr(pokemon, "korean", ""):
        if pokemon.form:
            return f"{pokemon.korean} ({pokemon.form})"
        return pokemon.korean
    return pokemon.display_name


# ---------------------------------------------------------------------------
# Catalog. Keys are grouped by screen. {placeholders} match t(...) kwargs.
# ---------------------------------------------------------------------------
STRINGS: dict[str, dict[str, str]] = {
    # --- app / menu ---
    "app_title": {"en": "Pokemon Calculator", "ko": "포켓몬 계산기"},
    "app_subtitle": {
        "en": "Speed comparison and damage calculation tool",
        "ko": "스피드 비교 · 데미지 계산 도구",
    },
    "menu_title": {"en": "Main Menu", "ko": "메인 메뉴"},
    "menu_speed": {"en": "Speed Comparison", "ko": "스피드 비교"},
    "menu_damage": {"en": "Damage Calculation", "ko": "데미지 계산"},
    "menu_faceoff": {"en": "Face-off Simulation", "ko": "대면 시뮬레이션"},
    "menu_faceoff_hint": {
        "en": "(names only → auto move-pick · two-way matchup)",
        "ko": "(이름만 입력 → 자동 기술선택·양방향 대면)",
    },
    "menu_select": {"en": "Select mode", "ko": "모드 선택"},
    "thanks": {
        "en": "Thanks for using Pokemon Calculator!",
        "ko": "포켓몬 계산기를 이용해 주셔서 감사합니다!",
    },
    "loading_db": {"en": "Loading Pokemon database...", "ko": "포켓몬 데이터베이스 로딩 중..."},
    "loaded_db": {"en": "Loaded {n} Pokemon.", "ko": "포켓몬 {n}마리 로드 완료."},
    "lang_prompt": {"en": "Language / 언어", "ko": "Language / 언어"},

    # --- pokemon prompt ---
    "prompt_first": {"en": "Enter first Pokemon (EN/KR)", "ko": "첫 번째 포켓몬 (영문/한글)"},
    "prompt_second": {"en": "Enter second Pokemon (EN/KR)", "ko": "두 번째 포켓몬 (영문/한글)"},
    "prompt_attacker": {"en": "Enter attacker (EN/KR)", "ko": "공격 포켓몬 (영문/한글)"},
    "prompt_defender": {"en": "Enter defender (EN/KR)", "ko": "방어 포켓몬 (영문/한글)"},
    "cancel_hint": {"en": "('q' to cancel)", "ko": "('q'로 취소)"},
    "cancelled": {"en": "Cancelled — back to menu.", "ko": "취소됨 — 메뉴로 돌아갑니다."},
    "need_name": {
        "en": "Enter a name (EN/KR), or 'q' to cancel.",
        "ko": "이름을 입력하세요 (영문/한글), 또는 'q'로 취소.",
    },
    "confirm_match": {
        "en": "'{q}' → [bold]{name}[/] [dim](score {score})[/] — is this right?",
        "ko": "'{q}' → [bold]{name}[/] [dim](유사도 {score})[/] 이게 맞나요?",
    },
    "retry_input": {"en": "Try again.", "ko": "다시 입력하세요."},
    "matched": {"en": "Matched:", "ko": "매칭:"},
    "found": {"en": "Found:", "ko": "찾음:"},
    "selected": {"en": "Selected:", "ko": "선택됨:"},
    "score": {"en": "score {score}", "ko": "유사도 {score}"},
    "not_found_suggest": {
        "en": "Pokemon not found. Did you mean:",
        "ko": "포켓몬을 찾지 못했습니다. 이걸 찾으셨나요:",
    },
    "pick_number": {
        "en": "Enter a number to pick, retype, or 'q' to cancel",
        "ko": "번호를 입력해 선택, 다시 입력, 또는 'q' 취소",
    },
    "no_match": {
        "en": "No matching Pokemon. Check spelling or 'q' to cancel.",
        "ko": "일치하는 포켓몬이 없습니다. 철자를 확인하거나 'q'로 취소하세요.",
    },

    # --- pokemon info / shared ---
    "type": {"en": "Type", "ko": "타입"},

    # --- speed comparison ---
    "speed_title": {"en": "Speed Comparison (Lv.{level})", "ko": "스피드 비교 (Lv.{level})"},
    "col_scenario": {"en": "Scenario", "ko": "시나리오"},
    "col_faster": {"en": "Faster", "ko": "선행"},
    "tie": {"en": "Tie", "ko": "동률"},
    "base": {"en": "Base", "ko": "종족값"},
    "overtake_title": {"en": "{a} → {b}: outspeed needs", "ko": "{a} → {b} 추월 조건"},

    # --- llm panel ---
    "ai_analysis": {"en": "AI Analysis", "ko": "AI 분석"},
    "ai_unavailable": {
        "en": "LLM analysis unavailable. Set GEMINI_API_KEY or run Ollama locally.",
        "ko": "LLM 분석을 사용할 수 없습니다. GEMINI_API_KEY를 설정하거나 Ollama를 실행하세요.",
    },
    "ai_generating": {"en": "Generating AI analysis...", "ko": "AI 분석 생성 중..."},

    # --- move prompt ---
    "move_details": {"en": "Move Details", "ko": "기술 정보"},
    "move_name_opt": {"en": "Move name (optional)", "ko": "기술명 (선택)"},
    "move_power": {"en": "Move power", "ko": "기술 위력"},
    "power_range": {"en": "Enter a number between 1 and 999.", "ko": "1~999 사이 숫자를 입력하세요."},
    "category": {"en": "Category", "ko": "분류"},
    "types_label": {"en": "Types:", "ko": "타입:"},
    "move_type_prompt": {"en": "Move type (name or number)", "ko": "기술 타입 (이름 또는 번호)"},
    "unknown_type": {
        "en": "Unknown type. Enter a name (e.g. Fire) or number 1–{n}.",
        "ko": "알 수 없는 타입. 이름(예: Fire) 또는 1–{n} 번호를 입력하세요.",
    },
    "hits_prompt": {"en": "Hit count (single=1)", "ko": "연속 타수 (단타=1)"},
    "hits_range": {"en": "Enter a number 1–10.", "ko": "1~10 사이 숫자를 입력하세요."},

    # --- damage key info ---
    "matchup_info": {"en": "Matchup Info", "ko": "대결 정보"},
    "ki_move": {"en": "Move:", "ko": "기술:"},
    "ki_stab": {"en": "STAB:", "ko": "자속:"},
    "ki_eff": {"en": "Effectiveness:", "ko": "타입상성:"},
    "ki_def_hp": {"en": "Defender HP:", "ko": "방어 HP:"},
    "ki_base": {"en": "base {n}", "ko": "종족 {n}"},
    "custom_move": {"en": "Custom Move", "ko": "직접 입력 기술"},
    "stab_yes": {"en": "STAB (1.5×)", "ko": "자속 (1.5×)"},
    "stab_no": {"en": "No STAB", "ko": "자속 아님"},

    # effectiveness labels (shared by damage + faceoff)
    "eff_0": {"en": "No effect (0×)", "ko": "무효 (0×)"},
    "eff_025": {"en": "Quarter damage (¼×)", "ko": "반의반 (¼×)"},
    "eff_05": {"en": "Not very effective (½×)", "ko": "반감 (½×)"},
    "eff_1": {"en": "Neutral (1×)", "ko": "보통 (1×)"},
    "eff_2": {"en": "Super effective (2×)", "ko": "효과적 (2×)"},
    "eff_4": {"en": "Hyper effective (4×)", "ko": "매우 효과적 (4×)"},

    # --- damage table ---
    "dmg_title": {"en": "Damage: {a} → {b}  (Lv.{level})", "ko": "데미지: {a} → {b}  (Lv.{level})"},
    "dmg_axes": {"en": "↓Atk config  /  Def config→", "ko": "↓공격 투자  /  방어 투자→"},
    "crit_row": {"en": "252 +Atk/SpA\n+ Crit", "ko": "252 +공격\n+ 급소"},

    # --- KO tags (table cells) ---
    "kotag_immune": {"en": "immune", "ko": "무효"},
    "kotag_random": {"en": "rand {n}", "ko": "난수 {n}타"},
    "kotag_ohko": {"en": "OHKO", "ko": "확정 1타(OHKO)"},
    "kotag_range": {"en": "{best}–{guar}HKO", "ko": "{best}~{guar}타"},
    "kotag_guaranteed": {"en": "{n}HKO", "ko": "확정 {n}타"},

    # --- KO verdict labels (KOResult.label) ---
    "ko_none": {"en": "No damage (immune)", "ko": "데미지 없음 (무효)"},
    "ko_ohko": {"en": "Guaranteed OHKO", "ko": "확정 1타 (OHKO)"},
    "ko_nhko": {"en": "Guaranteed {n}HKO", "ko": "확정 {n}타 ({n}HKO)"},
    "ko_rangehko": {"en": "{best}–{guar}HKO (poss. {best})", "ko": "{best}~{guar}타 (난수 {best}타)"},
    "ko_minhko": {"en": "≥{best} hits (random)", "ko": "최소 {best}타 (난수)"},

    # --- multi-hit labels (Move.hits_label) ---
    "hits_fixed": {"en": "{n} hits", "ko": "{n}회 연속"},
    "hits_var": {"en": "{min}–{max} hits ({eff} assumed)", "ko": "{min}~{max}회 연속 ({eff}회 가정)"},

    # --- face-off display ---
    "faceoff_title": {"en": "Face-off Simulation", "ko": "대면 시뮬레이션"},
    "faceoff_format": {"en": "Lv.{level}  ·  Format: Champions (standard)", "ko": "Lv.{level}  ·  포맷: Champions (표준 가정)"},
    "verdict_title": {"en": "Verdict", "ko": "판정"},
    "speed_line": {
        "en": "Speed (252/+nat): {a} {sa}  vs  {b} {sb}  →  first {first}",
        "ko": "스피드(252/+성격): {a} {sa}  vs  {b} {sb}  →  선공 {first}",
    },
    "abilities_line": {"en": "Abilities (assumed): {a} = {aa}  /  {b} = {bb}", "ko": "특성(가정): {a} = {aa}  /  {b} = {bb}"},
    "no_move": {
        "en": "No usable damaging move found (missing data or status-only).",
        "ko": "사용 가능한 공격기를 찾지 못했습니다 (데이터 누락 또는 변화기만 보유).",
    },
    "chosen_move": {"en": "Chosen move:", "ko": "선택 기술:"},
    "power": {"en": "Power", "ko": "위력"},
    "rationale": {"en": "Why:", "ko": "선택 근거:"},
    "rationale_body": {
        "en": "{stab} · type eff {eff} · top score (STAB×power×eff) of {n} damaging moves",
        "ko": "{stab} · 타입 상성 {eff} · 공격기 후보 {n}개 중 (STAB×위력×상성) 최고 점수",
    },
    "stab_short_yes": {"en": "STAB(1.5×)", "ko": "STAB(1.5×)"},
    "stab_short_no": {"en": "no STAB", "ko": "STAB 없음"},
    "ability_steered": {
        "en": "⚠ Opponent ability '{ab}' → {type} moves void; picked another type",
        "ko": "⚠ 상대 특성 '{ab}' → {type} 기술 무효, 다른 타입 기술 선택",
    },
    "ability_immune": {
        "en": "⚠ Chosen move is void vs ability '{ab}' — no other usable move",
        "ko": "⚠ 선택 기술이 상대 특성 '{ab}'에 무효 — 유효한 다른 공격기 없음",
    },
    "rep_line": {
        "en": "Representative (252+ off vs no-def): {min}–{max} ({minp}%–{maxp}%)  →  {ko}",
        "ko": "대표 가정(252+공격 vs 무방어 투자): {min}–{max} ({minp}%–{maxp}%)  →  {ko}",
    },
    "assumptions_title": {"en": "Assumptions · Formula", "ko": "적용 가정 · 공식"},
    "formula_note": {
        "en": "Damage formula: reuses calc_damage (chained floors, STAB→eff sequential floor). For external cross-check.",
        "ko": "데미지 공식: 기존 calc_damage 재사용(floor 연쇄, STAB→상성 순차 floor). 외부 계산기 교차검증용.",
    },

    # --- face-off verdict / assumptions (faceoff.py) ---
    "first_tie": {"en": "Tie (equal speed)", "ko": "동시(스피드 동률)"},
    "no_dmg_short": {"en": "no damage", "ko": "데미지 없음"},
    "verdict_tie": {
        "en": "Inconclusive/draw — first: {first}. {a}: {ako} / {b}: {bko}",
        "ko": "판정 불가/무승부 — 선공: {first}. {a}: {ako} / {b}: {bko}",
    },
    "verdict_win": {
        "en": "{win} advantage — first: {first}. {a}→{b}: {ako} / {b}→{a}: {bko}",
        "ko": "{win} 우세 — 선공: {first}. {a}→{b}: {ako} / {b}→{a}: {bko}",
    },
    "assume_spread": {
        "en": "Level {level}, both sides max-offense (252 EV / +nature, 0 def EV), speed 252/+nature.",
        "ko": "레벨 {level}, 양쪽 최대공격 가정(252 EV / +성격, 방어 투자 0), 스피드는 252/+성격 최속.",
    },
    "assume_move": {
        "en": "Move = the single best damaging move (STAB·power·type-eff incl. ability immunity) from the PokeAPI learnset.",
        "ko": "기술은 PokeAPI 습득기 중 상대에게 STAB·위력·타입상성(특성면역 반영)이 가장 높은 공격기 1개를 자동 선택.",
    },
    "assume_first": {
        "en": "First strike = raw Speed only (no priority/Trick Room/items). Guaranteed N-hit at min (0.85) roll.",
        "ko": "선공은 순수 스피드 비교(우선도 기술/트릭룸/도구 미반영). 확정 N타는 최소 난수(0.85) 기준.",
    },

    # --- face-off loop status / errors ---
    "faceoff_loading": {
        "en": "Loading learnset/abilities from PokeAPI... (slow first time, then cached)",
        "ko": "PokeAPI에서 습득기·특성 로딩 중... (최초 1회만 느림, 이후 캐시)",
    },
    "faceoff_failed": {
        "en": "Face-off simulation failed: could not load PokeAPI data ({exc}).",
        "ko": "대면 시뮬레이션 실패: PokeAPI 데이터를 불러오지 못했습니다 ({exc}).",
    },

    # --- continue ---
    "again": {"en": "Calculate again?", "ko": "다시 계산할까요?"},
}

"""Flask backend for the Pokemon Calculator GUI.

Pure glue: it reuses the exact same calculation modules as the TUI
(`speed`, `damage`, `faceoff`, `i18n`) and only serializes their dataclasses to
JSON for the browser front-end. No formula is re-implemented here.

Run:
    uv run python gui_server.py            # http://127.0.0.1:5000
    uv run python gui_server.py --port 8080 --level 100
"""

from __future__ import annotations

import argparse

from flask import Flask, jsonify, render_template, request

import i18n
from pokemon import Pokemon, PokemonDatabase
from speed import compare, SpeedComparison, OvertakeMatrix
from damage import (
    Move,
    DamageMatrix,
    ALL_TYPES,
    generate_damage_matrix,
    get_effectiveness,
    ko_result,
)
from faceoff import simulate, FaceoffResult, DirectionResult

app = Flask(__name__)
DB = PokemonDatabase()


# ---------------------------------------------------------------------------
# Serialization helpers — dataclasses -> plain dicts the front-end consumes.
# ---------------------------------------------------------------------------
def _set_lang() -> None:
    """Apply the request's language to the global i18n state (default ko)."""
    lang = request.values.get("lang")
    if not lang and request.is_json:
        lang = (request.get_json(silent=True) or {}).get("lang")
    i18n.set_language(lang or i18n.DEFAULT_LANGUAGE)


def s_pokemon(p: Pokemon) -> dict:
    return {
        "ndex": p.ndex,
        "name": i18n.disp(p),
        "en": p.display_name,
        "ko": p.korean or p.display_name,
        "form": p.form,
        "type1": p.type1,
        "type2": p.type2 or "",
        "stats": {"hp": p.hp, "atk": p.atk, "def": p.def_,
                  "spa": p.spa, "spd": p.spd, "spe": p.spe},
    }


def s_overtake(m: OvertakeMatrix) -> dict:
    return {
        "pokemon": i18n.disp(m.pokemon),
        "opponent": i18n.disp(m.opponent),
        "base": m.pokemon.spe,
        "row_labels": m.row_labels,
        "col_labels": [c.replace("\n", " ") for c in m.col_labels],
        "cells": [[{"ev": c.required_ev, "speed": c.result_speed} for c in row]
                  for row in m.cells],
    }


def s_speed(comp: SpeedComparison) -> dict:
    return {
        "mode": "speed",
        "level": comp.level,
        "a": s_pokemon(comp.pokemon_a),
        "b": s_pokemon(comp.pokemon_b),
        "rows": [{
            "label": r.scenario.label,
            "nature": r.scenario.nature_label,
            "ev": r.scenario.ev,
            "scarf": r.scenario.scarf,
            "speed_a": r.speed_a,
            "speed_b": r.speed_b,
            "faster": r.faster,
        } for r in comp.rows],
        "overtake_a": s_overtake(comp.overtake_a),
        "overtake_b": s_overtake(comp.overtake_b),
    }


def s_matrix(m: DamageMatrix) -> dict:
    hps = m.defender_hps
    cells = []
    for row in m.cells:
        out_row = []
        for d_idx, dr in enumerate(row):
            ko = ko_result(dr.min_dmg, dr.max_dmg, hps[d_idx])
            out_row.append({
                "min": dr.min_dmg, "max": dr.max_dmg,
                "min_pct": dr.min_pct, "max_pct": dr.max_pct,
                "crit_max": dr.crit_max, "crit_max_pct": dr.crit_max_pct,
                "ko": ko.label,
                "guaranteed_hits": ko.guaranteed_hits,
            })
        cells.append(out_row)
    return {
        "attacker": s_pokemon(m.attacker),
        "defender": s_pokemon(m.defender),
        "level": m.level,
        "stab": m.stab,
        "effectiveness": m.effectiveness,
        "move": {"name": m.move.name, "name_ko": m.move.name_ko,
                 "type": m.move.type_, "category": m.move.category,
                 "power": m.move.power, "hits": m.move.hits,
                 "hits_label": m.move.hits_label},
        "attacker_scenarios": [a.label for a in m.attacker_scenarios],
        "defender_scenarios": [d.label for d in m.defender_scenarios],
        "defender_hps": hps,
        "cells": cells,
    }


def s_direction(d: DirectionResult) -> dict:
    if d.choice is None or d.matrix is None:
        return {"has_move": False}
    c = d.choice
    rep = d.rep_range
    return {
        "has_move": True,
        "attacker": i18n.disp(d.attacker),
        "defender": i18n.disp(d.defender),
        "move": {"name": c.move.name, "name_ko": c.move.name_ko,
                 "type": c.move.type_, "category": c.move.category,
                 "power": c.move.power, "hits_label": c.move.hits_label},
        "stab": c.stab,
        "effectiveness": c.effectiveness,
        "immune_ability": c.immune_ability,
        "considered": c.considered,
        "matrix": s_matrix(d.matrix),
        "rep": None if rep is None else {
            "min": rep.min_dmg, "max": rep.max_dmg,
            "min_pct": rep.min_pct, "max_pct": rep.max_pct,
            "ko": d.rep_ko.label if d.rep_ko else "",
        },
    }


def s_faceoff(r: FaceoffResult) -> dict:
    return {
        "mode": "faceoff",
        "level": r.level,
        "a": s_pokemon(r.pokemon_a),
        "b": s_pokemon(r.pokemon_b),
        "speed_a": r.speed_a,
        "speed_b": r.speed_b,
        "first": r.first,
        "winner": r.winner,
        "verdict": r.verdict,
        "abilities_a": r.abilities_a,
        "abilities_b": r.abilities_b,
        "assumptions": r.assumptions,
        "a_to_b": s_direction(r.a_to_b),
        "b_to_a": s_direction(r.b_to_a),
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
def _resolve(name: str) -> Pokemon | None:
    match, _ = DB.find(name or "")
    return match


@app.get("/")
def index():
    return render_template("index.html", types=ALL_TYPES,
                           level=app.config.get("DEFAULT_LEVEL", 50))


@app.get("/api/search")
def api_search():
    _set_lang()
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"results": []})
    match, candidates = DB.find(q)
    seen = set()
    results = []
    if match:
        results.append({**s_pokemon(match), "score": 100})
        seen.add(match.display_name)
    for p, score in candidates[:8]:
        if p.display_name in seen:
            continue
        seen.add(p.display_name)
        results.append({**s_pokemon(p), "score": round(score)})
    return jsonify({"results": results[:8]})


@app.post("/api/speed")
def api_speed():
    _set_lang()
    data = request.get_json(force=True)
    a, b = _resolve(data.get("a")), _resolve(data.get("b"))
    if not a or not b:
        return jsonify({"error": "not_found",
                        "missing": [n for n, p in (("a", a), ("b", b)) if not p]}), 400
    return jsonify(s_speed(compare(a, b, level=int(data.get("level", 50)))))


@app.post("/api/damage")
def api_damage():
    _set_lang()
    data = request.get_json(force=True)
    a, b = _resolve(data.get("attacker")), _resolve(data.get("defender"))
    if not a or not b:
        return jsonify({"error": "not_found",
                        "missing": [n for n, p in (("attacker", a), ("defender", b)) if not p]}), 400
    mv = data.get("move", {})
    move_type = (mv.get("type") or "Normal").title()
    if move_type not in ALL_TYPES:
        move_type = "Normal"
    hits = max(1, min(10, int(mv.get("hits", 1) or 1)))
    hits_label = i18n.t("hits_fixed", n=hits) if hits > 1 else ""
    move = Move(
        power=max(1, min(999, int(mv.get("power", 80) or 80))),
        type_=move_type,
        category=mv.get("category", "Physical") if mv.get("category") in ("Physical", "Special") else "Physical",
        name=mv.get("name", "") or "",
        hits=hits,
        hits_label=hits_label,
    )
    matrix = generate_damage_matrix(a, b, move, level=int(data.get("level", 50)))
    out = s_matrix(matrix)
    out["mode"] = "damage"
    return jsonify(out)


@app.post("/api/faceoff")
def api_faceoff():
    _set_lang()
    data = request.get_json(force=True)
    a, b = _resolve(data.get("a")), _resolve(data.get("b"))
    if not a or not b:
        return jsonify({"error": "not_found",
                        "missing": [n for n, p in (("a", a), ("b", b)) if not p]}), 400
    try:
        result = simulate(a, b, level=int(data.get("level", 50)))
    except Exception as exc:  # PokeAPI/network failure
        return jsonify({"error": "faceoff_failed", "detail": str(exc)}), 502
    return jsonify(s_faceoff(result))


def main() -> None:
    parser = argparse.ArgumentParser(description="Pokemon Calculator GUI server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--level", type=int, default=50, help="Default level (UI can override)")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
    app.config["DEFAULT_LEVEL"] = args.level
    print(f"  PokeCalc GUI → http://{args.host}:{args.port}  ({len(DB.pokemon_list)} Pokemon)")
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()

/* ============================================================
   POKÉCALC front-end controller
   - live fuzzy search (debounced) against /api/search
   - mode switching (speed / damage / faceoff)
   - calls the Flask API that wraps the TUI engine, renders results
   ============================================================ */
"use strict";

const T = {
  en: {
    tagline: "// competitive battle terminal", lv: "LV",
    mode_speed: "SPEED", mode_damage: "DAMAGE", mode_faceoff: "FACE-OFF",
    slot_a: "FIGHTER A", slot_b: "FIGHTER B", calc: "CALCULATE", move_cfg: "MOVE CONFIG",
    idle: "SELECT TWO FIGHTERS", idle_sub: "choose a mode · pick A & B · hit calculate",
    foot: "reuses the TUI engine · Gen VI–IX cartridge damage order",
    speed_h: "SPEED COMPARISON", scenario: "Scenario", faster: "Faster",
    overtake_h: "OUTSPEED CONDITIONS", damage_h: "DAMAGE MATRIX", matchup_h: "MATCHUP",
    faceoff_h: "FACE-OFF", verdict_h: "VERDICT", assume_h: "ASSUMPTIONS",
    first: "first strike", spe: "Speed", crit: "+Crit", base: "base", power: "POW",
    not_found: "Pokémon not found:", loading: "CRUNCHING…",
    faceoff_fail: "Face-off failed — could not reach PokéAPI.",
    no_move: "No usable damaging move (data missing or status-only).",
    why: "why", considered: "damaging moves ranked", hp: "HP",
    adv: "WINS", draw: "DRAW", no_dmg: "no damage", vs: "vs",
  },
  ko: {
    tagline: "// 경쟁 배틀 터미널", lv: "레벨",
    mode_speed: "스피드", mode_damage: "데미지", mode_faceoff: "대면",
    slot_a: "파이터 A", slot_b: "파이터 B", calc: "계산", move_cfg: "기술 설정",
    idle: "두 포켓몬을 선택", idle_sub: "모드 선택 · A·B 입력 · 계산",
    foot: "TUI 엔진 재사용 · 6~9세대 카트리지 데미지 순서",
    speed_h: "스피드 비교", scenario: "시나리오", faster: "선행",
    overtake_h: "추월 조건", damage_h: "데미지 매트릭스", matchup_h: "대결 정보",
    faceoff_h: "대면 시뮬레이션", verdict_h: "판정", assume_h: "적용 가정",
    first: "선공", spe: "스피드", crit: "+급소", base: "종족", power: "위력",
    not_found: "포켓몬을 찾지 못함:", loading: "계산 중…",
    faceoff_fail: "대면 실패 — PokéAPI에 연결하지 못했습니다.",
    no_move: "사용 가능한 공격기 없음 (데이터 누락/변화기만).",
    why: "근거", considered: "개 공격기 평가", hp: "HP",
    adv: "우세", draw: "무승부", no_dmg: "데미지 없음", vs: "vs",
  },
};

const state = {
  lang: "ko",
  mode: "speed",
  picked: { a: null, b: null }, // chosen display names (resolved server-side)
};

const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const tr = (k) => (T[state.lang][k] ?? T.en[k] ?? k);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function typeBadge(t) {
  if (!t) return "";
  return `<span class="badge t-${esc(t)}">${esc(t)}</span>`;
}

function effClass(e) {
  if (e === 0) return "x0";
  if (e < 1) return "lo";
  if (e > 1) return "hi";
  return "n";
}
function effLabel(e) {
  const m = { 0: "0×", 0.25: "¼×", 0.5: "½×", 1: "1×", 2: "2×", 4: "4×" };
  return m[e] ?? `${e}×`;
}

/* ---------------- static chrome i18n ---------------- */
function applyLang() {
  $$("[data-i18n]").forEach((el) => { el.textContent = tr(el.dataset.i18n); });
  document.documentElement.lang = state.lang;
}

/* ---------------- search / autocomplete ---------------- */
function debounce(fn, ms) {
  let h;
  return (...a) => { clearTimeout(h); h = setTimeout(() => fn(...a), ms); };
}

async function runSearch(side, q) {
  const list = $(`[data-suggest="${side}"]`);
  if (!q.trim()) { list.classList.remove("open"); list.innerHTML = ""; return; }
  try {
    const r = await fetch(`/api/search?q=${encodeURIComponent(q)}&lang=${state.lang}`);
    const { results } = await r.json();
    if (!results.length) { list.classList.remove("open"); return; }
    list.innerHTML = results.map((p) => `
      <li data-name="${esc(p.en)}">
        <span class="s-name">${esc(p.name)}</span>
        <span class="s-types">${typeBadge(p.type1)}${typeBadge(p.type2)}</span>
        <span class="s-score">${p.score}</span>
      </li>`).join("");
    list.classList.add("open");
    $$("li", list).forEach((li) =>
      li.addEventListener("click", () => choose(side, li.dataset.name)));
  } catch (e) { /* ignore transient */ }
}

function choose(side, enName) {
  state.picked[side] = enName;
  const input = $(`.poke-input[data-for="${side}"]`);
  input.value = enName;
  $(`[data-suggest="${side}"]`).classList.remove("open");
  fetchCard(side, enName);
}

async function fetchCard(side, name) {
  const r = await fetch(`/api/search?q=${encodeURIComponent(name)}&lang=${state.lang}`);
  const { results } = await r.json();
  if (results.length) renderCard(side, results[0]);
}

function renderCard(side, p) {
  const mount = $(`[data-card="${side}"]`);
  const max = 200;
  const stat = (k, label, v, cls = "") => `
    <div class="stat ${cls}"><span class="k">${label}</span>
      <span class="bar"><i style="width:${Math.min(100, (v / max) * 100)}%"></i></span>
      <span class="v">${v}</span></div>`;
  const s = p.stats;
  mount.innerHTML = `
    <div class="fcard">
      <div class="fname">${esc(p.name)}</div>
      <div class="fdex">#${String(p.ndex).padStart(4, "0")}</div>
      <div class="ftypes">${typeBadge(p.type1)}${typeBadge(p.type2)}</div>
      <div class="statline">
        ${stat("hp", "HP", s.hp)}${stat("atk", "ATK", s.atk)}${stat("def", "DEF", s.def)}
        ${stat("spa", "SPA", s.spa)}${stat("spd", "SPD", s.spd)}${stat("spe", "SPE", s.spe, "spe")}
      </div>
    </div>`;
}

/* ---------------- mode + lang switches ---------------- */
function setMode(mode) {
  state.mode = mode;
  $$(".mode-btn").forEach((b) => b.classList.toggle("active", b.dataset.mode === mode));
  $("#move-panel").classList.toggle("show", mode === "damage");
}

function setLang(lang) {
  state.lang = lang;
  $$(".lang-btn").forEach((b) => b.classList.toggle("active", b.dataset.lang === lang));
  applyLang();
  // refresh both cards in the new language if already picked
  ["a", "b"].forEach((s) => { if (state.picked[s]) fetchCard(s, state.picked[s]); });
}

/* ---------------- fire ---------------- */
async function fire() {
  const out = $("#readout");
  const level = Math.max(1, Math.min(100, parseInt($("#level").value) || 50));
  const a = state.picked.a || $('.poke-input[data-for="a"]').value;
  const b = state.picked.b || $('.poke-input[data-for="b"]').value;
  if (!a || !b) { flashEmpty(); return; }

  const btn = $("#fire");
  btn.classList.add("loading");
  out.innerHTML = `<div class="idle-hint"><p class="idle-big">${tr("loading")}</p></div>`;

  try {
    let res;
    if (state.mode === "speed") {
      res = await post("/api/speed", { a, b, level });
      if (res.error) return showNotFound(res);
      renderSpeed(res);
    } else if (state.mode === "damage") {
      const move = {
        name: $("#mv-name").value, power: $("#mv-power").value,
        hits: $("#mv-hits").value, type: $("#mv-type").value,
        category: $("#mv-cat .active").dataset.cat,
      };
      res = await post("/api/damage", { attacker: a, defender: b, move, level });
      if (res.error) return showNotFound(res);
      renderDamage(res);
    } else {
      res = await post("/api/faceoff", { a, b, level });
      if (res.error) {
        if (res.error === "not_found") return showNotFound(res);
        return showError(tr("faceoff_fail"));
      }
      renderFaceoff(res);
    }
  } catch (e) {
    showError(String(e));
  } finally {
    btn.classList.remove("loading");
  }
}

async function post(url, body) {
  const r = await fetch(url, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...body, lang: state.lang }),
  });
  return r.json();
}

function flashEmpty() {
  ["a", "b"].forEach((s) => {
    if (!(state.picked[s] || $(`.poke-input[data-for="${s}"]`).value)) {
      const inp = $(`.poke-input[data-for="${s}"]`);
      inp.style.borderColor = "var(--red)";
      setTimeout(() => (inp.style.borderColor = ""), 900);
    }
  });
}

function showError(msg) { $("#readout").innerHTML = `<div class="err">⚠ ${esc(msg)}</div>`; }
function showNotFound(res) {
  showError(`${tr("not_found")} ${(res.missing || []).join(", ")}`);
}

/* ---------------- renderers ---------------- */
function pName(p) { return esc(p.name); }

function renderSpeed(d) {
  const rows = d.rows.map((r) => `
    <tr>
      <td class="rowlabel">${esc(r.label)}<span class="sub">${esc(r.nature)} · ${r.ev}EV${r.scarf ? " · Scarf" : ""}</span></td>
      <td class="${r.faster === "A" ? "fast-A" : ""}">${r.speed_a}</td>
      <td class="${r.faster === "B" ? "fast-B" : ""}">${r.speed_b}</td>
      <td class="fast-${r.faster}">${r.faster === "A" ? "◄ " + pName(d.a) : r.faster === "B" ? pName(d.b) + " ►" : "TIE"}</td>
    </tr>`).join("");

  const overtake = (m, accent) => `
    <div class="panel">
      <div class="panel-h">${tr("overtake_h")} · ${esc(m.pokemon)} → ${esc(m.opponent)}</div>
      <div class="tbl-wrap"><table class="tbl">
        <tr><th>${esc(m.pokemon)} (${tr("base")} ${m.base})</th>${m.col_labels.map((c) => `<th>vs ${esc(c)}</th>`).join("")}</tr>
        ${m.cells.map((row, i) => `<tr><td class="rowlabel">${esc(m.row_labels[i])}</td>${row.map((c) =>
          c.ev === null ? `<td class="ev-x">✕</td>` : `<td class="ev-cell">${c.ev}EV<span class="sub">→ ${c.speed}</span></td>`).join("")}</tr>`).join("")}
      </table></div>
    </div>`;

  $("#readout").innerHTML = `
    <div class="stagger">
      <div class="panel">
        <div class="panel-h">${tr("speed_h")} · LV${d.level}</div>
        <div class="tbl-wrap"><table class="tbl">
          <tr><th>${tr("scenario")}</th><th>${pName(d.a)}<span class="sub">${tr("base")} ${d.a.stats.spe}</span></th>
              <th>${pName(d.b)}<span class="sub">${tr("base")} ${d.b.stats.spe}</span></th><th>${tr("faster")}</th></tr>
          ${rows}
        </table></div>
      </div>
      ${overtake(d.overtake_a)}
      ${overtake(d.overtake_b)}
    </div>`;
}

function damageTable(m) {
  const dmgClass = (pct) => pct >= 100 ? "dmg-hi" : pct >= 50 ? "dmg-mid" : "dmg-lo";
  const head = `<tr><th>${tr("damage_h")}<span class="sub">↓ATK / DEF→</span></th>${
    m.defender_scenarios.map((d) => `<th>${esc(d)}<span class="sub">${tr("hp")} ${m.defender_hps[0]}</span></th>`).join("")}</tr>`;
  const body = m.cells.map((row, i) => `<tr>
    <td class="rowlabel">${esc(m.attacker_scenarios[i])}</td>
    ${row.map((c) => `<td>
      <span class="${dmgClass(c.max_pct)}">${c.min}–${c.max}</span>
      <span class="sub">${c.min_pct}%–${c.max_pct}%</span>
      <span class="ko-tag ${c.guaranteed_hits === null ? "weak" : ""}">${esc(c.ko)}</span>
    </td>`).join("")}</tr>`).join("");
  const crit = `<tr><td class="rowlabel">252 +ATK ${tr("crit")}</td>${
    m.cells[m.cells.length - 1].map((c) => `<td><span class="dmg-mid">≤${c.crit_max}</span><span class="sub">≤${c.crit_max_pct}%</span></td>`).join("")}</tr>`;
  return `<div class="tbl-wrap"><table class="tbl">${head}${body}${crit}</table></div>`;
}

function moveChip(mv, stab, eff) {
  const nm = mv.name ? esc(mv.name) + (mv.name_ko ? ` / ${esc(mv.name_ko)}` : "") : "—";
  const hits = mv.hits_label ? ` · ${esc(mv.hits_label)}` : "";
  return `<div class="move-chip">${typeBadge(mv.type)} <b>${nm}</b>
    <span>${esc(mv.category)} · ${tr("power")} ${mv.power}${hits}</span>
    ${stab ? `<span class="eff hi">STAB</span>` : ""}
    <span class="eff ${effClass(eff)}">${effLabel(eff)}</span></div>`;
}

function renderDamage(m) {
  $("#readout").innerHTML = `
    <div class="stagger">
      <div class="panel">
        <div class="panel-h">${tr("matchup_h")} · ${esc(m.attacker.name)} → ${esc(m.defender.name)}</div>
        ${moveChip(m.move, m.stab, m.effectiveness)}
        ${damageTable(m)}
      </div>
    </div>`;
}

function directionBlock(dir) {
  if (!dir.has_move) return `<div class="dir"><div class="warn bad">${tr("no_move")}</div></div>`;
  const warn = dir.immune_ability ? `<div class="warn bad">⚠ ability '${esc(dir.immune_ability)}'</div>` : "";
  const rep = dir.rep ? `<div class="rep">${dir.rep.min}–${dir.rep.max} (${dir.rep.min_pct}%–${dir.rep.max_pct}%) → <b>${esc(dir.rep.ko)}</b></div>` : "";
  return `
    <div class="dir">
      <div class="dir-head">${esc(dir.attacker)} <span class="arrow">→</span> ${esc(dir.defender)}</div>
      ${moveChip(dir.move, dir.stab, dir.effectiveness)}
      <div class="rationale">${tr("why")}: ${dir.considered} ${tr("considered")}</div>
      ${warn}
      ${damageTable(dir.matrix)}
      ${rep}
    </div>`;
}

function koOf(dir) { return dir.has_move && dir.rep ? dir.rep.ko : tr("no_dmg"); }

function verdictBlock(d) {
  const aName = esc(d.a.name), bName = esc(d.b.name);
  // headline: winner crown or draw
  let crown;
  if (d.winner === "Tie") {
    crown = `<span class="v-draw">${tr("draw")}</span>`;
  } else {
    const wName = d.winner === "A" ? aName : bName;
    crown = `<span class="v-trophy">🏆</span><span class="v-winner win-${d.winner}">${wName}</span><span class="v-adv">${tr("adv")}</span>`;
  }
  // who attacks first
  const firstName = d.first === "A" ? aName : d.first === "B" ? bName : tr("draw");
  // directional KO rows
  const row = (atk, def, ko, cls, isFirst) => `
    <div class="v-row">
      <span class="v-side ${cls}">${atk}</span>
      <span class="v-arrow">→</span>
      <span class="v-def">${def}</span>
      <span class="v-ko">${esc(ko)}</span>
      ${isFirst ? `<span class="v-first-chip">⚡ ${tr("first")}</span>` : ""}
    </div>`;

  return `
    <div class="verdict">
      <div class="v-head">${crown}</div>
      <div class="v-speed">⚡ ${tr("spe")} — <b class="win-A">${aName}</b> ${d.speed_a} ${tr("vs")} <b class="win-B">${bName}</b> ${d.speed_b}</div>
      <div class="v-rows">
        ${row(aName, bName, koOf(d.a_to_b), "win-A", d.first === "A")}
        ${row(bName, aName, koOf(d.b_to_a), "win-B", d.first === "B")}
      </div>
    </div>`;
}

function renderFaceoff(d) {
  $("#readout").innerHTML = `
    <div class="stagger">
      ${verdictBlock(d)}
      <div class="panel">
        <div class="panel-h">${tr("faceoff_h")} · LV${d.level}</div>
        ${directionBlock(d.a_to_b)}
        ${directionBlock(d.b_to_a)}
        <ul class="assume">${d.assumptions.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
      </div>
    </div>`;
}

/* ---------------- wire up ---------------- */
function init() {
  applyLang();
  $$(".mode-btn").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
  $$(".lang-btn").forEach((b) => b.addEventListener("click", () => setLang(b.dataset.lang)));
  $("#fire").addEventListener("click", fire);

  $$(".poke-input").forEach((inp) => {
    const side = inp.dataset.for;
    const deb = debounce((v) => runSearch(side, v), 160);
    inp.addEventListener("input", () => { state.picked[side] = null; deb(inp.value); });
    inp.addEventListener("keydown", (e) => {
      const list = $(`[data-suggest="${side}"]`);
      const items = $$("li", list);
      if (!items.length) { if (e.key === "Enter") fire(); return; }
      let idx = items.findIndex((li) => li.classList.contains("cursor"));
      if (e.key === "ArrowDown") { e.preventDefault(); idx = Math.min(items.length - 1, idx + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); idx = Math.max(0, idx - 1); }
      else if (e.key === "Enter") {
        e.preventDefault();
        if (idx >= 0) choose(side, items[idx].dataset.name);
        else if (items[0]) choose(side, items[0].dataset.name);
        return;
      } else if (e.key === "Escape") { list.classList.remove("open"); return; }
      else return;
      items.forEach((li) => li.classList.remove("cursor"));
      if (items[idx]) items[idx].classList.add("cursor");
    });
  });

  $$("#mv-cat button").forEach((b) => b.addEventListener("click", () => {
    $$("#mv-cat button").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
  }));

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-wrap")) $$(".suggest").forEach((s) => s.classList.remove("open"));
  });
}

document.addEventListener("DOMContentLoaded", init);

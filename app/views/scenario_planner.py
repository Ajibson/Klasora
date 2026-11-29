import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from components import common  # noqa: E402,F401
from components.common import current_level, gaps  # noqa: E402
from components.maps import choropleth  # noqa: E402
from components.ui import (assumption_chip, card, chip, compact, grid, icon, kpi, meter, modelled_chip,  # noqa: E402
                           money_m, num, page_header, quality_chip, ratio, verified_chip)

from klasora.config import PRESETS  # noqa: E402
from klasora.countries import country, country_params  # noqa: E402
from klasora.global_lens import enrolment_gap_children  # noqa: E402
from klasora.model.condition import same_money  # noqa: E402
from klasora.optimiser.scenarios import ScenarioInput, baseline_comparison, run_scenario  # noqa: E402

level = current_level()
C = country(level)
NG = C["code"] == "NG"
PARAMS = country_params(level)  # this country's norms and unit costs (millions of its currency)
CUR = C["currency"]
TAU = PARAMS["target_ltr"].value


def money(x):
    return money_m(x, CUR)
PRIORITIES = {
    "Reach most out-of-school children": {"quality_weight": 0.0, "equity_weight": 0.0},
    "Balanced: access + class size": {"quality_weight": 0.5, "equity_weight": 0.0},
    "Equity first (low-access areas)": {"quality_weight": 0.5, "equity_weight": 1.0},
    "Learning poverty first": {"quality_weight": 0.5, "equity_weight": 0.0, "learning_weight": 1.0},
    "Retention target (primary → JSS)": {"quality_weight": 0.5, "equity_weight": 0.0, "retention_weight": 1.5},
}
if not NG:  # learning and retention inputs are only loaded for Nigeria
    PRIORITIES = {k: v for k, v in PRIORITIES.items() if set(v) <= {"quality_weight", "equity_weight"}}
if st.session_state.get("sp_priority") not in PRIORITIES:
    st.session_state["sp_priority"] = "Balanced: access + class size"

def _assumption_value(key: str, v: float) -> str:
    if key.startswith("cost_"):
        return money(v)
    return f"{v:.0%}" if key == "uptake" else f"{v:.0f} years"


_KEYS = ["cost_classroom", "cost_teacher_year", "horizon_years", "cost_redeploy"] + (["cost_repair"] if NG else []) \
    + ["uptake"]
COST_TIP = (f"No official unit costs exist for {C['short']}, so these are labelled assumptions. Change them under "
            "'Assumptions (editable)'.\n\n" + "\n".join(
                f"• {PARAMS[k].label}: {_assumption_value(k, PARAMS[k].value)}"
                + ((f" (tested {PARAMS[k].low:.0f}–{PARAMS[k].high:.0f} years)" if k == "horizon_years" else
                    f" (tested {_assumption_value(k, PARAMS[k].low)}–{_assumption_value(k, PARAMS[k].high)})")
                   if PARAMS[k].low is not None and PARAMS[k].high is not None else "")
                for k in _KEYS)
            + "\n\nPupil, teacher and classroom figures are published data; only the prices are assumed.")
chips = [chip(C["short"], "gold", "flag"), assumption_chip("Costs are assumptions · editable", COST_TIP)] + ([modelled_chip("LGA view: modelled data")] if level == "lga" else []) + \
    ([chip("Junior secondary", "gold", "stairs")] if level == "jss" else [])
page_header("Scenario Planner", chips,
            "Set the budget and limits. Klasora's optimiser decides where new teachers and classrooms go, and where "
            "surplus teachers can move, to reach the most children per " + ("naira." if NG else "shilling."))

# --- Preset handling ---------------------------------------------------------------------------------------------
DEFAULTS = dict(sp_budget=500.0, sp_teachers=50_000, sp_classrooms=13_000, sp_commit=False, sp_redeploy=False,
                sp_repair=0.0)
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


def apply_preset(key: str) -> None:
    p = PRESETS[key]
    cost_bn = PARAMS["cost_classroom"].value * (p.max_classrooms or 0) / 1_000
    budget = float(math.ceil(cost_bn / 10) * 10 + 10) if p.max_new_teachers == 0 else 500.0  # on the slider's ₦10bn grid
    if p.budget_ngn_million:
        budget = p.budget_ngn_million / 1_000
    st.session_state.update(sp_classrooms=p.max_classrooms, sp_teachers=p.max_new_teachers,
                            sp_commit=p.commit_classrooms, sp_budget=budget,
                            sp_repair=p.repair_budget_ngn_million / 1_000)
    if key == "retention_target":
        st.session_state["sp_priority"] = "Retention target (primary → JSS)"


def to_retention_target():
    st.session_state["level"] = "jss"
    st.session_state["planner_preset"] = "retention_target"


if pre := st.session_state.pop("planner_preset", None):
    apply_preset(pre)
if pr := st.session_state.pop("planner_priority", None):  # e.g. from Learning Quality
    st.session_state["sp_priority"] = pr

controls, main = st.columns([1, 2.2], gap="large")
with controls:
    with st.container(border=True):
        st.markdown("#### Scenario controls")
        if NG and st.button("Hope-Edu: 13,000 classrooms", width="stretch", icon=":material/apartment:"):
            apply_preset("hope_edu_classrooms_only")
            st.rerun()
        if NG:
            st.button("Retention target: JSS seats", width="stretch", icon=":material/stairs:",
                  on_click=to_retention_target, help="Switches to junior secondary data and weights seats toward "
                                                      "states where children are lost after primary.")
        if NG and st.button("Hope-Edu + teachers to staff them", width="stretch", icon=":material/group_add:"):
            apply_preset("hope_edu_staffed")
            st.rerun()
        if NG and st.button("Repair before build", width="stretch", icon=":material/construction:",
                     help="Reserve ₦100B to repair classrooms in bad condition, then plan Hope-Edu staffed."):
            apply_preset("repair_before_build")
            st.rerun()
        st.slider("Budget ceiling", 10.0, 1_500.0, step=10.0, key="sp_budget", format=f"{CUR}%.0fB")
        st.slider("Max new teachers", 0, 200_000, step=1_000, key="sp_teachers", format="%d")
        st.slider("Max new classrooms", 0, 30_000, step=500, key="sp_classrooms", format="%d")
        st.toggle("Build all of these classrooms (fixed commitment)", key="sp_commit")
        st.toggle(f"Redeploy surplus teachers within {C['units']}", key="sp_redeploy", disabled=level != "lga",
                  help="Teachers are employed by states, so moves stay within a state. Needs the LGA view.")
        if NG:
            st.slider("Of which: repair classrooms in bad condition", 0.0, 600.0, step=10.0, key="sp_repair",
                  format="₦%.0fB", help="Reserved for repairs (UBEC 2022: 48% of public primary classrooms are in bad "
                                         "condition). Repairs make pupils already in those rooms safer; they add no "
                                         "new places. The rest of the budget goes to teachers and new classrooms.")
        st.session_state.setdefault("sp_priority", "Balanced: access + class size")
        priority = st.radio("Optimiser priority", list(PRIORITIES), key="sp_priority")
        with st.expander("Assumptions (editable)"):
            uptake = st.slider("Enrolment uptake per place", 0.3, 1.0, PARAMS["uptake"].value, 0.05)
            cost_c = st.number_input(f"Cost per classroom ({CUR} million)", 0.5, 100.0, PARAMS["cost_classroom"].value,
                                     key=f"sp_cc_{C['code']}")
            cost_t = st.number_input(f"Annual cost per teacher ({CUR} million)", 0.3, 30.0,
                                     PARAMS["cost_teacher_year"].value, key=f"sp_ct_{C['code']}")
            horizon = st.slider("Years of salary counted", 1, 5, int(PARAMS["horizon_years"].value))
            cost_r = st.number_input(f"Cost to repair a classroom ({CUR} million)", 0.5, 40.0, PARAMS["cost_repair"].value,
                                     key=f"sp_cr_{C['code']}")
            st.caption("Defaults are labelled assumptions; no official unit cost was obtainable. See Impact & Method.")

overrides = {**PRIORITIES[priority], "uptake": uptake, "cost_classroom": cost_c, "cost_teacher_year": cost_t,
             "horizon_years": horizon, "cost_repair": cost_r}
overrides = {k: v for k, v in overrides.items() if v != PARAMS[k].value}
inp = ScenarioInput(level=level, budget_ngn_million=st.session_state.sp_budget * 1_000,
                    max_classrooms=int(st.session_state.sp_classrooms),
                    max_new_teachers=int(st.session_state.sp_teachers),
                    commit_classrooms=bool(st.session_state.sp_commit),
                    redeploy=bool(st.session_state.sp_redeploy) and level == "lga", overrides=overrides,
                    repair_budget_ngn_million=(min(st.session_state.sp_repair, st.session_state.sp_budget) * 1_000
                                               if NG else 0.0))
if NG and st.session_state.sp_repair > st.session_state.sp_budget:
    controls.warning("The repair budget is larger than the total budget; it has been capped at the total.")
try:
    res = run_scenario(inp)
except (ValueError, RuntimeError) as e:
    main.error(str(e))
    st.stop()
m, a = res.metrics, res.allocation
cmp = baseline_comparison(res).set_index("strategy")
floor = cmp.loc["No new resources (existing spare capacity only)", "places_created"]
greedy = cmp.loc["Greedy: biggest need first", "places_created"]

with main:
    head_l, head_r = st.columns([3, 1])
    head_l.markdown("#### Resource allocation map")
    view = head_r.segmented_control("View", ["Before", "After"], default="After", label_visibility="collapsed",
                                    key="sp_view") or "After"
    d = a.assign(ltr_show=(a["ltr_before"] if view == "Before" else a["ltr_after"]).clip(upper=150),
                 add=a["new_teachers"].map(num) + " teachers · " + a["new_classrooms"].map(num) + " classrooms"
                 + a["repaired_classrooms"].map(lambda x: f" · {num(x)} repaired" if x > 0 else ""),
                 placed=a["places"].map(num))
    st.plotly_chart(choropleth(d, "ltr_show", level, f"Learners per teacher ({view.lower()})", fmt=".1f",
                               height=430, zmin=20, zmax=110,
                               marks=[(PARAMS["target_ltr"].value, f"{PARAMS['target_ltr'].value:.0f} norm")],
                               hover_cols={"add": "Klasora adds", "placed": "Places for OOS children"}),
                    width="stretch", config={"displayModeBar": False})
    recv = a[(a["new_classrooms"] > 0) | (a["new_teachers"] > 0) | (a["net_redeployed"] > 0)
             | (a["repaired_classrooms"] > 0)]
    with st.expander("Why this allocation?", icon=":material/help_outline:"):
        top_c = recv.nlargest(4, "new_classrooms")
        top_t = recv.nlargest(3, "new_teachers")
        share_c = top_c["new_classrooms"].sum() / max(m["new_classrooms"], 1)
        st.markdown(
            f"- Under **{priority.lower()}**, {share_c:.0%} of new classrooms go to "
            f"**{', '.join(top_c['unit_name'])}**: places where teachers are available to staff them.\n"
            + (f"- New teachers go mainly to **{', '.join(top_t['unit_name'])}**, the most crowded units.\n"
               if m["new_teachers"] > 0 else "")
            + f"- Existing spare classrooms and teachers could absorb **{num(floor)}** children with no spending; "
              f"Klasora adds **{num(m['places_created'] - floor)}** places on top. Building where the need looks "
              f"biggest would add **{num(greedy - floor)}**.\n"
            + "".join(f"- {n}\n" for n in res.notes))

    st.markdown("#### Projected impact " + " ".join([verified_chip("Optimal solution") if res.solver_status ==
                                                     "optimal" else chip(res.solver_status)]), unsafe_allow_html=True)
    ee = m["expected_enrolment"]
    # What changed since the previous distinct scenario (same data level). Re-runs that don't change the inputs
    # (e.g. the Before/After map toggle) keep comparing against the same previous scenario.
    snap = {"id": res.scenario_id, "level": level, "places": m["places_created"], "ltr": m["ltr_after"],
            "cost": m["cost_total"]}
    last = st.session_state.get("sp_last")
    if last and last["level"] != level:
        st.session_state.pop("sp_prev", None)
    elif last and last["id"] != snap["id"]:
        st.session_state["sp_prev"] = last
    st.session_state["sp_last"] = snap
    prev = st.session_state.get("sp_prev")
    budget_m = st.session_state.sp_budget * 1_000
    spent_new = m["cost_total"] - m["cost_repair"]
    diff = ""
    if prev:
        dp, dc = snap["places"] - prev["places"], snap["cost"] - prev["cost"]
        dl = snap["ltr"] - prev["ltr"]
        diff = (f'<div class="k-diff" style="margin-bottom:10px">{icon("history")}<span>Since your last change:</span>'
                f'<span>places <b class="{"k-delta-up" if dp >= 0 else "k-delta-down"}">{dp:+,.0f}</b></span>'
                f'<span>learners per teacher <b>{prev["ltr"]:.1f}</b> → '
                f'<b class="{"k-delta-up" if dl <= 0 else "k-delta-down"}">{snap["ltr"]:.1f}</b></span>'
                f'<span>total cost <b>{"+" if dc >= 0 else "−"}{money(abs(dc))}</b></span></div>')
    st.html(f"""{diff}<div class="k-card" style="padding:14px 18px;margin-bottom:14px">
<div class="k-diff" style="justify-content:space-between"><span>Budget used</span>
<span><b data-k-key="sp_spent" style="color:var(--k-ink)">{money(m['cost_total'])}</b> of {money(budget_m)} ceiling</span></div>
<div style="margin-top:8px">{meter("sp_budget", [(m['cost_repair'] / budget_m, "b"), (spent_new / budget_m, "a")])}</div>
<div class="k-legend"><span><i style="background:var(--k-gold)"></i>New teachers and classrooms {money(spent_new)}</span>
{f'<span><i style="background:var(--k-teal)"></i>Repairs {money(m["cost_repair"])}</span>' if m["cost_repair"] > 0 else ""}
</div></div>""")
    grid([
        kpi("Places for out-of-school children", num(m["places_created"]), "school", glow=True,
            note=f"Expected enrolment {compact(ee['low'])}–{compact(ee['high'])} (uptake {PARAMS['uptake'].low}–"
                 f"{PARAMS['uptake'].high})"),
        kpi("Learners per teacher", f"{m['ltr_before']:.1f} → {m['ltr_after']:.1f}", "groups", small=True,
            note=f"{num(m['learners_to_target'])} existing learners brought to {TAU:.0f}:1"),
        kpi("Cost per place above floor", money((m["cost_total"] - m["cost_repair"]) / (m["places_created"] - floor))
            if m["places_created"] > floor else "–", "payments", small=True,
            note=f"Total {money(m['cost_total'])} · {num(m['new_teachers'])} teachers · "
                 f"{num(m['new_classrooms'])} classrooms"),
        kpi("Idle capacity put to use", num(m["teachers_redeployed"]) if level == "lga" else num(m["idle_seats_used"]),
            "recycling", small=True,
            note=("teachers redeployed" if level == "lga" else "idle classroom seats used")
                 + f" · waste avoided {money(m['waste_avoided'])}"),
    ], cols=2)

    if m["classrooms_repaired"] > 0:
        sm = same_money(m["cost_repair"], level, cost_c, cost_r, PARAMS["target_lcr"].value)
        st.markdown("#### Repair before build " + chip("Assumed unit costs", "syn", "tune"), unsafe_allow_html=True)
        grid([
            kpi("Classrooms repaired", num(m["classrooms_repaired"]), "construction", small=True,
                note=f"{money(m['cost_repair'])} at {money(cost_r)} each"),
            kpi("Pupils moved into safe classrooms", compact(m["learners_made_safe"]), "health_and_safety",
                small=True, glow=True, note="pupils already enrolled; no new places"),
            kpi("Replacement cost avoided", money(m["replacement_cost_avoided"]), "savings", small=True,
                note=f"vs rebuilding at {money(cost_c)} once they fail"),
        ], cols=3)
        st.html(f"""<div class="k-card"><div class="k-eyebrow">{icon('balance')} Same money, two choices</div>
<p style="margin:8px 0 0 0">{money(m['cost_repair'])} repairs <b class="k-mono">{num(m['classrooms_repaired'])}</b>
classrooms in bad condition. Sent first to the most crowded rooms, that moves about
<b class="k-mono">{compact(m['learners_made_safe'])}</b> pupils who are already in school into safe rooms (at the
national average of {sm['pupils_per_bad_room']:.0f} pupils per room it would be {compact(sm['pupils_made_safer'])}).
The same money builds <b class="k-mono">{num(sm['new_classrooms'])}</b> new classrooms:
<b class="k-mono">{compact(sm['new_seats'])}</b> new seats at the 35-pupil norm, which also need teachers. Repair is
about {sm['ratio']:.1f}× cheaper per classroom and protects buildings already paid for; new building is what adds
places. Klasora does both: repairs from the reserved budget, places from the rest.</p>
<p class="k-note" style="margin:6px 0 0 0">Pupil counts assume pupils are spread evenly across a unit's classrooms.
Unit costs are assumptions (no official figures).{' LGA condition counts are modelled.' if level == 'lga' else ''}</p>
</div>""")

    if level != "jss":  # the provided benchmark is primary net enrolment
        eg = enrolment_gap_children(gaps(C["primary_level"])["primary_age_pop"].sum(), country=C["benchmark_entity"])
    if level != "jss" and eg["children"] <= 0:
        st.html(f"""<div class="k-card" style="margin-top:12px"><div class="k-eyebrow">{icon('public')} Global
benchmark · provided track data</div><p style="color:var(--k-muted);margin:8px 0 0 0">{C['short']}'s primary net
enrolment ({eg['value']:.0f}% in {eg['year']}) is at or above the Sub-Saharan median ({eg['peer_median']:.0f}%).</p>
</div>""")
    elif level != "jss":
        st.html(f"""<div class="k-card" style="margin-top:12px"><div class="k-eyebrow">{icon('public')} Global
benchmark · provided track data</div><p style="color:var(--k-muted);margin:8px 0 6px 0">Reaching the Sub-Saharan median
for primary net enrolment ({eg['peer_median']:.0f}%, against {C['short']}'s {eg['value']:.0f}% in {eg['year']}) would mean
about <b class="k-mono" style="color:var(--k-ink)">{compact(eg['children'])}</b> more children in school. This
scenario's <b class="k-mono" style="color:var(--k-ink)">{num(m['places_created'])}</b> places would cover
<b class="k-mono" style="color:var(--k-gold)">{m['places_created'] / eg['children']:.0%}</b> of that gap.</p>
<p class="k-note" style="margin:0">Illustrative: applies {C['short']}'s {eg['year']} enrolment gap (provided dataset
gender_edu_gap) to the 2022 primary-age population. {quality_chip(eg['quality'], eg['year'])}</p></div>""")

    if st.button("Save to compare", icon=":material/bookmark_add:"):
        saved = st.session_state.setdefault("saved_scenarios", [])
        if res.scenario_id not in [x["id"] for x in saved]:
            saved.append({"id": res.scenario_id, "name": f"{len(saved) + 1}. {priority.split(':')[0].split(' (')[0]}",
                          "budget": m["cost_total"], "places": m["places_created"], "ltr": m["ltr_after"],
                          "lt": m["learners_to_target"], "teachers": m["new_teachers"],
                          "classrooms": m["new_classrooms"], "level": level})
            st.session_state["saved_scenarios"] = saved[-3:]

# --- Compare saved scenarios ------------------------------------------------------------------------------------
st.markdown("#### Compare scenarios (up to 3)")
saved = st.session_state.get("saved_scenarios", [])
cols = st.columns(3)
for i in range(3):
    with cols[i]:
        if i < len(saved):
            sv = saved[i]
            base = saved[0]
            delta = "" if i == 0 else f' <span class="k-delta-up">({sv["places"] - base["places"]:+,.0f})</span>'
            card(f"""<div class="k-eyebrow">{sv['name']} · {sv['level']}</div>
<div class="k-mono" style="font-size:15px;color:var(--k-muted);margin:4px 0 10px 0">{money(sv['budget'])} ·
{num(sv['teachers'])} teachers · {num(sv['classrooms'])} classrooms</div>
<div style="display:flex;justify-content:space-between"><span>Places</span><span class="k-mono">{num(sv['places'])}{delta}</span></div>
<div style="display:flex;justify-content:space-between"><span>Learners to target</span><span class="k-mono">{num(sv['lt'])}</span></div>
<div style="display:flex;justify-content:space-between"><span>New ratio</span><span class="k-mono">{ratio(sv['ltr'])}</span></div>""")
            if st.button("Remove", key=f"rm_{sv['id']}", icon=":material/close:"):
                st.session_state["saved_scenarios"] = [x for x in saved if x["id"] != sv["id"]]
                st.rerun()
        else:
            st.html('<div class="k-card" style="border-style:dashed;color:var(--k-faint);min-height:150px">'
                    f'Slot {i + 1}: click <b>Save to compare</b> to pin the current scenario.</div>')

# --- Detail ------------------------------------------------------------------------------------------------------
with st.expander("Klasora vs naive allocation (same new teachers and classrooms)"):
    st.dataframe(cmp.reset_index()[["strategy", "places_created", "learners_to_target", "ltr_after"]]
                 .rename(columns={"strategy": "Strategy", "places_created": "Places", "learners_to_target":
                                  "Learners to target", "ltr_after": "Learners/teacher after"}),
                 hide_index=True, width="stretch",
                 column_config={"Places": st.column_config.NumberColumn(format="%,.0f"),
                                "Learners to target": st.column_config.NumberColumn(format="%,.0f"),
                                "Learners/teacher after": st.column_config.NumberColumn(format="%.1f")})
with st.expander(f"Full allocation ({len(recv)} of {len(a)} units receive resources)"):
    cols_map = {"unit_name": "Unit", "state_name": "State", "new_teachers": "New teachers",
                "new_classrooms": "New classrooms", "repaired_classrooms": "Repaired", "net_redeployed":
                "Redeployed (net)", "places": "Places",
                "learners_to_target": "Learners to target", "ltr_before": "Ratio before", "ltr_after": "Ratio after"}
    if level != "lga":
        cols_map.pop("net_redeployed")
    if m["classrooms_repaired"] == 0:
        cols_map.pop("repaired_classrooms")
    table = recv.sort_values("places", ascending=False)[list(cols_map)].rename(columns=cols_map)
    st.dataframe(table, hide_index=True, width="stretch",
                 column_config={"Ratio before": st.column_config.NumberColumn(format="%.1f"),
                                "Ratio after": st.column_config.NumberColumn(format="%.1f")})
    st.download_button("Download allocation (CSV)", table.to_csv(index=False).encode(),
                       f"klasora_{res.scenario_id}.csv", "text/csv", icon=":material/download:")
    if len(res.flows):
        names = a.set_index("unit_id")["unit_name"]
        st.dataframe(pd.DataFrame({"From": res.flows["from_unit"].map(names), "To": res.flows["to_unit"].map(names),
                                   "Teachers": res.flows["teachers"]}).sort_values("Teachers", ascending=False),
                     hide_index=True, width="stretch")
st.caption(f"Scenario `{res.scenario_id}` · scenarios under stated assumptions, not predictions.")

"""In-app tutorial: a guided tour of the app and a "How to use this page" guide for every screen.

The tour opens by itself the first time a visitor enters the app proper (never on the Home landing page) and can be
replayed from the help bar at the top of each page. Text only describes what the app does; it shows no figures.
"""

from __future__ import annotations

import html

import streamlit as st
from components.ui import icon

LANDING_TITLE = "Home"

# --- Guided tour ------------------------------------------------------------------------------------------------
# Each step: title, Material icon, body (HTML, trusted static text), optional page to open from that step.
TOUR: list[dict] = [
    dict(title="Welcome to Klasora", icon="waving_hand", page=None, body="""
<p>Klasora helps UBEC and SUBEB planners decide <b>where new teachers, classrooms and reusable textbooks reach the
most children per naira</b>. This short tour shows you around. It takes about a minute.</p>
<p>Pages are grouped in the sidebar:</p>
<ul>
<li><b>Overview</b>: see where the pressure is (Command Centre, Global Lens, Learning Quality).</li>
<li><b>Plan</b>: test allocations and targeting (Retention and Gender, Scenario Planner, Sustainability
Targeting, Ask Klasora).</li>
<li><b>Evidence</b>: what the recommendations achieve and how the numbers are made (Impact, Data and Method).</li>
</ul>"""),
    dict(title="Set your geography in the sidebar", icon="tune", page=None, body="""
<p>The sidebar controls apply to every page:</p>
<ul>
<li><b>Geography</b>: primary schools by state (published UBEC 2022), primary by LGA (modelled from state totals),
or junior secondary by state.</li>
<li><b>Select state</b>: jumps straight to that state's drill-down with its LGA map, schools and recommended
actions.</li>
</ul>
<p>Watch the chips next to each page title. <b>Amber</b> chips mark modelled data or assumed costs,
<b>teal</b> chips mark verified or reported figures, and every page shows its data year.</p>"""),
    dict(title="Command Centre: find the pressure", icon="dashboard", page="views/command_centre.py", body="""
<p>Start here. National KPIs sit across the top. The map below shows classroom stress, and the buttons above the map
switch its layer: learners per teacher, out-of-school children, flood risk, gender gap and more.</p>
<p>Hover any state for its figures. The <b>Priority insight</b> card names the hardest-hit places, and
<b>Plan an allocation</b> carries you into the Scenario Planner.</p>"""),
    dict(title="Scenario Planner: decide where resources go", icon="tune", page="views/scenario_planner.py", body="""
<p>This is the core of Klasora. Pick a preset, such as <b>Hope-Edu: 13,000 classrooms</b>, or set your own
<b>budget</b>, <b>teacher</b> and <b>classroom</b> limits and an <b>optimiser priority</b>.</p>
<p>The optimiser updates the map and the projected impact immediately. Flip <b>Before / After</b> on the map, open
<b>Why this allocation?</b> for the reasoning, and use <b>Save to compare</b> to line up to three scenarios.</p>"""),
    dict(title="Retention and Sustainability", icon="eco", page="views/sustainability_targeting.py", body="""
<p><b>Retention and Gender</b> shows where children drop out between primary and junior secondary and where girls are
furthest behind, ranked by a retention-risk index.</p>
<p><b>Sustainability Targeting</b> ranks states for sustainability curricula and reusable textbooks. Adjust the
rollout and score weights in the left rail; the ranking and waste-avoided estimates update, and you can download
the ranking as CSV.</p>"""),
    dict(title="Ask Klasora in plain English", icon="auto_awesome", page="views/ask_klasora.py", body="""
<p>Type a planning question, or click a suggested one. Klasora answers by running its optimiser and data tools,
and the <b>How I got this</b> panel shows every step. Numbers come from the tools, never from the language model.</p>
<p>Allocation answers appear in <b>Live allocation results</b> on the right. In the offline demo, suggested
questions replay recorded answers with the tool outputs recomputed live.</p>"""),
    dict(title="Check the evidence", icon="verified_user", page="views/data_method.py", body="""
<p><b>Impact</b> sets out what the recommendations achieve against each objective of the track, under stated
assumptions.</p>
<p><b>Data and Method</b> lists every source, its year and licence, the editable parameters, known data gaps and how
the optimiser was validated.</p>"""),
    dict(title="You're ready", icon="check_circle", page=None, body="""
<p>Need a reminder later? Every page has a <b>How to use this page</b> button at the top right, and
<b>Guided tour</b> replays this walkthrough.</p>
<p>A good first path: <b>Command Centre</b> → <b>Scenario Planner</b> → <b>Save to compare</b>.</p>"""),
]

# --- Per-page guides (keyed by the page title used in st.navigation) ----------------------------------------------
PAGE_GUIDES: dict[str, dict] = {
    "Command Centre": dict(purpose="See where Nigeria's public primary system is under the most pressure.", steps=[
        "Read the national KPIs across the top; each card names its source.",
        "Use the buttons above the map to change the layer (learners per teacher, out of school, flood risk…).",
        "Hover a state or LGA on the map for its values.",
        "Click **Plan an allocation** to open the Scenario Planner with the Hope-Edu classroom target.",
        "Scroll to the 5 most underserved states, then **Open a state drill-down** for detail.",
    ]),
    "Global Lens": dict(purpose="Benchmark a country against its peers on access, learning and gender parity.",
                        steps=[
        "Choose a **Focus country** (Nigeria by default) and a **Peer group**.",
        "Benchmark cards show the country's value, the peer median and the share of peers doing worse.",
        "Switch the **Indicator** to see where the country sits among its peers.",
        "Check each figure's quality chip: reported, carried forward, sparse or missing.",
    ]),
    "Learning Quality": dict(purpose="See which children can read and do basic maths, and where learning is lowest.",
                             steps=[
        "Read the headline cards: reading, numeracy, rural vs urban and poorest vs richest.",
        "Switch **Skill** and **Children** above the map (girls, boys, rural, poorest…) to see who is left behind.",
        "Use **Compare with** to set learning against out-of-school rates, crowding or classroom condition.",
        "Click **Plan with learning poverty first** to open the Scenario Planner with that priority.",
    ]),
    "Retention and Gender": dict(purpose="Find where children drop out after primary and where girls fall behind.",
                                 steps=[
        "Follow the retention funnel from primary to junior secondary completion.",
        "Switch the gender-gap chart between **Primary** and **Junior secondary**.",
        "Sort the retention-risk table by any column to compare states.",
        "Click **Model retention gains in the Scenario Planner** to plan JSS seats where risk is highest.",
    ]),
    "Scenario Planner": dict(purpose="Decide where new teachers and classrooms go to reach the most children.",
                             steps=[
        "Start from a preset button, or set the **Budget ceiling**, **Max new teachers** and **Max new classrooms**.",
        "Pick an **Optimiser priority**: reach, balance, equity, learning poverty or retention.",
        "Open **Assumptions (editable)** to change unit costs, uptake or the salary horizon.",
        "Flip the map between **Before** and **After**; open **Why this allocation?** for the reasoning.",
        "Click **Save to compare** to keep up to three scenarios side by side.",
        "Switch the sidebar to LGAs to enable **Redeploy surplus teachers within states**.",
    ]),
    "Sustainability Targeting": dict(purpose="Target sustainability curricula and reusable textbooks.", steps=[
        "In the **Rollout** tab, set the budget, number of states targeted and textbook assumptions.",
        "In the **Score weights** tab, weight dropout risk, resource pressure, learner volume or flood exposure.",
        "Read the ranking and the waste-avoided estimates on the right; pick a state to see what drives its score.",
        "Use **Reset defaults** to start over and **Download ranking (CSV)** to take the list with you.",
    ]),
    "Ask Klasora": dict(purpose="Ask planning questions in plain English and see exactly how each answer was made.",
                        steps=[
        "Click a suggested question, or type your own in the box at the bottom (typed questions need live AI mode).",
        "Open **How I got this** under an answer to see each tool call and its output.",
        "Allocation answers fill the **Live allocation results** panel on the right.",
        "Click **New chat** to clear the conversation.",
    ]),
    "Impact": dict(purpose="See what Klasora's recommendations achieve against each objective of the track.", steps=[
        "Each numbered section covers one objective: resource waste, retention, sustainability and the global view.",
        "Figures are scenarios under stated assumptions, not predictions; the chips mark which ones are assumed.",
        "The last section explains how impact would be measured in a pilot.",
    ]),
    "Data and Method": dict(purpose="Check every source, assumption and validation behind the numbers.", steps=[
        "Step through the tabs: Data, Model, Optimiser, Validation and Global context.",
        "Review the sources table for vintage and licence, and the parameters table for assumed values.",
        "The data-gap register lists what is missing and how Klasora handles it.",
        "Open **Metric definitions** for the meaning of each measure.",
    ]),
    "State drill-down": dict(purpose="Go deep on one state: its LGAs, schools and recommended actions.", steps=[
        "Change the state with the selector at the top, or from **Select state** in the sidebar.",
        "The map shows LGAs by learners per teacher, with public primary schools as dots (LGA figures are modelled).",
        "Set the **Budget for this state** and a **Priority** to get recommended actions.",
        "Scroll to **LGAs by need** to see which areas to prioritise.",
    ]),
}

TOUR_CSS = """<style>
.k-tour { color: var(--k-ink); }
.k-tour .k-tour-head { display:flex; align-items:center; gap:12px; margin: 2px 0 10px 0; }
.k-tour .k-tour-head .k-ms { font-size: 30px; color: var(--k-gold); }
.k-tour h3 { font-family:'Plus Jakarta Sans',sans-serif; font-size: 22px; line-height: 28px; margin:0; padding:0; }
.k-tour p, .k-tour li { color: var(--k-muted); font-size: 15px; line-height: 23px; }
.k-tour b { color: var(--k-ink); }
.k-tour ul { margin: 0 0 10px 0; padding-left: 20px; }
.k-dots { display:flex; gap:6px; margin: 4px 0 2px 0; }
.k-dots i { width: 8px; height: 8px; border-radius: 9999px; background: var(--k-line); }
.k-dots i.on { background: var(--k-gold); width: 22px; }
.st-key-k_help_bar { margin-bottom: -0.5rem; }
</style>"""


def _set_step(i: int) -> None:
    st.session_state["tour_step"] = max(0, min(i, len(TOUR) - 1))


@st.dialog("Klasora guided tour", width="large")
def _tour_dialog() -> None:
    st.html(TOUR_CSS)
    i = st.session_state.get("tour_step", 0)
    step = TOUR[i]
    dots = "".join(f'<i class="{"on" if j == i else ""}"></i>' for j in range(len(TOUR)))
    st.html(f'<div class="k-tour"><div class="k-dots" aria-hidden="true">{dots}</div>'
            f'<div class="k-eyebrow" style="margin-top:10px">Step {i + 1} of {len(TOUR)}</div>'
            f'<div class="k-tour-head">{icon(step["icon"])}<h3>{html.escape(step["title"])}</h3></div>'
            f'{step["body"]}</div>')

    last = i == len(TOUR) - 1
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        if last:
            st.empty()
        elif st.button("Skip tour", type="tertiary", key="tour_skip"):
            st.rerun()
        with st.container(horizontal=True, horizontal_alignment="right", gap="small"):
            if step["page"] and st.button("Open this page", icon=":material/open_in_new:", key="tour_open"):
                st.switch_page(step["page"])
            st.button("Back", icon=":material/arrow_back:", key="tour_back", disabled=i == 0,
                      on_click=_set_step, args=(i - 1,))
            if last:
                if st.button("Start exploring", type="primary", icon=":material/check:", key="tour_done"):
                    st.rerun()
            else:
                st.button("Next", type="primary", icon=":material/arrow_forward:", key="tour_next",
                          on_click=_set_step, args=(i + 1,))


def start_tour() -> None:
    st.session_state["tour_step"] = 0
    st.session_state["tour_seen"] = True
    _tour_dialog()


def _page_guide(title: str) -> None:
    g = PAGE_GUIDES.get(title)
    if not g:
        return
    with st.popover("How to use this page", icon=":material/help:"):
        st.markdown(f"**{title}**  \n{g['purpose']}")
        st.markdown("\n".join(f"{n}. {s}" for n, s in enumerate(g["steps"], start=1)))
        st.caption("Chips beside the page title: amber = modelled or assumed, teal = verified or reported.")


def render(page_title: str) -> None:
    """Help bar (page guide + tour button) for app pages; opens the tour once on a visitor's first app page."""
    if page_title == LANDING_TITLE:
        return
    st.html(TOUR_CSS)
    with st.container(horizontal=True, horizontal_alignment="right", gap="small", key="k_help_bar"):
        _page_guide(page_title)
        replay = st.button("Guided tour", icon=":material/school:", key="tour_replay")
    if replay or not st.session_state.get("tour_seen"):
        start_tour()

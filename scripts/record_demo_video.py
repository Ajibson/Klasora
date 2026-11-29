"""Record the silent demo video (scenes and timings follow docs/DEMO_VIDEO_SCRIPT.md).

Usage:  streamlit run app/streamlit_app.py --server.port 8611   # in another terminal
        playwright install ffmpeg                               # once
        python scripts/record_demo_video.py <out_dir>           # writes a .webm
Then trim the first ~6 s of loading and encode to MP4 (see docs/DEMO_VIDEO_SCRIPT.md).
"""
import sys, time, json
from playwright.sync_api import sync_playwright
OUT = sys.argv[1]; BASE = "http://localhost:8611/"
M = "(document.querySelector('section.stMain')||document.querySelector('[data-testid=stMain]'))"
log = {}
def idle(pg, extra=0.8):
    for _ in range(120):
        if not pg.query_selector("[data-testid=stStatusWidget]"): break
        time.sleep(0.25)
    time.sleep(extra)
def scroll_to(pg, sel, offset=-80, wait=1.6):
    pg.evaluate("""([s, o]) => { const m = %s; const e = document.querySelector(s) || [...document.querySelectorAll('h1,h2,h3,h4,p,span,div')].find(x => x.textContent.trim().startsWith(s));
      if (!e) return; const top = e.getBoundingClientRect().top - m.getBoundingClientRect().top + m.scrollTop + o; m.scrollTo({top, behavior: 'smooth'}); }""" % M, [sel, offset])
    time.sleep(wait)
def scroll_by(pg, dy, wait=1.4):
    pg.evaluate(f"() => {M}.scrollBy({{top: {dy}, behavior: 'smooth'}})"); time.sleep(wait)
def top(pg):
    pg.evaluate(f"() => {M}.scrollTo({{top: 0}})")
def nav(pg, name):
    pg.locator("[data-testid=stSidebarNav] a", has_text=name).first.click(); idle(pg, 1.2); top(pg)
def hold(t0, dur):
    rem = t0 + dur - time.time()
    if rem > 0: time.sleep(rem)
def scene(name, dur):
    def deco(f):
        def run(pg):
            t0 = time.time(); log[name] = round(t0 - START, 1); f(pg); hold(t0, dur)
        return run
    return deco
def hover_map(pg, pts, pause=1.2):
    plot = pg.locator(".js-plotly-plot").first; b = plot.bounding_box()
    if not b: return
    for fx, fy in pts:
        pg.mouse.move(b["x"] + b["width"] * fx, b["y"] + b["height"] * fy, steps=12); time.sleep(pause)

@scene("1 home", 15)
def s1(pg):
    time.sleep(3); scroll_to(pg, "#nigeria-map", -40, 3); time.sleep(2); hover_map(pg, [(0.35, 0.3), (0.45, 0.25)], 1.5)
@scene("2 global lens", 20)
def s2(pg):
    top(pg); time.sleep(0.6); pg.get_by_role("button", name="Explore Klasora").first.click(); idle(pg, 1.5)
    if pg.get_by_role("button", name="Skip tour").count(): pg.get_by_role("button", name="Skip tour").first.click(); idle(pg, 0.5)
    nav(pg, "Global Lens"); time.sleep(2); scroll_to(pg, "Out-of-school children by region", -60, 2)
    hover_map(pg, [(0.5, 0.85), (0.8, 0.85)], 1.3); time.sleep(1.5)
    scroll_to(pg, ".st-key-gl_worldmap", -140, 2.5); hover_map(pg, [(0.5, 0.55), (0.48, 0.5)], 1.5)
@scene("3 command centre", 20)
def s3(pg):
    nav(pg, "Command Centre"); time.sleep(3); scroll_to(pg, "Classroom stress across Nigeria", -30, 2.5)
    pg.locator(".js-plotly-plot").first.scroll_into_view_if_needed()
    hover_map(pg, [(0.5, 0.3), (0.42, 0.33), (0.25, 0.7)], 1.6)
@scene("4 planner", 30)
def s4(pg):
    nav(pg, "Scenario Planner"); time.sleep(2)
    pg.get_by_role("button", name="Hope-Edu: 13,000 classrooms").click(); idle(pg, 2)
    scroll_to(pg, "Projected impact", -40, 3); time.sleep(4)
    pg.locator("[data-testid=stExpander] summary", has_text="Klasora vs naive allocation").first.click(); time.sleep(1)
    scroll_to(pg, "Klasora vs naive allocation", -60, 2.5)
@scene("5 repair", 20)
def s5(pg):
    top(pg); time.sleep(1)
    pg.get_by_role("button", name="Repair before build").click(); idle(pg, 2)
    scroll_to(pg, "Repair before build", -40, 3); time.sleep(3); scroll_by(pg, 260, 2)
@scene("6 retention", 15)
def s6(pg):
    nav(pg, "Retention and Gender"); time.sleep(3); scroll_by(pg, 420, 3); time.sleep(2); scroll_by(pg, 500, 3)
@scene("7 sustainability", 20)
def s7(pg):
    nav(pg, "Sustainability Targeting"); time.sleep(4); scroll_by(pg, 420, 3); time.sleep(2)
    scroll_to(pg, "Where to target", -40, 3); hover_map(pg, [(0.45, 0.25), (0.4, 0.3)], 1.5)
@scene("8 ask", 15)
def s8(pg):
    nav(pg, "Ask Klasora"); time.sleep(1.5)
    pg.locator("button", has_text="Repair before build").first.click(); idle(pg, 3)
    pg.locator("[data-testid=stExpander] summary", has_text="How I got this").last.click(); time.sleep(3)
@scene("9 tanzania", 10)
def s9(pg):
    pg.locator("[data-testid=stSidebar] label", has_text="Tanzania").first.click(); idle(pg, 1)
    nav(pg, "Command Centre"); time.sleep(1.5); scroll_to(pg, "Classroom stress across Tanzania", -30, 2)
    hover_map(pg, [(0.3, 0.55)], 1.2)
@scene("10 close", 5)
def s10(pg):
    pg.locator("[data-testid=stSidebar] label", has_text="Nigeria").first.click(); idle(pg, 0.5)
    nav(pg, "Home"); time.sleep(0.5); pg.evaluate(f"() => {M}.scrollTo({{top: 99999}})")

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 720}, color_scheme="dark",
                        record_video_dir=OUT, record_video_size={"width": 1280, "height": 720})
    pg = ctx.new_page(); T_OPEN = time.time()
    pg.goto(BASE); pg.wait_for_selector(".js-plotly-plot", timeout=90000); idle(pg, 2)
    if pg.get_by_role("button", name="Skip tour").count(): pg.get_by_role("button", name="Skip tour").first.click(); idle(pg, 1)
    pg.add_style_tag(content="[data-testid=stToolbar], [data-testid=stAppDeployButton], [data-testid=stMainMenu] {display:none !important}")
    top(pg); time.sleep(1.5)
    START = time.time(); lead = START - T_OPEN
    for f in (s1, s2, s3, s4, s5, s6, s7, s8, s9, s10): f(pg)
    total = time.time() - START
    path = pg.video.path(); ctx.close(); b.close()
print(json.dumps({"video": str(path), "trim_start": round(lead, 2), "duration": round(total, 1), "scenes": log}))

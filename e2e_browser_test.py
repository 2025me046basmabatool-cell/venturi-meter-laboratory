import json, sys, re
from playwright.sync_api import sync_playwright
BASE="http://localhost:8000"
errors=[]; fails=[]
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ")+name, extra)
    if not cond: fails.append(name)
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={"width":1440,"height":900}, accept_downloads=True)
    page=ctx.new_page()
    page.on("console", lambda m: errors.append(m.text) if m.type=="error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE); page.wait_for_selector(".kpi", timeout=15000)
    check("dashboard KPIs", page.locator(".kpi").count()==6)
    page.screenshot(path="/home/claude/shots/dashboard.png", full_page=False)
    # geometry switching
    for shape in ["Rectangular","Square","Circular"]:
        page.get_by_role("radio", name=shape).click(); page.wait_for_timeout(900)
        txt=page.locator(".apparatus").get_attribute("aria-label")
        check("apparatus shows "+shape, shape in txt, txt[:40])
    # slider changes result
    before=page.locator(".kpi-value").first.inner_text()
    page.get_by_label("Flow rate slider").fill("80"); page.wait_for_timeout(900)
    after=page.locator(".kpi-value").first.inner_text()
    check("slider updates flow", before!=after, before+" -> "+after)
    # numeric input
    page.get_by_label("Flow rate (L/min)").fill("2.5"); page.wait_for_timeout(900)
    check("numeric flow input", page.locator(".kpi-value").first.inner_text().startswith("2.5"), page.locator(".kpi-value").first.inner_text())
    # invalid flow
    page.get_by_label("Flow rate (L/min)").fill("0"); page.wait_for_timeout(600)
    check("zero flow message", page.get_by_text("must be greater than zero").count()>0)
    page.get_by_label("Flow rate (L/min)").fill("2.5"); page.wait_for_timeout(700)
    # manual pressure
    page.get_by_label("Automatic", exact=True).uncheck()
    page.get_by_label("Manual inlet pressure (kPa gauge)").fill("3"); page.wait_for_timeout(900)
    page.get_by_role("link", name="Results").click(); page.wait_for_selector("table.data")
    txt=page.locator("body").inner_text()
    check("manual pressure in inputs table", "(manual)" in txt)
    check("results has 7 tap rows", page.locator("table.data.tight tbody tr").count()==7)
    check("Cd row present", "Coefficient of discharge Cd" in txt)
    page.screenshot(path="/home/claude/shots/results.png", full_page=False)
    # fluids
    for fl,t in [("Glycerin","40"),("Air","20"),("Water","20")]:
        page.get_by_label("Fluid").select_option(fl); page.get_by_label("Temperature (°C)").fill(t); page.wait_for_timeout(1200)
        check("fluid "+fl+" results", fl in page.locator("table.data").nth(2).inner_text() or fl in page.locator("body").inner_text())
        check("no banner for "+fl, page.locator(".banner").count()==0)
    # out-of-range temperature
    page.get_by_label("Temperature (°C)").fill("150"); page.wait_for_timeout(900)
    check("temperature error banner", page.locator(".banner").count()>0, page.locator(".banner").first.inner_text()[:90] if page.locator(".banner").count() else "")
    page.get_by_label("Temperature (°C)").fill("20"); page.wait_for_timeout(1000)
    # apparatus page and view modes
    page.get_by_role("radio", name="Rectangular").click(); page.wait_for_timeout(900)
    page.get_by_role("link", name="Apparatus").click(); page.wait_for_selector(".apparatus")
    page.locator("#main").get_by_label("View").select_option("top"); page.wait_for_timeout(300)
    page.locator("#main").get_by_label("Colour by").select_option("pressure"); page.wait_for_timeout(300)
    page.screenshot(path="/home/claude/shots/apparatus_rect_top_pressure.png")
    check("7 tubes drawn", page.locator(".apparatus rect[stroke='#2c3e50']").count()>=7)
    # animation moves
    c1=page.locator(".apparatus circle[fill='#fff']").first.get_attribute("cx"); page.wait_for_timeout(500)
    c2=page.locator(".apparatus circle[fill='#fff']").first.get_attribute("cx")
    check("particles animate", c1!=c2, c1+" -> "+c2)
    page.get_by_role("radio", name="Circular").click(); page.wait_for_timeout(900)
    # graphs
    page.get_by_role("link", name="Graphs").click(); page.wait_for_selector(".js-plotly-plot", timeout=20000); page.wait_for_timeout(1500)
    check("4 plotly graphs", page.locator(".js-plotly-plot").count()==4, str(page.locator(".js-plotly-plot").count()))
    page.screenshot(path="/home/claude/shots/graphs.png", full_page=True)
    # lab: record readings
    page.get_by_role("link", name="Lab").click()
    for q in ["1.5","3","5"]:
        page.get_by_label("Flow rate (L/min)").fill(q); page.wait_for_timeout(800); page.get_by_role("button", name="Record reading").first.click(); page.wait_for_timeout(600)
    check("3 readings in history", page.locator("table.data.tight tbody tr").count()==3)
    page.wait_for_selector(".js-plotly-plot", timeout=15000)
    check("calibration plot", page.locator(".js-plotly-plot").count()==1)
    page.get_by_role("button", name="Use current model values").click(); page.get_by_role("button", name="Predict Q").click(); page.wait_for_timeout(800)
    check("prediction shown", page.get_by_text("Predicted Q =").count()==1, page.locator(".pred").inner_text()[:80])
    page.get_by_label("Throat column h4 (mm)").fill("999"); page.get_by_role("button", name="Predict Q").click(); page.wait_for_timeout(500)
    check("h1<h4 message", page.get_by_text("h1 must be larger than h4").count()==1)
    page.screenshot(path="/home/claude/shots/lab.png", full_page=True)
    with page.expect_download() as d: page.get_by_role("button", name="Export CSV").click()
    check("readings csv download", d.value.suggested_filename=="venturi_readings.csv")
    # reports
    page.get_by_role("link", name="Reports").click()
    with page.expect_download(timeout=60000) as d: page.get_by_role("button", name="Download PDF report").click()
    path=d.value.path(); data=open(path,"rb").read(); check("pdf download", data[:4]==b"%PDF" and len(data)>20000, str(len(data)))
    with page.expect_download() as d: page.get_by_role("button", name="Download experiment CSV").click()
    check("experiment csv", b"KEY RESULTS" in open(d.value.path(),"rb").read())
    page.screenshot(path="/home/claude/shots/reports.png")
    # theory
    page.get_by_role("link", name="Theory & Help").click(); page.wait_for_selector("table.data")
    check("theory formulas", page.locator("table.data").first.locator("tbody tr").count()>=15)
    # persistence of readings after reload
    page.reload(); page.get_by_role("link", name="Lab").click(); page.wait_for_selector("table.data.tight"); check("readings persist reload", page.locator("table.data.tight tbody tr").count()==3)
    # reset
    page.get_by_role("button", name="Reset simulation").click(); page.wait_for_timeout(1000)
    check("reset circular", page.get_by_role("radio", name="Circular").get_attribute("aria-checked")=="true")
    # mobile
    m=b.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True); mp=m.new_page()
    mp.on("pageerror", lambda e: errors.append("mobile:"+str(e)))
    mp.goto(BASE); mp.wait_for_selector(".kpi", timeout=15000); mp.wait_for_timeout(800)
    overflow=mp.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2")
    check("mobile: no horizontal page overflow (dashboard)", not overflow, str(mp.evaluate("document.documentElement.scrollWidth")))
    mp.screenshot(path="/home/claude/shots/mobile_dashboard.png")
    mp.get_by_role("button", name="Controls").click(); mp.wait_for_timeout(300)
    check("mobile: drawer shows controls", mp.get_by_role("radio", name="Square").is_visible())
    mp.get_by_role("radio", name="Square").click(); mp.get_by_role("button", name="Close controls").click(); mp.wait_for_timeout(900)
    for r in ["Apparatus","Results","Graphs","Lab","Reports","Theory & Help"]:
        mp.get_by_role("link", name=r).click(); mp.wait_for_timeout(1200)
        ov=mp.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2")
        check("mobile: no page overflow "+r, not ov, str(mp.evaluate("document.documentElement.scrollWidth")))
    mp.get_by_role("link", name="Apparatus").click(); mp.wait_for_timeout(800); mp.screenshot(path="/home/claude/shots/mobile_apparatus.png")
    # tablet
    t=b.new_context(viewport={"width":820,"height":1100}); tp=t.new_page(); tp.goto(BASE); tp.wait_for_selector(".kpi", timeout=15000); tp.wait_for_timeout(800)
    check("tablet: no overflow", not tp.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2"))
    tp.screenshot(path="/home/claude/shots/tablet.png")
    b.close()
print("\nCONSOLE/PAGE ERRORS:", errors if errors else "none")
print("FAILS:", fails if fails else "none")

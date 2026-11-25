import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    pg = b.new_page(viewport={"width":1280,"height":900}); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("file://" + R + "/app/stick-note.html"); pg.wait_for_timeout(300)
    card(pg, "CR").click(); pg.wait_for_timeout(200)
    c = card(pg, "CR"); cb = c.bounding_box(); ab = c.locator(".acts").bounding_box()
    check(f"icone in basso a destra ({ab['x'] + ab['width']:.0f}/{cb['x'] + cb['width']:.0f}, {ab['y'] + ab['height']:.0f}/{cb['y'] + cb['height']:.0f})", cb["x"] + cb["width"] - (ab["x"] + ab["width"]) < 20 and cb["y"] + cb["height"] - (ab["y"] + ab["height"]) < 20)
    check("niente testo nei pulsanti", c.locator(".acts").inner_text().strip() == "" and c.locator(".acts button svg").count() == 3)
    c.locator("[data-a=close]").click(); pg.wait_for_timeout(150)
    check("chiudi: torna piccolo", "open" not in card(pg, "CR").get_attribute("class"))
    card(pg, "CR").click(); card(pg, "CR").locator("[data-a=edit]").click(); pg.wait_for_timeout(150)
    check("matita: apre la modifica", pg.locator("#form").is_visible() and pg.locator("#fk").input_value() == "CR")
    pg.click("#fCancel"); pg.wait_for_timeout(150)
    card(pg, "CR").locator("[data-a=del]").click()
    check(f"cestino: chiede conferma '{card(pg, 'CR').locator('[data-a=del]').inner_text()}'", card(pg, "CR").locator("[data-a=del]").inner_text() == "Conferma")
    card(pg, "CR").locator("[data-a=del]").click(); pg.wait_for_timeout(150)
    check("secondo clic: eliminato", pg.locator("#grid > .card", has=pg.locator(".k", has_text="CR")).count() == 0 or "CR" not in pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(k => k.textContent)"))
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

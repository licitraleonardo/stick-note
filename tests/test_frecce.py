import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def ids(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card')].map(c => c.querySelector('.k').textContent)")
def near(pg, t, d):
    card(pg, t).scroll_into_view_if_needed(); pg.wait_for_timeout(100)
    q = card(pg, t).bounding_box(); cx, cy = q["x"] + q["width"] * 0.35, q["y"] + q["height"] * 0.3
    pt = {"up": (cx, q["y"] + 8), "down": (cx, q["y"] + q["height"] - 8), "left": (q["x"] + 8, cy), "right": (q["x"] + q["width"] - 8, cy)}[d]
    pg.mouse.move(q["x"] + q["width"] / 2, q["y"] + q["height"] / 2); pg.mouse.move(*pt, steps=3)
def shown(pg, t): return [d for d in ["up", "down", "left", "right"] if card(pg, t).locator(".mv-" + d).evaluate("e => getComputedStyle(e).opacity") == "1"]
def pos(pg, t): return pg.evaluate("(k) => { const q = [...document.querySelectorAll('#grid > .card')].find(c => c.querySelector('.k').textContent === k).getBoundingClientRect(); return { x: q.left + scrollX, y: q.top + scrollY }; }", t)
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    pg = b.new_page(viewport={"width":1280,"height":900}); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(300)
    o = ids(pg); third = o[2]
    check("frecce nascoste finché non passi sopra", pg.evaluate("getComputedStyle(document.querySelectorAll('#grid > .card')[2].querySelector('.mv-up')).opacity") == "0")
    card(pg, third).hover(); pg.wait_for_timeout(200)
    check(f"al centro del post-it: nessuna freccia {shown(pg, third)}", shown(pg, third) == [])
    for d in ["up", "down", "left", "right"]:
        near(pg, third, d); pg.wait_for_timeout(200)
        check(f"vicino al bordo {d}: solo quella freccia {shown(pg, third)}", shown(pg, third) == [d])
    near(pg, third, "left"); pg.wait_for_timeout(200)
    pg.screenshot(path=R + "/tests/shots/k0_frecce.png", clip={"x":0,"y":80,"width":800,"height":330})
    card(pg, third).locator(".mv-left").click()
    check(f"← : {o[:4]} -> {ids(pg)[:4]}", ids(pg)[1] == third and ids(pg)[2] == o[1])
    pg.keyboard.press("Enter")
    check(f"Invio ripete: {ids(pg)[:4]}", ids(pg)[0] == third)
    pg.keyboard.press("ArrowRight"); pg.keyboard.press("ArrowRight")
    check(f"frecce della tastiera: {ids(pg)[:4]}", ids(pg)[2] == third)
    y0, x0 = pos(pg, third)["y"], pos(pg, third)["x"]
    pg.keyboard.press("ArrowDown")
    b1 = pos(pg, third)
    check(f"↓ : riga sotto, stessa colonna ({x0:.0f},{y0:.0f}) -> ({b1['x']:.0f},{b1['y']:.0f})", b1["y"] > y0 + 50 and abs(b1["x"] - x0) < 5)
    pg.keyboard.press("ArrowUp")
    b2 = pos(pg, third)
    check(f"↑ : torna su ({b2['x']:.0f},{b2['y']:.0f})", abs(b2["y"] - y0) < 5 and abs(b2["x"] - x0) < 5)
    pg.wait_for_timeout(600); pg.reload(); pg.wait_for_timeout(300)
    check(f"ordine salvato {ids(pg)[:4]}", ids(pg)[2] == third)
    # post-it aperto (grande)
    card(pg, "SAL").click(); pg.wait_for_timeout(200)
    pg.mouse.move(5, 5); pg.wait_for_timeout(100)
    q = card(pg, "SAL").bounding_box(); pg.mouse.move(q["x"] + 200, q["y"] + 60); pg.mouse.move(q["x"] + 8, q["y"] + 60, steps=3); pg.wait_for_timeout(200)
    ly = card(pg, "SAL").locator(".mv-left").bounding_box()
    check(f"aperto: compare solo la freccia sinistra, ferma a metà lato ({ly['y'] + 11:.0f} ~ {q['y'] + q['height'] / 2:.0f})", shown(pg, "SAL") == ["left"] and abs(ly["y"] + 11 - (q["y"] + q["height"] / 2)) < 3)
    pg.screenshot(path=R + "/tests/shots/k1_frecce_aperto.png")
    rz = card(pg, "SAL").locator(".rz-y").bounding_box(); mid = (rz["x"] + rz["width"] / 2, rz["y"] + rz["height"] / 2)
    pg.mouse.move(*mid); pg.wait_for_timeout(150)
    check("la freccia giù non copre la maniglia in basso", pg.evaluate("([x, y]) => document.elementFromPoint(x, y).classList.contains('rz-y')", list(mid)))
    i0 = ids(pg).index("SAL"); y0 = pos(pg, "SAL")["y"]
    above = pg.evaluate("""(() => { const me = [...document.querySelectorAll('#grid > .card')].find(c => c.querySelector('.k').textContent === 'SAL').getBoundingClientRect();
      const rows = [...document.querySelectorAll('#grid > .card')].map(c => [c.querySelector('.k').textContent, c.getBoundingClientRect()]).filter(([k, q]) => q.bottom <= me.top + 4 && q.right > me.left + 4 && q.left < me.right - 4);
      const m = Math.max(...rows.map(([k, q]) => q.bottom)); return rows.filter(([k, q]) => q.bottom >= m - 8).map(([k]) => k); })()""")
    near(pg, "SAL", "up"); card(pg, "SAL").locator(".mv-up").click()
    after = ids(pg)
    check(f"aperto ↑ : passa sopra tutta la riga {above} (posizione {i0} -> {after.index('SAL')})", all(after.index("SAL") < after.index(k) for k in above) and pos(pg, "SAL")["y"] < y0 - 50)
    below = pg.evaluate("""(() => { const me = [...document.querySelectorAll('#grid > .card')].find(c => c.querySelector('.k').textContent === 'SAL').getBoundingClientRect();
      const rows = [...document.querySelectorAll('#grid > .card')].map(c => [c.querySelector('.k').textContent, c.getBoundingClientRect()]).filter(([k, q]) => q.top >= me.bottom - 4 && q.right > me.left + 4 && q.left < me.right - 4);
      const m = Math.min(...rows.map(([k, q]) => q.top)); return rows.filter(([k, q]) => q.top <= m + 8).map(([k]) => k); })()""")
    y1 = pos(pg, "SAL")["y"]
    near(pg, "SAL", "down"); card(pg, "SAL").locator(".mv-down").click()
    after = ids(pg)
    check(f"aperto ↓ : passa sotto la riga {below}", all(after.index("SAL") > after.index(k) for k in below) and pos(pg, "SAL")["y"] > y1 + 50)
    # le frecce non aprono/chiudono il post-it e non partono trascinamenti
    o2 = ids(pg); nb = o2[0] if o2[0] != "SAL" else o2[1]
    near(pg, nb, "right"); card(pg, nb).locator(".mv-right").click()
    check("cliccare una freccia non apre il post-it", "open" not in card(pg, nb).get_attribute("class"))
    b.close()
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":375,"height":740}, is_mobile=True, has_touch=True); pg = ctx.new_page()
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(300)
    check("telefono: niente frecce", pg.locator("#grid .mv").count() == 0)
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

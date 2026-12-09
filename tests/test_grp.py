import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    pg = b.new_page(viewport={"width":1280,"height":900}); pg.on("pageerror", lambda e: errors.append(str(e)))
    dialogs = []; pg.on("dialog", lambda d: (dialogs.append(1), d.dismiss()))
    pg.goto("file://" + R + "/app/stick-note.html"); pg.wait_for_timeout(400)
    hdr = lambda: pg.locator("#grpName").inner_text()
    names = lambda: pg.evaluate("JSON.parse(localStorage.getItem('postit-gruppi')).map(g => g.name)")
    rows = lambda: pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => (r.classList.contains('on') ? '*' : '') + r.querySelector('#grpName, .vbtn').textContent)")
    mine = lambda: pg.locator("#grpPop [data-ren] .nm").all_inner_texts()
    row = lambda n: pg.locator("#grpPop .rowg", has=pg.locator(".nm", has_text=n))
    def menu():
        pg.wait_for_timeout(330); pg.click("#grpBtn"); pg.wait_for_selector("#grpPop.show")
    check(f"ogni gruppo con post-it ha la sua vista, niente Generale vuoto: {rows()} {names()}", rows() == ["*Gergo di progetto", "Basi tech", "Casa"] and "Generale" not in names())
    menu()
    check(f"il menu mostra solo i gruppi della vista {mine()}", mine() == ["Gergo di progetto"])
    pg.locator("#grpPop [data-addopen]").click()
    others = pg.locator("#grpPop [data-add] .nm").all_inner_texts()
    check(f"Aggiungi gruppo: quelli delle altre viste {others}", sorted(others) == ["Basi tech", "Casa"])
    pg.screenshot(path=R + "/tests/shots/90_menu_gruppi.png")
    pg.locator("#grpPop [data-add]", has_text="Casa").click()
    check(f"aggiunto Casa: '{hdr()}'", hdr() == "Gergo di progetto + Casa" and mine() == ["Gergo di progetto", "Casa"])
    row("Casa").locator("[data-ren]").click(); pg.keyboard.press("Control+a"); pg.keyboard.type("Casa mia"); pg.keyboard.press("Enter")
    check(f"rinominato ovunque: {names()} {rows()}", "Casa mia" in names() and rows()[2] == "Casa mia")
    row("Gergo").locator("[data-ren]").click(); pg.keyboard.type("XXX"); pg.keyboard.press("Escape")
    check("Esc annulla la rinomina", "Gergo di progetto" in names() and pg.locator("#grpPop").is_visible())
    # Casa mia è anche nella sua vista: due scelte
    row("Casa mia").locator("[data-del]").click()
    btns = pg.locator("#mBtns button").all_inner_texts()
    check(f"gruppo anche altrove: {btns}", btns == ["Annulla", "Solo questa vista", "In tutte le viste"] and "10 stick" in pg.locator("#mTxt").inner_text())
    pg.keyboard.press("Escape")
    check("Esc chiude e non tocca niente", pg.locator("#modal").is_hidden() and hdr() == "Gergo di progetto + Casa mia")
    menu(); row("Casa mia").locator("[data-del]").click(); pg.locator("#mBtns button", has_text="Solo questa vista").click()
    check(f"Solo questa vista: '{hdr()}', resta nella sua vista {rows()}", hdr() == "Gergo di progetto" and "Casa mia" in names())
    # Gergo è solo qui: si chiede solo se eliminarlo
    menu(); row("Gergo").locator("[data-del]").click()
    t = pg.locator("#mTxt").inner_text(); btns = pg.locator("#mBtns button").all_inner_texts()
    check(f"gruppo solo qui: '{t}' {btns}", t == "Eliminare «Gergo di progetto» (35 stick)?" and btns == ["Annulla", "Elimina"])
    pg.screenshot(path=R + "/tests/shots/92_finestra_elimina.png")
    pg.keyboard.press("Escape")
    # nuovo gruppo: entra in questa vista
    menu(); pg.locator("#grpPop [data-new]").click(); pg.keyboard.type("Palestra"); pg.keyboard.press("Enter")
    check(f"nuovo gruppo in questa vista: {mine()}", mine() == ["Gergo di progetto", "Palestra"])
    pg.keyboard.press("Escape")
    # elimina la vista: avvisa dei gruppi che ci sono solo lì
    menu(); pg.locator("#grpPop [data-vdel]").click()
    t = pg.locator("#mTxt").inner_text()
    check(f"elimina vista: '{t}'", "Gergo di progetto, Palestra ci sono solo qui" in t and "35 stick" in t)
    pg.keyboard.press("Escape")
    check("nessuna finestra del browser", not dialogs)

    # ---- «Inoltra»: mandare uno stick in un altro gruppo, spostandolo o copiandolo ----
    ctx2 = b.new_context(viewport={"width": 1280, "height": 900})
    p2 = ctx2.new_page(); p2.on("pageerror", lambda e: errors.append("inoltra: " + str(e)))
    p2.goto("file://" + R + "/app/stick-note.html"); p2.wait_for_timeout(500)
    miei2 = lambda: p2.evaluate("JSON.parse(localStorage.getItem('postit-miei'))")
    grp2 = lambda nome: p2.evaluate("JSON.parse(localStorage.getItem('postit-gruppi')).filter(g => g.name === '%s')[0].id" % nome)
    p2.locator("#grid > .card").first.click(); p2.wait_for_timeout(300)
    titolo = p2.locator("#grid > .card.open .k").first.inner_text()
    check('lo stick aperto ha anche "Inoltra"', p2.locator('#grid > .card.open [data-a="fwd"]').count() == 1)
    p2.locator('#grid > .card.open [data-a="fwd"]').click(); p2.wait_for_timeout(250)
    etichette = p2.locator(".card.open .pop.fwd .lbl").all_inner_texts()
    gruppi2 = p2.locator(".card.open .pop.fwd .rowg .nm").all_inner_texts()
    check(f"offre gli altri gruppi, divisi per vista: {etichette} {gruppi2}",
          "Basi tech" in gruppi2 and [e.lower() for e in etichette] == ["nelle altre viste"])
    p2.screenshot(path=R + "/tests/shots/92_inoltra.png")
    p2.locator(".card.open .pop.fwd .rowg", has=p2.locator(".nm", has_text="Basi tech")).locator("[data-fwd]:not(.mini)").click()
    p2.wait_for_timeout(500)
    dentro = [m for m in miei2() if m["k"] == titolo]
    check(f"il nome lo sposta: «{titolo}» ora è in Basi tech ({len(dentro)} stick con quel nome)",
          len(dentro) == 1 and dentro[0]["grp"] == grp2("Basi tech"))
    check(f"e lo dice: '{p2.locator('#toast').inner_text()}'",
          p2.locator("#toast").inner_text() == "Spostato in «Basi tech»")
    check("sparendo dalla vista di prima", p2.locator("#grid > .card .k", has_text=titolo).count() == 0)
    # la copia: lo stesso stick in due posti
    p2.locator("#grid > .card").first.click(); p2.wait_for_timeout(300)
    t2 = p2.locator("#grid > .card.open .k").first.inner_text()
    p2.locator('#grid > .card.open [data-a="fwd"]').click(); p2.wait_for_timeout(250)
    p2.locator(".card.open .pop.fwd .rowg", has=p2.locator(".nm", has_text="Casa")).locator("[data-copia]").click()
    p2.wait_for_timeout(500)
    copie = [m for m in miei2() if m["k"] == t2]
    check(f"la doppia scatola lo copia: «{t2}» in due posti ({[m['grp'] == grp2('Casa') for m in copie]})",
          len(copie) == 2 and any(m["grp"] == grp2("Casa") for m in copie)
          and len(set(m["id"] for m in copie)) == 2)
    check(f"e resta anche dov'era: {p2.locator('#grid > .card .k', has_text=t2).count()} in questa vista",
          p2.locator("#grid > .card .k", has_text=t2).count() == 1)
    check("il pannellino si chiude da solo", p2.locator(".pop.fwd").count() == 0)
    ctx2.close()
    b.close()
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":375,"height":740}, is_mobile=True, has_touch=True, device_scale_factor=2)
    pg = ctx.new_page(); pg.goto("file://" + R + "/app/stick-note.html"); pg.wait_for_timeout(300); pg.click("#grpBtn"); pg.wait_for_selector("#grpPop.show"); pg.locator("#grpPop [data-addopen]").click(); pg.wait_for_timeout(200)
    pg.screenshot(path=R + "/tests/shots/91_menu_gruppi_tel.png")
    bb = pg.locator("#grpPop").bounding_box()
    check("telefono: menu nello schermo", bb["x"] + bb["width"] <= 375)
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

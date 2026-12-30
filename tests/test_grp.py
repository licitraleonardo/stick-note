import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def righe(pg, pop):
    """I gruppi e le categorie stanno nel loro pannello: lo apro e leggo le righe."""
    chip = "#gchips .chip" if pop == "#gPop" else "#chips .chip"
    if not pg.locator(pop + ".show").count():
        pg.wait_for_timeout(330); pg.locator(chip).click(); pg.wait_for_selector(pop + ".show")
    sel = " .it[data-grp] .nm" if pop == "#gPop" else " .it[data-cat] .nm"
    return pg.locator(pop + sel).all_inner_texts()

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    pg = b.new_page(viewport={"width":1280,"height":900}); pg.on("pageerror", lambda e: errors.append(str(e)))
    dialogs = []; pg.on("dialog", lambda d: (dialogs.append(1), d.dismiss()))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(400)
    hdr = lambda: pg.locator("#grpName").inner_text()
    names = lambda: pg.evaluate("JSON.parse(localStorage.getItem('postit-gruppi')).map(g => g.name)")
    rows = lambda: pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => (r.classList.contains('on') ? '*' : '') + r.querySelector('.vbtn').textContent)")
    gruppi = lambda: righe(pg, "#gPop")
    def chip(n):
        piu()                                   # le righe stanno nel pannello: lo apro se serve
        return pg.locator("#gPop .it", has=pg.locator(".nm", has_text=n))
    def apriVista(nome):
        piu()
        if pg.locator("#gPop [data-add]", has_text=nome).count(): return
        for i in range(pg.locator("#gPop .it.vg").count()):
            pg.locator("#gPop .it.vg").nth(i).click(); pg.wait_for_timeout(200)
            if pg.locator("#gPop [data-add]", has_text=nome).count(): return
    def piu():
        if pg.locator("#gPop.show").count(): return
        pg.wait_for_timeout(330); pg.locator("#gchips .chip").click(); pg.wait_for_selector("#gPop.show")
    def viste():
        pg.wait_for_timeout(330); pg.click("#viewBtn"); pg.wait_for_selector("#vPop.show")
    check(f"ogni gruppo con post-it ha la sua vista, niente Generale vuoto: {rows()} {names()}", rows() == ["*Gergo di progetto", "Basi tech", "Casa"] and "Generale" not in names())
    # i gruppi stanno nella loro riga, non in un menu sotto il titolo della vista
    check(f"la riga mostra i gruppi di questa vista: {gruppi()}", gruppi() == ["Gergo di progetto"])
    # la × di una categoria: la domanda e i suoi due pulsanti (qui la vista ha un
    # gruppo solo, che e' quando le categorie si possono eliminare)
    pg.locator("#chips .chip").first.click(); pg.wait_for_selector("#cPop.show"); pg.wait_for_timeout(250)
    xcat = pg.locator("#cPop [data-delcat]")
    nomecat = xcat.first.evaluate("e => e.closest('button').querySelector('.nm').textContent")
    xcat.first.click(); pg.wait_for_timeout(300)
    check(f"categoria: «{pg.locator('#confQ').inner_text()}» {pg.locator('#conf button').all_inner_texts()}",
          pg.locator("#confQ").inner_text() == "Eliminare «" + nomecat + "»?"
          and pg.locator("#conf button").all_inner_texts() == ["Annulla", "Sì, elimina"])
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    check("Escape chiude la domanda e la categoria resta",
          pg.locator("#conf").is_hidden() and pg.locator("#cPop [data-delcat]").count() == xcat.count())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)

    piu()
    others = pg.locator("#gPop .it.vg .nm").all_inner_texts()
    check(f"«aggiungi gruppo» offre le altre viste, da aprire: {others}", sorted(others) == ["Basi tech", "Casa"])
    pg.screenshot(path=R + "/tests/shots/90_piu_gruppi.png")
    apriVista("Casa")
    check("aperta la vista, dentro c'e' il suo gruppo", pg.locator("#gPop [data-add]", has_text="Casa").count() == 1)
    pg.locator("#gPop [data-add]", has_text="Casa").click(); pg.wait_for_timeout(300)
    check(f"aggiunto Casa: '{hdr()}' {gruppi()}", hdr() == "Gergo di progetto + Casa" and gruppi() == ["Gergo di progetto", "Casa"])
    # due clic sul nome: rinomina
    chip("Casa").locator(".nm").dblclick(); pg.wait_for_timeout(200)
    pg.keyboard.press("Control+a"); pg.keyboard.type("Casa mia"); pg.keyboard.press("Enter"); pg.wait_for_timeout(300)
    check(f"rinominato ovunque: {names()} {rows()}", "Casa mia" in names() and rows()[2] == "Casa mia")
    chip("Gergo").locator(".nm").dblclick(); pg.wait_for_timeout(200)
    pg.keyboard.type("XXX"); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    check(f"Esc annulla la rinomina: {names()}", "Gergo di progetto" in names())
    # la x: Casa mia vive anche nella sua vista, quindi la x la toglie solo da qui
    chip("Casa mia").locator(".x").click(); pg.wait_for_timeout(300)
    check(f"anche togliere dalla vista chiede conferma: «{pg.locator('#confQ').inner_text()}» {pg.locator('#conf button').all_inner_texts()}",
          pg.locator("#confQ").inner_text() == "Eliminare «Casa mia» da questa vista?"
          and pg.locator("#conf button").all_inner_texts() == ["Annulla", "Sì, togli"])
    pg.locator("#confSi").click(); pg.wait_for_timeout(400)
    check(f"la x toglie dalla vista e lo dice: '{pg.locator('#toast').inner_text()}'",
          pg.locator("#toast").inner_text() == "«Casa mia» tolto da questa vista")
    check(f"il gruppo resta al mondo: '{hdr()}' {names()} {rows()}",
          hdr() == "Gergo di progetto" and "Casa mia" in names() and "Casa mia" in rows()[2])
    piu()
    apriVista("Casa mia")
    check("e si rimette da «aggiungi gruppo»", pg.locator("#gPop [data-add] .nm", has_text="Casa mia").count() == 1)
    pg.keyboard.press("Escape")
    # Gergo sta solo qui: toglierlo lo farebbe sparire, quindi la x chiede conferma
    pg.wait_for_timeout(330)
    chip("Gergo").locator(".x").click(); pg.wait_for_timeout(300)
    t = pg.locator("#confQ").inner_text() if pg.locator("#conf:not([hidden])").count() else ""
    check(f"gruppo solo qui: la x chiede conferma, '{t}' {pg.locator('#conf button').all_inner_texts()}",
          t == "Eliminare definitivamente «Gergo di progetto»?"
          and pg.locator("#conf button").all_inner_texts() == ["Annulla", "Sì, elimina"])
    pg.screenshot(path=R + "/tests/shots/92_x_gruppo.png")
    pg.locator("#confNo").click(); pg.wait_for_timeout(300)
    check("e se dici Annulla non succede niente", "Gergo di progetto" in names() and pg.locator("#conf").is_hidden())
    # la stessa domanda, con gli stessi due pulsanti, anche per le categorie e
    # per gli stick: buttare via una cosa ha una faccia sola in tutta l'app
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    titolo = "DA BUTTARE"
    pg.click("#addBtn"); pg.fill("#fk", titolo); pg.click("#fSave"); pg.wait_for_timeout(500)
    uno = pg.locator("#grid > .card", has=pg.locator(".k", has_text=titolo)).first
    uno.locator("[data-a=del]").click(); pg.wait_for_timeout(300)
    check(f"stick: «{pg.locator('#confQ').inner_text()}»",
          pg.locator("#confQ").inner_text() == "Eliminare «" + titolo + "»?")
    pg.screenshot(path=R + "/tests/shots/93_conferma_stick.png")
    pg.locator("#confNo").click(); pg.wait_for_timeout(300)
    check("Annulla lo lascia dov'e'", pg.locator("#grid > .card .k", has_text=titolo).count() == 1)
    uno.locator("[data-a=del]").click(); pg.wait_for_timeout(250)
    pg.locator("#confSi").click(); pg.wait_for_timeout(400)
    check("«Sì, elimina» lo toglie", pg.locator("#grid > .card .k", has_text=titolo).count() == 0)

    # nuovo gruppo: entra in questa vista
    piu(); pg.locator("#gPop [data-new]").click(); pg.keyboard.type("Palestra"); pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
    check(f"nuovo gruppo in questa vista: {gruppi()}", gruppi() == ["Gergo di progetto", "Palestra"])
    # elimina la vista: avvisa dei gruppi che ci sono solo lì
    viste(); pg.locator("#vlist .vrow.on [data-vdel]").click()
    t = pg.locator("#mTxt").inner_text()
    check(f"elimina vista: '{t}'", "Gergo di progetto, Palestra ci sono solo qui" in t and "35 stick" in t)
    pg.keyboard.press("Escape")
    check("nessuna finestra del browser", not dialogs)

    # ---- «Inoltra»: mandare uno stick in un altro gruppo, spostandolo o copiandolo ----
    ctx2 = b.new_context(viewport={"width": 1280, "height": 900})
    p2 = ctx2.new_page(); p2.on("pageerror", lambda e: errors.append("inoltra: " + str(e)))
    p2.goto("file://" + R + "/app/stick-note.html?lingua=it"); p2.wait_for_timeout(500)
    miei2 = lambda: p2.evaluate("JSON.parse(localStorage.getItem('postit-miei'))")
    grp2 = lambda nome: p2.evaluate("JSON.parse(localStorage.getItem('postit-gruppi')).filter(g => g.name === '%s')[0].id" % nome)
    # il modulo dello stick offre i gruppi di questa vista: per portarlo fuori
    # si taglia e si incolla nella vista dove lo vuoi
    p2.click("#addBtn"); p2.wait_for_timeout(300)
    opts = p2.locator("#fg option").all_inner_texts()
    check(f"il modulo offre i gruppi della vista, non tutti: {opts}",
          opts == ["Gergo di progetto", "+ Nuovo gruppo…"])
    p2.click("#fCancel"); p2.wait_for_timeout(200)
    def vaiIn(nome):
        p2.keyboard.press("Escape"); p2.wait_for_timeout(330)
        p2.click("#viewBtn"); p2.wait_for_selector("#vPop.show")
        p2.locator("#vlist [data-vsw]", has_text=nome).first.click(); p2.wait_for_timeout(400)
    p2.locator("#grid > .card").first.click(); p2.wait_for_timeout(300)
    titolo = p2.locator("#grid > .card.open .k").first.inner_text()
    check("lo stick aperto ha copia e taglia",
          p2.locator('#grid > .card.open [data-a="copia"]').count() == 1
          and p2.locator('#grid > .card.open [data-a="taglia"]').count() == 1)
    p2.locator('#grid > .card.open [data-a="taglia"]').click(); p2.wait_for_timeout(300)
    check(f"tagliato: lo stick resta li' smorto e il messaggio dice come si incolla «{p2.locator('#toast').inner_text()}»",
          p2.locator("#grid > .card.tagliato").count() == 1
          and "Ctrl+V" in p2.locator("#toast").inner_text())
    p2.screenshot(path=R + "/tests/shots/92_taglia.png")
    vaiIn("Basi tech")
    p2.keyboard.press("Control+v"); p2.wait_for_timeout(500)
    dentro = [m for m in miei2() if m["k"] == titolo]
    # incollare porta qui il GRUPPO dello stick: lo stick resta suo, con la sua
    # categoria, e la vista si prende la colonna da cui viene
    check(f"Ctrl+V porta qui il gruppo, e lo stick resta dov'era di casa ({len(dentro)} stick con quel nome)",
          len(dentro) == 1 and dentro[0]["grp"] == grp2("Gergo di progetto"))
    check(f"e lo dice: '{p2.locator('#toast').inner_text()}'",
          p2.locator("#toast").inner_text() == "«Gergo di progetto» arriva in questa vista")
    check(f"la vista adesso ha tutti e due i gruppi: '{p2.locator('#grpName').inner_text()}'",
          p2.locator("#grpName").inner_text() == "Basi tech + Gergo di progetto"
          and p2.locator("#grid > .card .k", has_text=titolo).count() == 1)
    # la copia col tasto destro: lo stesso stick in due posti
    p2.locator("#grid > .card").first.click(); p2.wait_for_timeout(300)
    t2 = p2.locator("#grid > .card.open .k").first.inner_text()
    suo = [m for m in miei2() if m["k"] == t2][0]["grp"]       # il gruppo di casa sua
    p2.locator('#grid > .card.open [data-a="copia"]').click(); p2.wait_for_timeout(300)
    check("copiato: nessuno stick smorto, non l'hai tolto da nessuna parte",
          p2.locator("#grid > .card.tagliato").count() == 0)
    vaiIn("Casa")
    p2.locator("#grid").click(button="right"); p2.wait_for_timeout(300)
    check(f"il tasto destro offre «{p2.locator('.pop.ctx.show .nm').inner_text()}»",
          p2.locator(".pop.ctx.show .it").count() == 1)
    p2.screenshot(path=R + "/tests/shots/92_incolla.png")
    p2.locator(".pop.ctx .it").click(); p2.wait_for_timeout(500)
    copie = [m for m in miei2() if m["k"] == t2]
    check(f"incollata la copia: «{t2}» in due, nello stesso gruppo",
          len(copie) == 2 and all(m["grp"] == suo for m in copie)
          and len(set(m["id"] for m in copie)) == 2)
    check(f"e il gruppo e' arrivato anche qui: '{p2.locator('#grpName').inner_text()}'",
          "+" in p2.locator("#grpName").inner_text())
    check("e il menu del tasto destro si chiude", p2.locator(".pop.ctx.show").count() == 0)
    check(f"e si vedono tutte e due qui: {p2.locator('#grid > .card .k', has_text=t2).count()}",
          p2.locator("#grid > .card .k", has_text=t2).count() == 2)
    # col lucchetto chiuso non si incolla
    p2.locator("#grid > .card").first.click(); p2.wait_for_timeout(250)
    p2.locator('#grid > .card.open [data-a="copia"]').click(); p2.wait_for_timeout(300)
    p2.click("#lockBtn"); p2.wait_for_timeout(300)
    quanti = len(miei2())
    p2.keyboard.press("Control+v"); p2.wait_for_timeout(400)
    check(f"vista bloccata: non incolla e lo dice «{p2.locator('#toast').inner_text()}»",
          len(miei2()) == quanti and p2.locator("#toast").inner_text() == "Sblocca la vista per interagire con il piano")
    p2.click("#lockBtn"); p2.wait_for_timeout(300)
    ctx2.close()
    b.close()
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":375,"height":740}, is_mobile=True, has_touch=True, device_scale_factor=2)
    pg = ctx.new_page(); pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(400)
    pg.click("#viewBtn"); pg.wait_for_selector("#vPop.show"); pg.wait_for_timeout(200)
    pg.screenshot(path=R + "/tests/shots/91_viste_tel.png")
    bb = pg.locator("#vPop").bounding_box()
    check("telefono: il pannello delle viste sta nello schermo", bb["x"] + bb["width"] <= 375)
    pg.keyboard.press("Escape"); pg.locator("#gchips .chip").click(); pg.wait_for_selector("#gPop.show"); pg.wait_for_timeout(200)
    bb = pg.locator("#gPop").bounding_box()
    check("telefono: anche il pannellino del «+»", bb["x"] + bb["width"] <= 375)
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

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
def titoli(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(e => e.textContent)")
def chip(pg, t): return pg.locator("#azioni .chip").nth(0 if t == "Annulla" else 1)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def nuovo(pg, k, t=""):
    pg.click("#addBtn"); pg.wait_for_timeout(200)
    pg.fill("#fk", k); pg.fill("#ft", t or ("testo di " + k))
    pg.click("#fSave"); pg.wait_for_timeout(300)

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("file://" + R + "/app/stick-note.html"); pg.wait_for_timeout(600)

    # appena arrivato non c'è niente da annullare: il primo avvio non è una tua mossa
    check("appena aperta, «Annulla» è spento", chip(pg, "Annulla").is_disabled() and chip(pg, "Avanti").is_disabled())
    nuovo(pg, "Alfa"); nuovo(pg, "Beta"); nuovo(pg, "Gamma")
    check("fatti tre stick", all(k in titoli(pg) for k in ["Alfa", "Beta", "Gamma"]))
    check("ora «Annulla» si accende", not chip(pg, "Annulla").is_disabled() and chip(pg, "Avanti").is_disabled())

    # cancello Beta
    card(pg, "Beta").click(); pg.wait_for_timeout(200)
    card(pg, "Beta").locator("[data-a=del]").click(); pg.wait_for_timeout(120)
    card(pg, "Beta").locator("[data-a=del]").click(); pg.wait_for_timeout(350)
    senza = pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)")
    check("Beta cancellato", "Beta" not in senza)

    # anche un filtro è una mossa: «Annulla» lo spegne
    def filtro(pg):
        return " ".join(pg.locator("#chips .chip .nm").inner_text().split())
    def spuntaCat(pg, nome):
        if not pg.locator("#cPop.show").count():
            pg.locator("#chips .chip").click(); pg.wait_for_selector("#cPop.show")
        pg.locator("#cPop .it", has=pg.locator(".nm", has_text=nome)).first.click(); pg.wait_for_timeout(300)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200)

    spuntaCat(pg, "Nota")
    atteso = filtro(pg)
    check(f"tolta la spunta a una categoria ({atteso})", atteso.startswith("Categorie: ") and atteso != "Categorie: Nota")
    chip(pg, "Annulla").click(); pg.wait_for_timeout(400)
    check(f"«Annulla» la rimette ({filtro(pg)})", filtro(pg) == "Categorie")
    chip(pg, "Avanti").click(); pg.wait_for_timeout(400)
    check(f"«Avanti» la ritoglie ({filtro(pg)})", filtro(pg) == atteso)
    chip(pg, "Annulla").click(); pg.wait_for_timeout(400)

    # un altro «Annulla» e si torna ai dati: Beta
    chip(pg, "Annulla").click(); pg.wait_for_timeout(400)
    con = pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)")
    check(f"un altro «Annulla» rimette Beta ({len(senza)} → {len(con)})", "Beta" in con)
    chip(pg, "Avanti").click(); pg.wait_for_timeout(400)
    check("«Avanti» lo ricancella", "Beta" not in pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)"))
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(400)
    check("Ctrl+Z fa la stessa cosa", "Beta" in pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)"))

    # un gruppo intero, coi suoi stick dentro
    pg.locator("#gchips .chip").click(); pg.wait_for_selector("#gPop.show")
    pg.locator("#gPop [data-new]").click(); pg.wait_for_timeout(200)
    pg.keyboard.type("Prove"); pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
    gruppi = righe(pg, "#gPop")
    check(f"gruppo nuovo: {gruppi}", "Prove" in gruppi)
    chip(pg, "Annulla").click(); pg.wait_for_timeout(400)
    gruppi = righe(pg, "#gPop")
    check(f"«Annulla» se lo riprende: {gruppi}", "Prove" not in gruppi)

    # il testo di uno stick
    card(pg, "Alfa").click(); pg.wait_for_timeout(200)
    card(pg, "Alfa").locator("[data-a=edit]").click(); pg.wait_for_timeout(300)
    pg.fill("#ft", "tutto un altro testo"); pg.click("#fSave"); pg.wait_for_timeout(400)
    def testoAlfa(): return pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).find(m => m.k === 'Alfa').t")
    check(f"cambiato il testo di Alfa: '{testoAlfa()}'", testoAlfa() == "tutto un altro testo")
    chip(pg, "Annulla").click(); pg.wait_for_timeout(400)
    check(f"«Annulla» rimette quello di prima: '{testoAlfa()}'", testoAlfa() == "testo di Alfa")

    # una vista intera
    def nviste(): return len(pg.evaluate("JSON.parse(localStorage.getItem('postit-viste') || '[]')"))
    v0 = nviste()
    pg.click("#viewBtn"); pg.wait_for_selector("#vPop.show")
    pg.click("#newViewBtn"); pg.wait_for_timeout(500)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    check(f"vista nuova ({v0} → {nviste()})", nviste() == v0 + 1)
    chip(pg, "Annulla").click(); pg.wait_for_timeout(500)
    check(f"«Annulla» se la riprende ({nviste()})", nviste() == v0)

    # un gruppo intero, coi suoi stick dentro: è la cosa che prima non tornava più
    def quanti(): return len(pg.evaluate("JSON.parse(localStorage.getItem('postit-miei') || '[]')"))
    def gruppi(): return len(pg.evaluate("JSON.parse(localStorage.getItem('postit-gruppi') || '[]')"))
    pieno, gr0 = quanti(), gruppi()
    if not pg.locator("#gPop.show").count():
        pg.locator("#gchips .chip").click(); pg.wait_for_selector("#gPop.show")
    pg.locator("#gPop .it", has=pg.locator(".nm", has_text="Gergo")).locator(".x").click(); pg.wait_for_timeout(300)
    check("la × su un gruppo che vive solo qui chiede conferma", pg.locator("#gPop .it.armed").count() == 1)
    pg.locator("#gPop .it.armed").click(); pg.wait_for_timeout(600)
    check(f"eliminato il gruppo se ne vanno anche i suoi stick ({pieno} → {quanti()})",
          gruppi() == gr0 - 1 and quanti() < pieno - 20)
    chip(pg, "Annulla").click(); pg.wait_for_timeout(600)
    check(f"«Annulla» rimette il gruppo e tutti i suoi stick ({quanti()})",
          gruppi() == gr0 and quanti() == pieno and
          "Gergo di progetto" in righe(pg, "#gPop"))

    # dove stanno e quanto sono grandi: anche quello e' una mossa
    c = card(pg, "Alfa"); c.scroll_into_view_if_needed(); c.click(); pg.wait_for_timeout(300)
    c.locator(".rz-x").wait_for(state="visible", timeout=5000)   # la maniglia nasce con l'apertura
    largo0 = c.bounding_box()["width"]
    h = c.locator(".rz-x").bounding_box()
    pg.mouse.move(h["x"] + 2, h["y"] + 40); pg.mouse.down()
    pg.mouse.move(h["x"] + 260, h["y"] + 40, steps=10); pg.mouse.up(); pg.wait_for_timeout(400)
    largo1 = card(pg, "Alfa").bounding_box()["width"]
    check(f"allargato lo stick ({largo0:.0f} → {largo1:.0f})", largo1 > largo0 + 100)
    chip(pg, "Annulla").click(); pg.wait_for_timeout(500)
    check(f"«Annulla» lo rimette com'era ({card(pg, 'Alfa').bounding_box()['width']:.0f})",
          abs(card(pg, "Alfa").bounding_box()["width"] - largo0) < 3)
    check("e lo stick resta aperto: quello che guardi non torna indietro",
          "open" in card(pg, "Alfa").get_attribute("class"))
    chip(pg, "Avanti").click(); pg.wait_for_timeout(500)
    check(f"«Avanti» lo riallarga ({card(pg, 'Alfa').bounding_box()['width']:.0f})",
          card(pg, "Alfa").bounding_box()["width"] > largo0 + 100)

    # la pila sta in memoria: un ricaricamento la azzera, e lo dice
    pg.reload(); pg.wait_for_timeout(700)
    check("dopo un ricaricamento non c'è più niente da annullare",
          chip(pg, "Annulla").is_disabled() and chip(pg, "Avanti").is_disabled())
    check("ma la bacheca è quella giusta", "Beta" in titoli(pg) and "Prove" not in righe(pg, "#gPop"))
    ctx.close(); b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

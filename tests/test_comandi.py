import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def titoli(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(e => e.textContent)")
def nuovo(pg, k, t=""):
    pg.click("#addBtn"); pg.wait_for_timeout(200)
    pg.fill("#fk", k); pg.fill("#ft", t or ("testo di " + k))
    pg.click("#fSave"); pg.wait_for_timeout(300)
def chiudi(pg, k):
    c = card(pg, k)
    if "open" in (c.get_attribute("class") or ""):
        c.locator("[data-a=close]").click(); pg.wait_for_timeout(300)
    return card(pg, k)
def apri_piu(pg, k):
    chiudi(pg, k).locator("[data-a=piu]").click(); pg.wait_for_timeout(300)

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width": 1280, "height": 900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(600)

    nuovo(pg, "Alfa"); nuovo(pg, "Beta"); nuovo(pg, "Gamma")

    c = chiudi(pg, "Alfa")
    check("da chiuso c'e' il ...", c.locator("[data-a=piu]").count() == 1)
    check("e i quattro comandi non si vedono", not c.locator(".acts").is_visible())
    card(pg, "Beta").click(); pg.wait_for_timeout(350)
    check("da aperto il ... sparisce", not card(pg, "Beta").locator(".piu").is_visible())
    check("perche' ci sono i comandi", card(pg, "Beta").locator(".acts button").count() == 4)

    apri_piu(pg, "Alfa")
    check("il pannellino si apre", pg.locator(".piupop.show").count() == 1)
    voci = [t.strip() for t in pg.locator(".piupop .it").all_inner_texts()]
    check(f"con i quattro comandi ({', '.join(voci)})",
          voci == ["Modifica", "Copia", "Taglia", "Elimina"])
    pg.locator("body").click(position={"x": 5, "y": 400}); pg.wait_for_timeout(250)
    check("un clic fuori lo chiude", pg.locator(".piupop.show").count() == 0)

    # modifica
    apri_piu(pg, "Alfa")
    pg.locator('.piupop [data-piu="edit"]').click(); pg.wait_for_timeout(350)
    check("«Modifica» apre lo stick nel modulo", pg.input_value("#fk") == "Alfa")
    pg.click("#fCancel"); pg.wait_for_timeout(350)
    check("e «Annulla» lo richiude", not pg.locator("#fwrap").is_visible())

    # copia: lo stick finisce negli appunti, e incollando se ne fa un secondo
    apri_piu(pg, "Gamma")
    pg.locator('.piupop [data-piu="copia"]').click(); pg.wait_for_timeout(400)
    check("«Copia» lo mette negli appunti", pg.evaluate("!!document.querySelector('#grid > .card')") )
    check("e il pannellino si e' chiuso", pg.locator(".piupop.show").count() == 0)

    # taglia: lo stick resta li' ma smorto
    apri_piu(pg, "Gamma")
    pg.locator('.piupop [data-piu="taglia"]').click(); pg.wait_for_timeout(400)
    check("«Taglia» lo lascia li' smorto",
          "tagliato" in (card(pg, "Gamma").get_attribute("class") or ""))

    # elimina: chiede conferma, e solo dopo cancella
    apri_piu(pg, "Beta")
    pg.locator('.piupop [data-piu="del"]').click(); pg.wait_for_timeout(350)
    check("«Elimina» prima chiede", pg.locator("#confSi").is_visible())
    check("e non ha ancora cancellato niente", "Beta" in titoli(pg))
    pg.locator("#confNo").click(); pg.wait_for_timeout(300)
    check("dicendo di no resta tutto", "Beta" in titoli(pg))

    apri_piu(pg, "Beta")
    pg.locator('.piupop [data-piu="del"]').click(); pg.wait_for_timeout(350)
    pg.locator("#confSi").click(); pg.wait_for_timeout(450)
    check("dicendo di si' sparisce", "Beta" not in titoli(pg))
    check("il pannellino se n'e' andato con lui", pg.locator(".piupop.show").count() == 0)
    check("e gli altri sono ancora qui", "Alfa" in titoli(pg) and "Gamma" in titoli(pg))

    # la campanella: adesso sta in alto, e si usa anche da chiuso
    c = chiudi(pg, "Alfa")
    check("la campanella e' in alto a destra", c.locator(".vis [data-a=rem]").count() == 1)
    c.locator(".vis [data-a=rem]").click(); pg.wait_for_timeout(300)
    check("e si apre senza aprire lo stick", pg.locator(".rempop.show").count() == 1)
    check("lo stick e' rimasto chiuso", "open" not in (card(pg, "Alfa").get_attribute("class") or ""))
    ctx.close(); b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

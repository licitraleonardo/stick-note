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
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(300)
    card(pg, "CR").click(); pg.wait_for_timeout(200)
    c = card(pg, "CR"); cb = c.bounding_box(); ab = c.locator(".acts").bounding_box()
    check(f"icone in basso a destra ({ab['x'] + ab['width']:.0f}/{cb['x'] + cb['width']:.0f}, {ab['y'] + ab['height']:.0f}/{cb['y'] + cb['height']:.0f})", cb["x"] + cb["width"] - (ab["x"] + ab["width"]) < 20 and cb["y"] + cb["height"] - (ab["y"] + ab["height"]) < 20)
    # quattro in basso: modifica, copia, taglia, elimina. La campanella e' salita
    # in alto con l'occhio, perche' il promemoria lo guardi senza aprire lo stick
    check("niente testo nei pulsanti", c.locator(".acts").inner_text().strip() == "" and c.locator(".acts button svg").count() == 4)
    check("la campanella sta in alto con l'occhio",
          c.locator(".vis [data-a=rem]").count() == 1 and c.locator(".acts [data-a=rem]").count() == 0)
    # anche i comandi in basso se ne vanno quando il mouse non e' sullo stick
    opa = lambda: c.locator(".acts").evaluate("e => getComputedStyle(e).opacity")
    c.hover(); pg.wait_for_timeout(250); sopra = opa()
    alto = c.locator(".acts").bounding_box()["height"]
    pg.locator("header").hover(); pg.wait_for_timeout(1400)
    check(f"i comandi in basso vanno via senza mouse ({sopra} → {opa()}) tenendosi il posto ({alto:.0f} px)",
          sopra == "1" and opa() == "0" and abs(c.locator(".acts").bounding_box()["height"] - alto) < 1)
    vb = c.locator(".vis").bounding_box()
    # tre da aperto: campanella, occhio, rimpicciolisci. Da chiuso due, perche'
    # "chiudi" su uno stick gia' chiuso non farebbe niente
    check(f"campanella, occhio e rimpicciolisci in alto a destra, la puntina a sinistra ({vb['x'] + vb['width']:.0f}/{cb['x'] + cb['width']:.0f})",
          c.locator(".vis button svg").count() == 3 and c.locator(".fix button svg").count() == 1
          and c.locator(".fix").bounding_box()["x"] < cb["x"] + cb["width"] / 2 and cb["x"] + cb["width"] - (vb["x"] + vb["width"]) < 20 and vb["y"] - cb["y"] < 20)
    c.locator(".vis [data-a=close]").click(); pg.wait_for_timeout(150)
    check("chiudi: torna piccolo", "open" not in card(pg, "CR").get_attribute("class"))
    check("e da chiuso restano campanella e occhio",
          card(pg, "CR").locator(".vis button svg").count() == 2
          and card(pg, "CR").locator(".vis [data-a=close]").count() == 0)
    card(pg, "CR").click(); card(pg, "CR").locator("[data-a=edit]").click(); pg.wait_for_timeout(150)
    check("matita: apre la modifica", pg.locator("#form").is_visible() and pg.locator("#fk").input_value() == "CR")
    pg.click("#fCancel"); pg.wait_for_timeout(150)
    # l'occhiolino: lo stick sopra tutto il resto, da guardare e basta
    card(pg, "CR").locator("[data-a=focus]").click(); pg.wait_for_timeout(300)
    check(f"occhio: il focus si apre su '{pg.locator('#focCard .k').inner_text()}'",
          not pg.locator("#foc").is_hidden() and pg.locator("#focCard .k").inner_text() == "CR")
    check("e non si modifica: niente matita, niente cestino",
          pg.locator("#focCard [data-a]").count() == 0 and pg.locator("#focCard .cp").count() > 0)
    copre = pg.evaluate("""(() => {
      const r = document.querySelector('#focCard').getBoundingClientRect();
      const e = document.elementFromPoint(r.left - 40, r.top + 20);
      return e && e.closest('#foc') ? 'il fondale' : (e ? e.className : '');
    })()""")
    check(f"la bacheca dietro non si tocca: sotto il dito c'è {copre}", copre == "il fondale")
    titolo = pg.locator("#focCard .k").inner_text()
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(250)
    check(f"freccia destra: passa allo stick dopo ({pg.locator('#focCard .k').inner_text()})",
          pg.locator("#focCard .k").inner_text() != titolo)
    pg.keyboard.press("ArrowLeft"); pg.wait_for_timeout(250)
    check("freccia sinistra: torna indietro", pg.locator("#focCard .k").inner_text() == titolo)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    check("Escape chiude il focus", pg.locator("#foc").is_hidden())
    card(pg, "CR").locator("[data-a=del]").click(); pg.wait_for_timeout(250)
    check(f"cestino: chiede conferma '{pg.locator('#confQ').inner_text()}' {pg.locator('#conf button').all_inner_texts()}",
          pg.locator("#confQ").inner_text() == "Eliminare «CR»?"
          and pg.locator("#conf button").all_inner_texts() == ["Annulla", "Sì, elimina"])
    pg.locator("#confSi").click(); pg.wait_for_timeout(250)
    check("«Sì, elimina»: eliminato", "CR" not in pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(k => k.textContent)"))
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
import json
from playwright.sync_api import sync_playwright
results, errors = [], []
def voceMenu(pg, m):
    """I comandi della bacheca stanno nel menu ⋯, non più uno per uno nella barra."""
    pg.click("#menuBtn"); pg.wait_for_timeout(200); pg.click("#menu [data-m=" + m + "]")

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def rows(pg): return pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => (r.classList.contains('on') ? '*' : '') + r.querySelector('#grpName, .vbtn').textContent)")
def ids(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card')].map(c => c.querySelector('.k').textContent)")
def gchips(pg): return pg.evaluate("[...document.querySelectorAll('#gchips .chip')].map(c => c.textContent.replace('×', ''))")
def cchips(pg): return pg.evaluate("[...document.querySelectorAll('#chips .chip:not(.azione)')].map(c => c.textContent)")
def viste(pg):
    pg.keyboard.press("Escape"); pg.wait_for_timeout(350)
    pg.click("#viewBtn"); pg.wait_for_selector("#vPop.show")
def gov(pg, name):
    if pg.locator("#grpName").inner_text() == name: return
    viste(pg)
    pg.locator("#vlist [data-vsw]", has_text=name).first.click(); pg.wait_for_timeout(400)
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto("file://" + R + "/dist/stick-note.html"); pg.wait_for_timeout(800)
    check(f"primo avvio: nella barra solo la vista attiva, le altre nel pannello {rows(pg)}",
          pg.locator("#grpName").inner_text() == "Università – Privato"
          and rows(pg) == ["*Università – Privato", "Università – Costituzionale", "Tirocinio", "Casa"])
    check(f"filtro gruppi, col «+» in fondo: {gchips(pg)}",
          gchips(pg) == ["Gruppi32", "Diritto privato15", "Latino giuridico17", "+"] and cchips(pg)[0] == "Categorie32")
    check(f"ordine e aperti: {ids(pg)[:4]}", ids(pg)[:4] == ["Contratto", "Requisiti del contratto", "Pacta sunt servanda", "Fatto illecito"] and pg.locator("#grid > .card.open").count() == 2)
    pg.screenshot(path=R + "/tests/shots/p0_privato.png")
    # tutto su una riga: coi suoi undici chip di categoria la riga va a capo, e i
    # due blocchi si chiudono dal chevron sull'etichetta
    alto = pg.evaluate("Math.round(document.getElementById('grid').getBoundingClientRect().top)")
    pg.locator("#chips .chip .cv").first.click(); pg.wait_for_timeout(250)
    basso = pg.evaluate("Math.round(document.getElementById('grid').getBoundingClientRect().top)")
    check(f"chiuse le categorie resta l'etichetta: {cchips(pg)}", cchips(pg) == ["Categorie32"])
    check(f"e l'intestazione si accorcia ({alto} → {basso})", basso < alto - 30)
    pg.locator("#gchips .chip .cv").first.click(); pg.wait_for_timeout(250)
    check(f"e lo stesso i gruppi, col «+» che se ne va con loro: {gchips(pg)}", gchips(pg) == ["Gruppi32"])
    pg.locator("#gchips .chip .cv").first.click(); pg.locator("#chips .chip .cv").first.click(); pg.wait_for_timeout(250)
    check(f"riaperti, tornano tutti ({len(gchips(pg))} + {len(cchips(pg))})", len(gchips(pg)) == 4 and len(cchips(pg)) == 11)
    pg.locator("#gchips .chip", has_text="Latino giuridico").click(); pg.wait_for_timeout(200)
    check(f"solo Latino: {len(ids(pg))} post-it, categorie {cchips(pg)}", len(ids(pg)) == 17 and cchips(pg)[0] == "Categorie17" and len(cchips(pg)) == 5 and pg.locator("#grid .card .grp").count() == 0)
    pg.screenshot(path=R + "/tests/shots/p1_filtro_gruppo.png")
    pg.locator("#chips .chip", has_text="Processo").click(); pg.wait_for_timeout(150)
    check(f"gruppo + categoria: {ids(pg)}", len(ids(pg)) == 5 and "In dubio pro reo" in ids(pg))
    pg.click("#addBtn"); pg.wait_for_timeout(200)
    check(f"+ Stick nel gruppo e nella categoria accesi: '{pg.locator('#fg option:checked').inner_text()}' / '{pg.locator('#fc option:checked').inner_text()}'", pg.locator("#fg option:checked").inner_text() == "Latino giuridico" and pg.locator("#fc option:checked").inner_text() == "Processo")
    pg.fill("#fk", "Nemo iudex in causa sua"); pg.click("#fSave"); pg.wait_for_timeout(300)
    check("il post-it nuovo resta visibile con i filtri accesi", "Nemo iudex in causa sua" in ids(pg))
    pg.locator("#chips .chip", has_text="Contratti").click(); pg.wait_for_timeout(150)
    check(f"due categorie insieme: {len(ids(pg))} post-it", len(ids(pg)) == 10 and pg.locator("#chips .chip[aria-pressed=true]").count() == 2)
    gov(pg, "Tirocinio")
    check(f"Tirocinio: {gchips(pg)}", gchips(pg) == ["Gruppi29", "Tirocinio10", "Diritto penale9", "Casa10", "+"] and pg.locator("#gchips .chip[aria-pressed=true]").count() == 0)   # nessuna spunta = li vedi tutti
    pe = card(pg, "Pene sostitutive").bounding_box()
    check(f"Pene sostitutive aperto largo ({pe['width']:.0f}), Registro ore con il modello", pe["width"] > 700 and card(pg, "Registro ore").locator("pre").count() == 1)
    pg.screenshot(path=R + "/tests/shots/p2_tirocinio.png")
    # chiudi: torna piccolo; riapri: torna alla sua misura
    card(pg, "Pene sostitutive").locator("[data-a=close]").click(); pg.wait_for_timeout(200)
    sm = card(pg, "Pene sostitutive").bounding_box()
    check(f"chiuso: forma originale ({sm['width']:.0f}x{sm['height']:.0f}), senza maniglie", sm["width"] < 260 and sm["height"] < 160 and card(pg, "Pene sostitutive").locator(".rz").count() == 0)
    card(pg, "Pene sostitutive").click(); pg.wait_for_timeout(200)
    re_ = card(pg, "Pene sostitutive").bounding_box()
    check(f"riaperto alla sua misura ({re_['width']:.0f})", abs(re_["width"] - pe["width"]) < 2)
    # più gruppi e più categorie insieme
    pg.locator("#gchips .chip", has_text="Tirocinio").click(); pg.locator("#gchips .chip", has_text="Casa").click(); pg.wait_for_timeout(150)
    act = [t.replace("×", "") for t in pg.locator("#gchips .chip[aria-pressed=true]").all_inner_texts()]
    check(f"due gruppi insieme: {act}, {len(ids(pg))} post-it", act == ["Tirocinio10", "Casa10"] and len(ids(pg)) == 20)
    pg.locator("#chips .chip", has_text="Pene sostitutive").click(); pg.locator("#chips .chip", has_text="Ricette").click(); pg.wait_for_timeout(150)
    check(f"e due categorie: {ids(pg)}", sorted(ids(pg)) == sorted(["Pene sostitutive", "Lavoro di pubblica utilità", "Messa alla prova", "Carbonara", "Pasta e patate"]))
    pg.screenshot(path=R + "/tests/shots/p4_filtri_multipli.png")
    gov(pg, "Università – Privato"); gov(pg, "Tirocinio")
    check("tornando alla vista i filtri sono come li avevi lasciati", len(ids(pg)) == 5 and pg.locator("#gchips .chip[aria-pressed=true]").count() == 2)
    viste(pg); pg.locator("#vPop [data-vdup]").click(); pg.wait_for_timeout(300)
    check(f"Duplica copia anche i filtri ({len(ids(pg))} post-it)", len(ids(pg)) == 5)
    # le etichette «Gruppi» e «Categorie» non filtrano: aprono e chiudono il blocco
    pg.locator("#gchips .chip.etich").click(); pg.wait_for_timeout(200)
    check(f"«Gruppi» chiude il suo blocco, i filtri restano ({len(ids(pg))})",
          len(ids(pg)) == 5 and pg.locator("#gchips .chip[data-grp]").count() == 0)
    pg.locator("#gchips .chip.etich").click(); pg.wait_for_timeout(200)
    # per rivedere tutto si tolgono le spunte
    for _ in range(pg.locator("#gchips .chip[aria-pressed=true]").count()):
        pg.locator("#gchips .chip[aria-pressed=true]").first.click(); pg.wait_for_timeout(150)
    for _ in range(pg.locator("#chips .chip[aria-pressed=true]").count()):
        pg.locator("#chips .chip[aria-pressed=true]").first.click(); pg.wait_for_timeout(150)
    check(f"tolte le spunte si rivede tutto ({len(ids(pg))})", len(ids(pg)) == 29)
    gov(pg, "Tirocinio")
    # Casa sta in due viste: la x la toglie solo da questa
    pg.wait_for_timeout(350)
    pg.locator("#gchips .chip", has=pg.locator(".nm", has_text="Casa")).locator(".x").click(); pg.wait_for_timeout(400)
    check(f"Casa tolta solo da qui: '{pg.locator('#toast').inner_text()}', il gruppo resta",
          pg.locator("#toast").inner_text() == "«Casa» tolto da questa vista"
          and pg.evaluate("JSON.parse(localStorage.getItem('postit-gruppi')).some(g => g.name === 'Casa')"))
    # Tirocinio sta anche nella copia della vista, quindi anche lui se ne va solo da qui
    pg.locator("#gchips .chip", has=pg.locator(".nm", has_text="Tirocinio")).locator(".x").click(); pg.wait_for_timeout(400)
    check(f"e cosi' Tirocinio: {gchips(pg)}",
          pg.evaluate("JSON.parse(localStorage.getItem('postit-gruppi')).some(g => g.name === 'Tirocinio')"))
    gov(pg, "Università – Costituzionale")
    pg.wait_for_function("() => [...document.querySelectorAll('#grid img.im')].some(i => i.complete && i.naturalWidth > 0)", timeout=5000)
    check("piramide nel post-it Gerarchia delle fonti", card(pg, "Gerarchia delle fonti").locator("img.im").count() == 1)
    ctx.close()
    # i tuoi dati di adesso + caricamento dell'esempio
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("migr: " + str(e)))
    pg.goto("file://" + R + "/tests/fixtures/stick-note-v21.html"); pg.wait_for_timeout(500)
    pg.goto("file://" + R + "/dist/stick-note.html"); pg.wait_for_timeout(500)
    check(f"dati di prima: ogni gruppo con post-it ha una vista {rows(pg)}", rows(pg) == ["*Gergo di progetto", "Basi tech", "Casa"])
    with pg.expect_file_chooser() as fc: voceMenu(pg, "import")
    fc.value.set_files(R + "/dist/Stick Note esempio.json"); pg.wait_for_timeout(300)
    pg.locator("#mBtns button", has_text="Sostituisci tutto").click(); pg.wait_for_timeout(800)
    check(f"Stick Note esempio.json + Sostituisci tutto: {rows(pg)}", rows(pg) == ["*Università – Privato", "Università – Costituzionale", "Tirocinio", "Casa"])
    ctx.close()
    # copia per lei: stesso esempio, spazio suo
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("giur: " + str(e)))
    pg.goto("file://" + R + "/dist/stick-note.html"); pg.wait_for_timeout(500)
    pg.goto("file://" + R + "/dist/stick-note-giurisprudenza.html"); pg.wait_for_timeout(800)
    check(f"copia per lei: {rows(pg)}, dati separati", rows(pg) == ["*Università – Privato", "Università – Costituzionale", "Tirocinio", "Casa"] and pg.evaluate("localStorage.getItem('giurisprudenza:postit-viste') !== null"))
    ctx.close()
    # telefono
    ctx = b.new_context(viewport={"width":375,"height":740}, is_mobile=True, has_touch=True, device_scale_factor=2); pg = ctx.new_page()
    pg.goto("file://" + R + "/dist/stick-note.html"); pg.wait_for_timeout(800)
    pg.screenshot(path=R + "/tests/shots/p3_tel.png")
    check(f"telefono: filtri gruppi e «+» visibili, niente scroll orizzontale", pg.locator("#gchips .chip").count() == 4 and pg.evaluate("document.documentElement.scrollWidth") <= 375)
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
import json
sys.path.insert(0, os.path.join(R, "tests"))
import aiuti as A
from playwright.sync_api import sync_playwright
results, errors = [], []
def voceMenu(pg, m):
    """I comandi della bacheca stanno nel menu ⋯, non più uno per uno nella barra."""
    pg.click("#menuBtn"); pg.wait_for_timeout(200); pg.click("#menu [data-m=" + m + "]")

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def rows(pg): return pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => (r.classList.contains('on') ? '*' : '') + r.querySelector('#grpName, .vbtn').textContent)")
def ids(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card')].map(c => c.querySelector('.k').textContent)")
def apri(pg, pop):
    chip = "#gchips .chip" if pop == "#gPop" else "#chips .chip"
    if not pg.locator(pop + ".show").count():
        pg.wait_for_timeout(330); pg.locator(chip).click(); pg.wait_for_selector(pop + ".show")
def chiudi(pg):
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
def righe(pg, pop):
    apri(pg, pop)
    sel = " .it[data-grp] .nm" if pop == "#gPop" else " .it[data-cat] .nm"
    r = pg.locator(pop + sel).all_inner_texts(); chiudi(pg); return r
def spunta(pg, pop, nome):
    """Gira la spunta di una riga: spuntato = lo vedi."""
    apri(pg, pop)
    pg.locator(pop + " .it", has=pg.locator(".nm", has_text=nome)).first.click(); pg.wait_for_timeout(250)
    chiudi(pg)
def solo(pg, pop, nomi):
    """Lascia spuntati solo questi: toglie la spunta a tutti gli altri."""
    for n in [x for x in righe(pg, pop) if x not in nomi]:
        if n in spuntati(pg, pop): spunta(pg, pop, n)
    for n in nomi:
        if n not in spuntati(pg, pop): spunta(pg, pop, n)
def tutte(pg, pop):
    """Rimette tutte le spunte: si rivede tutto."""
    solo(pg, pop, righe(pg, pop))
def spuntati(pg, pop):
    apri(pg, pop); r = pg.locator(pop + " .it[aria-pressed=true] .nm").all_inner_texts(); chiudi(pg); return r
def etich(pg, pop):
    c = pg.locator("#gchips .chip" if pop == "#gPop" else "#chips .chip")
    return c.locator(".nm").inner_text() + " " + c.locator(".n").inner_text()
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
    pg.goto("file://" + R + "/dist/stick-note.html?lingua=it"); pg.wait_for_timeout(800)
    check(f"primo avvio: nella barra solo la vista attiva, le altre nel pannello {rows(pg)}",
          pg.locator("#grpName").inner_text() == "Università – Privato"
          and rows(pg) == ["*Università – Privato", "Università – Costituzionale", "Tirocinio", "Casa"])
    check(f"nella barra due chip soli: {etich(pg, '#gPop')} e {etich(pg, '#cPop')}",
          etich(pg, "#gPop") == "Gruppi 32" and etich(pg, "#cPop") == "Categorie 32")
    check(f"i gruppi stanno nel loro pannello, col «+ Nuovo gruppo» in fondo: {righe(pg, '#gPop')}",
          righe(pg, "#gPop")[:2] == ["Diritto privato", "Latino giuridico"])
    check(f"ordine e aperti: {ids(pg)[:4]}", ids(pg)[:4] == ["Contratto", "Requisiti del contratto", "Pacta sunt servanda", "Fatto illecito"] and pg.locator("#grid > .card.open").count() == 2)
    pg.screenshot(path=R + "/tests/shots/p0_privato.png")
    # con undici categorie, prima l'intestazione era una parete di pillole
    alto = pg.evaluate("Math.round(document.getElementById('grid').getBoundingClientRect().top)")
    check(f"l'intestazione sta in una riga sola ({alto} px)", alto < 110)
    check(f"e le categorie stanno nel pannello: {len(righe(pg, '#cPop'))}", len(righe(pg, "#cPop")) == 10)
    solo(pg, "#gPop", ["Latino giuridico"])
    check(f"solo Latino: {len(ids(pg))} post-it, {etich(pg, '#gPop')}",
          len(ids(pg)) == 17 and etich(pg, "#gPop") == "Gruppi: Latino giuridico 17"
          and len(righe(pg, "#cPop")) == 4 and pg.locator("#grid .card .grp").count() == 0)
    pg.screenshot(path=R + "/tests/shots/p1_filtro_gruppo.png")
    solo(pg, "#cPop", ["Processo"])
    check(f"gruppo + categoria: {ids(pg)}", len(ids(pg)) == 5 and "In dubio pro reo" in ids(pg))
    pg.click("#addBtn"); pg.wait_for_timeout(200)
    check(f"+ Stick nel gruppo e nella categoria accesi: '{pg.locator('#fg option:checked').inner_text()}' / '{pg.locator('#fc option:checked').inner_text()}'", pg.locator("#fg option:checked").inner_text() == "Latino giuridico" and pg.locator("#fc option:checked").inner_text() == "Processo")
    pg.fill("#fk", "Nemo iudex in causa sua"); pg.click("#fSave"); pg.wait_for_timeout(300)
    check("il post-it nuovo resta visibile con i filtri accesi", "Nemo iudex in causa sua" in ids(pg))
    solo(pg, "#cPop", ["Processo", "Contratti"])
    check(f"due categorie insieme: {len(ids(pg))} post-it", len(ids(pg)) == 10 and len(spuntati(pg, "#cPop")) == 2)
    gov(pg, "Tirocinio")
    check(f"Tirocinio: {righe(pg, '#gPop')}",
          righe(pg, "#gPop")[:3] == ["Tirocinio", "Diritto penale", "Casa"]
          and len(spuntati(pg, "#gPop")) == 3)   # vista nuova: tutti spuntati, li vedi tutti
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
    solo(pg, "#gPop", ["Tirocinio", "Casa"])
    act = spuntati(pg, "#gPop")
    check(f"due gruppi insieme: {act}, {len(ids(pg))} post-it", act == ["Tirocinio", "Casa"] and len(ids(pg)) == 20)
    solo(pg, "#cPop", ["Pene sostitutive", "Ricette"])
    check(f"e due categorie: {ids(pg)}", sorted(ids(pg)) == sorted(["Pene sostitutive", "Lavoro di pubblica utilità", "Messa alla prova", "Carbonara", "Pasta e patate"]))
    pg.screenshot(path=R + "/tests/shots/p4_filtri_multipli.png")
    gov(pg, "Università – Privato"); gov(pg, "Tirocinio")
    check("tornando alla vista i filtri sono come li avevi lasciati", len(ids(pg)) == 5 and len(spuntati(pg, "#gPop")) == 2)
    viste(pg); pg.locator("#vlist .vrow.on [data-vdup]").click(); pg.wait_for_timeout(300)
    check(f"Duplica copia anche i filtri ({len(ids(pg))} post-it)", len(ids(pg)) == 5)
    # l'etichetta apre e chiude il pannello, e dice cosa hai spuntato
    check(f"l'etichetta dice cosa è spuntato: {etich(pg, '#gPop')}",
          etich(pg, "#gPop") == "Gruppi: 2 spuntati 5" or etich(pg, "#gPop").startswith("Gruppi: Tirocinio, Casa"))
    # per rivedere tutto si rimettono le spunte
    tutte(pg, "#gPop"); tutte(pg, "#cPop")
    check(f"rimesse le spunte si rivede tutto ({len(ids(pg))})", len(ids(pg)) == 29)
    gov(pg, "Tirocinio")
    # Casa sta in due viste: la x la toglie solo da questa
    pg.wait_for_timeout(350)
    apri(pg, "#gPop")
    pg.locator("#gPop .it", has=pg.locator(".nm", has_text="Casa")).locator(".x").click(); pg.wait_for_timeout(300)
    pg.locator("#confSi").click(); pg.wait_for_timeout(400)     # la x chiede conferma
    check(f"Casa tolta solo da qui: '{pg.locator('#toast').inner_text()}', il gruppo resta",
          pg.locator("#toast").inner_text() == "«Casa» tolto da questa vista"
          and pg.evaluate("JSON.parse(localStorage.getItem('postit-gruppi')).some(g => g.name === 'Casa')"))
    # Tirocinio sta anche nella copia della vista, quindi anche lui se ne va solo da qui
    apri(pg, "#gPop")
    pg.locator("#gPop .it", has=pg.locator(".nm", has_text="Tirocinio")).locator(".x").click(); pg.wait_for_timeout(300)
    pg.locator("#confSi").click(); pg.wait_for_timeout(400)
    chiudi(pg)
    check(f"e cosi' Tirocinio: {righe(pg, '#gPop')}",
          pg.evaluate("JSON.parse(localStorage.getItem('postit-gruppi')).some(g => g.name === 'Tirocinio')"))
    gov(pg, "Università – Costituzionale")
    pg.wait_for_function("() => [...document.querySelectorAll('#grid img.im')].some(i => i.complete && i.naturalWidth > 0)", timeout=5000)
    check("piramide nel post-it Gerarchia delle fonti", card(pg, "Gerarchia delle fonti").locator("img.im").count() == 1)
    ctx.close()
    # i tuoi dati di adesso + caricamento dell'esempio
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("migr: " + str(e)))
    pg.goto("file://" + R + "/tests/fixtures/stick-note-v21.html?lingua=it"); pg.wait_for_timeout(500)
    pg.goto("file://" + R + "/dist/stick-note.html?lingua=it"); pg.wait_for_timeout(500)
    check(f"dati di prima: ogni gruppo con post-it ha una vista {rows(pg)}", rows(pg) == ["*Gergo di progetto", "Basi tech", "Casa"])
    A.lascia_file(pg, R + "/dist/Stick Note esempio.json"); pg.wait_for_timeout(400)
    pg.locator("#mBtns button", has_text="Sostituisci tutto").click(); pg.wait_for_timeout(800)
    check(f"Stick Note esempio.json + Sostituisci tutto: {rows(pg)}", rows(pg) == ["*Università – Privato", "Università – Costituzionale", "Tirocinio", "Casa"])
    ctx.close()
    # copia per lei: stesso esempio, spazio suo
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("giur: " + str(e)))
    pg.goto("file://" + R + "/dist/stick-note.html?lingua=it"); pg.wait_for_timeout(500)
    pg.goto("file://" + R + "/dist/stick-note-giurisprudenza.html?lingua=it"); pg.wait_for_timeout(800)
    check(f"copia per lei: {rows(pg)}, dati separati", rows(pg) == ["*Università – Privato", "Università – Costituzionale", "Tirocinio", "Casa"] and pg.evaluate("localStorage.getItem('giurisprudenza:postit-viste') !== null"))
    ctx.close()
    # telefono
    ctx = b.new_context(viewport={"width":375,"height":740}, is_mobile=True, has_touch=True, device_scale_factor=2); pg = ctx.new_page()
    pg.goto("file://" + R + "/dist/stick-note.html?lingua=it"); pg.wait_for_timeout(800)
    pg.screenshot(path=R + "/tests/shots/p3_tel.png")
    pg.tap("#gchips .chip"); pg.wait_for_selector("#gPop.show"); pg.wait_for_timeout(200)
    check(f"telefono: il pannello dei gruppi ci sta dentro, niente scroll orizzontale",
          pg.locator("#gPop .it").count() >= 3 and pg.evaluate("document.documentElement.scrollWidth") <= 375)
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

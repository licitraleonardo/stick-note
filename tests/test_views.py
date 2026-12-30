import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
import json, shutil, re, tempfile
TMP = tempfile.gettempdir()
sys.path.insert(0, os.path.join(R, "tests"))
import aiuti as A
from playwright.sync_api import sync_playwright
results, errors = [], []
def righe(pg, pop):
    """I gruppi e le categorie stanno nel loro pannello: lo apro e leggo le righe."""
    chip = "#gchips .chip" if pop == "#gPop" else "#chips .chip"
    if not pg.locator(pop + ".show").count():
        pg.wait_for_timeout(330); pg.locator(chip).click(); pg.wait_for_selector(pop + ".show")
    sel = " .it[data-grp] .nm" if pop == "#gPop" else " .it[data-cat] .nm"
    return pg.locator(pop + sel).all_inner_texts()

def voceMenu(pg, m):
    """I comandi della bacheca stanno nel menu ⋯, non più uno per uno nella barra."""
    pg.click("#menuBtn"); pg.wait_for_timeout(200); pg.click("#menu [data-m=" + m + "]")

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def rows(pg): return pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => (r.classList.contains('on') ? '*' : '') + r.querySelector('.vbtn').textContent)")
def nviews(pg): return len(json.loads(pg.evaluate('localStorage.getItem("postit-viste")')))
def menu(pg): pg.wait_for_timeout(330); pg.click("#viewBtn"); pg.wait_for_selector("#vPop.show")
def apriVista(pg, name):
    """I gruppi da aggiungere stanno sotto la vista in cui vivono: apro le viste
       finche' il gruppo non si vede."""
    if pg.locator("#gPop [data-add]", has_text=name).count(): return
    for i in range(pg.locator("#gPop .it.vg").count()):
        pg.locator("#gPop .it.vg").nth(i).click(); pg.wait_for_timeout(200)
        if pg.locator("#gPop [data-add]", has_text=name).count(): return
def add_grp(pg, name):
    if not pg.locator("#gPop").is_visible():
        pg.keyboard.press("Escape"); pg.wait_for_timeout(330)      # un pannello aperto coprirebbe la riga
        pg.locator("#gchips .chip").click(); pg.wait_for_selector("#gPop.show")
    apriVista(pg, name)
    pg.locator("#gPop [data-add]", has_text=name).first.click(); pg.wait_for_timeout(250)
def gov(pg, name):
    if pg.locator("#grpName").inner_text() == name: return
    menu(pg)
    pg.locator("#vlist [data-vsw]", has_text=name).first.click(); pg.wait_for_timeout(330)
def drag(pg, src, dst_y):
    bb = src.bounding_box(); pg.mouse.move(bb["x"] + 30, bb["y"] + bb["height"] / 2); pg.mouse.down()
    for k in range(1, 9): pg.mouse.move(bb["x"] + 30, bb["y"] + bb["height"] / 2 + (dst_y - bb["y"] - bb["height"] / 2) * k / 8); pg.wait_for_timeout(20)
    pg.mouse.up(); pg.wait_for_timeout(150)
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":1280,"height":900}, accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(400)
    hdr = lambda: pg.locator("#grpName").inner_text()
    # nella barra c'e' una riga sola: la vista che guardi. Il resto sta nel pannello
    check(f"partenza: la barra mostra solo la vista attiva, '{pg.locator('#grpName').inner_text()}'",
          pg.locator("#grpName").inner_text() == "Gergo di progetto" and not pg.locator("#vPop").is_visible())
    alto = pg.evaluate("Math.round(document.querySelector('.bar').getBoundingClientRect().height)")
    check(f"e l'intestazione sta in {alto} px (prima erano 240)", alto < 170)
    menu(pg)
    check(f"il pannello le elenca tutte: {rows(pg)}", rows(pg) == ["*Gergo di progetto", "Basi tech", "Casa"])
    # Il "+" non e' piu' una riga della pila: sta sotto la linea, da solo,
    # insieme a niente altro. Nella pila restano le viste e basta.
    righe = pg.evaluate("[...document.querySelectorAll('#vlist .vrow')].map(r => r.className)")
    check(f"nella pila ci sono solo le viste: {righe}",
          all("vnewrow" not in r for r in righe) and len(righe) == 3)
    check("e il + sta sotto la linea, da solo",
          pg.locator("#vact #newViewBtn").count() == 1 and
          pg.locator("#vact button").count() == 1)
    pg.keyboard.press("Escape")
    card(pg, "SAL").click()
    menu(pg); pg.click("#newViewBtn"); pg.wait_for_timeout(300)
    check(f"+ : la vista nuova nasce in fondo {rows(pg)}",
          rows(pg) == ["Gergo di progetto", "Basi tech", "Casa", "*Nuova vista"] and pg.locator("#grid > *").count() == 0)
    check("+ : si apre il pannellino dei gruppi da aggiungere",
          pg.locator("#gPop").is_visible() and pg.locator("#gPop .it.vg").count() == 3)
    pg.screenshot(path=R + "/tests/shots/n0_vista_vuota.png")
    add_grp(pg, "Basi tech"); add_grp(pg, "Casa"); pg.keyboard.press("Escape")
    check(f"la vista nuova ha i suoi gruppi: '{hdr()}'", hdr() == "Basi tech + Casa")
    card(pg, "MERGE").click()
    gov(pg, "Gergo di progetto")
    check("tornato alla prima: SAL ancora aperto", "open" in card(pg, "SAL").get_attribute("class"))
    gov(pg, "Basi tech + Casa")
    check("e alla nuova: MERGE aperto", "open" in card(pg, "MERGE").get_attribute("class"))
    # Duplica: copia esatta, poi indipendente
    gov(pg, "Gergo di progetto"); menu(pg); pg.locator("#vlist .vrow.on [data-vdup]").click()
    check(f"Duplica: copia subito sotto, SAL aperto {rows(pg)}", rows(pg)[:2] == ["Gergo di progetto", "*Gergo di progetto · 2"] and "open" in card(pg, "SAL").get_attribute("class"))
    add_grp(pg, "Casa"); pg.keyboard.press("Escape")
    check(f"la copia cambia: '{hdr()}'", hdr() == "Gergo di progetto + Casa")
    gov(pg, "Gergo di progetto")
    check(f"l'originale no: '{hdr()}' {rows(pg)}", hdr() == "Gergo di progetto" and pg.locator("#grid > .card").count() == 35)
    # … e trascinamento
    n = nviews(pg)
    menu(pg)
    check(f"il pannello le mostra tutte e {n}, senza il «…»", len(rows(pg)) == n)
    vid = lambda: pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => r.dataset.id)")
    before = vid(); last = pg.locator("#vlist .vrow[data-id]").last; first = pg.locator("#vlist .vrow[data-id]").first.bounding_box()
    drag(pg, last, first["y"] + 2); after = vid()
    check("trascinata l'ultima in cima", after[0] == before[-1] and after[1:] == before[:-1])
    pg.wait_for_timeout(400); pg.reload(); pg.wait_for_timeout(300)
    check("ordine salvato dopo il ricaricamento", vid() == after)
    # rinomina con doppio clic
    gov(pg, "Gergo di progetto")
    pg.dblclick("#viewBtn"); pg.wait_for_timeout(400)
    check(f"doppio clic: campo col nome '{pg.locator('#btitle .pin').input_value()}', pannello chiuso", pg.locator("#btitle .pin").input_value() == "Gergo di progetto" and not pg.locator("#vPop").is_visible())
    pg.keyboard.press("Control+a"); pg.keyboard.type("Riunioni"); pg.keyboard.press("Enter")
    check(f"rinominata: '{hdr()}'", hdr() == "Riunioni")
    pg.wait_for_timeout(400); pg.dblclick("#viewBtn"); pg.keyboard.type("XXX"); pg.keyboard.press("Escape")
    check(f"Esc annulla: '{hdr()}'", hdr() == "Riunioni")
    pg.wait_for_timeout(400); pg.dblclick("#viewBtn"); pg.keyboard.press("Control+a"); pg.keyboard.press("Delete"); pg.keyboard.press("Enter")
    check(f"nome vuoto: torna ai gruppi '{hdr()}'", hdr() == "Gergo di progetto")
    pg.wait_for_timeout(400); pg.dblclick("#viewBtn"); pg.keyboard.press("Control+a"); pg.keyboard.type("Riunioni"); pg.keyboard.press("Enter")
    pg.wait_for_timeout(400); pg.reload(); pg.wait_for_timeout(300)
    check(f"il nome resta dopo il ricaricamento '{hdr()}'", hdr() == "Riunioni")
    # elimina una vista
    n0 = nviews(pg); gov(pg, "Basi tech + Casa"); menu(pg); pg.locator("#vlist .vrow.on [data-vdel]").click()
    check(f"elimina vista: '{pg.locator('#mTxt').inner_text()}'", pg.locator("#mTxt").inner_text() == "Eliminare la vista «Basi tech + Casa»?")
    pg.locator("#mBtns button", has_text="Elimina").click(); pg.wait_for_timeout(200)
    check(f"eliminata: {n0} -> {nviews(pg)}", nviews(pg) == n0 - 1)
    # la modifica e' una finestra, non prende piu' il posto (e la misura) dello stick
    gov(pg, "Riunioni")
    pg.evaluate("""() => { const vs = JSON.parse(localStorage.getItem('postit-viste')), id = localStorage.getItem('postit-vista');
      const v = vs.find(x => x.id === id), sal = JSON.parse(localStorage.getItem('postit-miei')).find(m => m.k === 'SAL');
      v.lay.open = [sal.id]; v.lay.size = v.lay.size || {}; v.lay.size[sal.id] = { w: 0.4, h: 260 }; localStorage.setItem('postit-viste', JSON.stringify(vs)); }""")
    pg.wait_for_timeout(400); pg.reload(); pg.wait_for_timeout(300)
    c = card(pg, "SAL"); sp = c.evaluate("e => e.style.gridColumn")
    c.locator("[data-a=edit]").click(); pg.wait_for_timeout(300)
    f = pg.evaluate("(() => { const f = document.getElementById('form'); return [f.parentElement.id, f.style.gridColumn, f.classList.contains('fixed')]; })()")
    check(f"Modifica: una finestra, e lo stick resta misurato com'era ({sp}) -> {f}",
          f[0] == "fwrap" and not f[1] and not f[2] and card(pg, "SAL").is_visible())
    pg.click("#fCancel")
    # il salvataggio di adesso, e poi si ricarica trascinandolo sulla bacheca
    data = A.salva_su(pg, os.path.join(TMP, "b7.json"))
    check(f"salvataggio v7 con {len(data['viste'])} viste", data["versione"] == 7 and len(data["viste"]) == nviews(pg))
    menu(pg); pg.click("#newViewBtn"); pg.keyboard.press("Escape"); pg.click("#addBtn"); pg.fill("#fk", "DOPO IL SALVATAGGIO"); pg.click("#fSave")
    A.lascia_file(pg, os.path.join(TMP, "b7.json")); pg.wait_for_timeout(400)
    btns = pg.locator("#mBtns button").all_inner_texts()
    check(f"carica: {btns} '{pg.locator('#mTxt').inner_text()}'", btns == ["Annulla", "Aggiungi a quelli che ho", "Sostituisci tutto"] and pg.locator("#mTxt").inner_text() == "Caricare «b7»?")
    pg.locator("#mBtns button", has_text="Sostituisci tutto").click(); pg.wait_for_timeout(600)
    gone = pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).every(m => m.k !== 'DOPO IL SALVATAGGIO')")
    check(f"Sostituisci tutto: tornato alla versione salvata ({nviews(pg)} viste, '{hdr()}')", nviews(pg) == len(data["viste"]) and gone and hdr() == "Riunioni")
    ctx.close()
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("imp: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(300); n1 = nviews(pg)
    A.lascia_file(pg, os.path.join(TMP, "b7.json")); pg.wait_for_timeout(400)
    pg.locator("#mBtns button", has_text="Aggiungi").click(); pg.wait_for_timeout(600)
    check(f"Aggiungi: viste {n1} + {len(data['viste'])} = {nviews(pg)}", nviews(pg) == n1 + len(data["viste"]))
    ctx.close()
    # da v12: la pagina che guardavi diventa la prima vista, i gruppi rimasti fuori prendono una vista loro
    ctx = b.new_context(); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("migr: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(300)
    pg.evaluate("""() => { const g = JSON.parse(localStorage.getItem('postit-gruppi')); const casa = g.find(x => x.name === 'Casa').id, basi = g.find(x => x.name === 'Basi tech').id;
      localStorage.removeItem('postit-vista'); localStorage.removeItem('postit-viste'); localStorage.setItem('postit-gruppo', casa);
      const lay = {}; lay[casa] = { manual: false, order: [], size: {}, open: [] };
      const m = JSON.parse(localStorage.getItem('postit-miei')); lay[casa].open = [m.find(x => x.k === 'Carbonara').id];
      localStorage.setItem('postit-layout', JSON.stringify(lay));
      localStorage.setItem('postit-viste', JSON.stringify([{ id: 'vOld', name: 'Studio SQL', sel: basi, lay: { manual: false, order: [], size: {}, open: [] } }])); }""")
    pg.wait_for_timeout(400); pg.reload(); pg.wait_for_timeout(300)
    check(f"migrazione da v12: {rows(pg)}, Carbonara aperta", rows(pg) == ["*Casa", "Studio SQL", "Gergo di progetto"] and "open" in card(pg, "Carbonara").get_attribute("class"))
    ctx.close()
    # ---- il lucchetto: la vista resta com'è ----
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("lucchetto: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(600)
    nome0 = pg.locator("#grpName").inner_text()
    pg.locator("#gchips .chip").click(); pg.wait_for_selector("#gPop.show")
    xi, piu = pg.locator("#gPop .it .x").count(), pg.locator("#gPop [data-new]").count()
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    pg.locator("#grid > .card").first.click(); pg.wait_for_timeout(300)   # uno aperto, per i bordi
    pg.click("#lockBtn"); pg.wait_for_timeout(500)
    check("il lucchetto si chiude sulla vista",
          pg.evaluate("JSON.parse(localStorage.getItem('postit-viste')).find(v => v.lock) !== undefined")
          and pg.locator("#lockBtn.on").count() == 1)
    pg.locator("#gchips .chip").click(); pg.wait_for_selector("#gPop.show")
    check(f"nel pannello spariscono le × e il «+ Nuovo gruppo» ({xi} e {piu} prima)",
          xi > 0 and piu == 1 and pg.locator("#gPop .it .x").count() == 0
          and pg.locator("#gPop [data-new]").count() == 0 and pg.locator("#gPop .it").count() > 0)
    # i filtri non sono spenti: rispondono, e dicono perché non si muovono
    spente = "Sblocca la vista per interagire con il piano"
    prima = pg.locator("#gPop .it[data-grp][aria-pressed=true]").count()
    pg.locator("#gPop .it[data-grp]").first.click(); pg.wait_for_timeout(300)
    check(f"bloccata, la spunta di un gruppo non si tocca: «{pg.locator('#toast').inner_text()}»",
          pg.locator("#gPop .it[data-grp][aria-pressed=true]").count() == prima
          and pg.locator("#toast").inner_text() == spente)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    pg.locator("#chips .chip").click(); pg.wait_for_selector("#cPop.show")
    primaC = pg.locator("#cPop .it[aria-pressed=true]").count()
    pg.locator("#cPop .it").first.click(); pg.wait_for_timeout(300)
    check("e nemmeno quella di una categoria",
          pg.locator("#cPop .it[aria-pressed=true]").count() == primaC
          and pg.locator("#toast").inner_text() == spente)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    ord0 = pg.locator("#ordBtn .nm").inner_text()
    pg.click("#ordBtn"); pg.wait_for_selector("#ordPop.show")
    pg.locator("#ordPop .it:not(.on)").first.click(); pg.wait_for_timeout(300)
    check(f"e l'ordine resta «{ord0}»",
          pg.locator("#ordBtn .nm").inner_text() == ord0 and pg.locator("#toast").inner_text() == spente)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    if pg.locator("#azioni button").first.is_enabled():
        pg.locator("#azioni button").first.click(); pg.wait_for_timeout(300)
        check("e «Annulla» non torna indietro", pg.locator("#toast").inner_text() == spente)
    check("e niente frecce per spostare né bordi per ridimensionare",
          pg.locator("#grid .mv").count() == 0 and pg.locator("#grid .card.open .rz").count() == 0)
    aperti = pg.locator("#grid > .card.open").count()
    pg.locator("#grid > .card:not(.open)").first.click(); pg.wait_for_timeout(350)
    check("e uno stick chiuso non si apre più", pg.locator("#grid > .card.open").count() == aperti)
    check("niente puntine, e l'occhio per leggerli c'è lo stesso",
          pg.locator("#grid .fix").count() == 0 and pg.locator("#grid .vis [data-a=focus]").count() > 0
          and pg.locator("#grid .vis [data-a=close]").count() == 0)
    pg.click("#viewBtn"); pg.wait_for_selector("#vPop.show")
    check(f"duplica ed elimina sono spenti ({pg.locator('#vact .it[disabled]').count()})",
          pg.locator("#vact .it").count() == pg.locator("#vact .it[disabled]").count())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    pg.dblclick("#viewBtn"); pg.wait_for_timeout(400)
    check("e il doppio clic non rinomina la vista",
          pg.locator("#btitle input").count() == 0 and pg.locator("#grpName").inner_text() == nome0)
    # gli stick però si aprono e si modificano: il lucchetto è sulla vista, non su di loro
    pg.locator("#grid > .card.open [data-a=edit]").first.click(); pg.wait_for_timeout(300)
    check("lo stick si modifica lo stesso", pg.locator("#form.show").count() == 1)
    pg.click("#fCancel"); pg.wait_for_timeout(250)
    pg.reload(); pg.wait_for_timeout(700)
    check("il lucchetto resta chiuso anche dopo un ricaricamento", pg.locator("#lockBtn.on").count() == 1)
    pg.click("#lockBtn"); pg.wait_for_timeout(500)
    pg.locator("#gchips .chip").click(); pg.wait_for_selector("#gPop.show")
    check("riaperto, torna tutto", pg.locator("#gPop .it .x").count() == xi
          and pg.locator("#gPop [data-new]").count() == 1 and pg.locator("#grid .mv").count() > 0)
    ctx.close()

    # telefono
    ctx = b.new_context(viewport={"width":375,"height":740}, is_mobile=True, has_touch=True, device_scale_factor=2); pg = ctx.new_page()
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(400)
    pg.tap("#viewBtn"); pg.wait_for_selector("#vPop.show"); pg.wait_for_timeout(300)
    pg.tap("#newViewBtn"); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    pg.tap("#viewBtn"); pg.wait_for_selector("#vPop.show"); pg.wait_for_timeout(200)
    pg.screenshot(path=R + "/tests/shots/f1_tel_pila.png")
    check(f"telefono: il pannello elenca le viste, niente scroll orizzontale", len(rows(pg)) == 4 and pg.evaluate("document.documentElement.scrollWidth") <= 375)
    pg.tap("#vlist [data-vsw] >> nth=0"); pg.wait_for_timeout(300)
    check(f"telefono: tocco su una riga cambia vista {rows(pg)}", rows(pg)[0].startswith("*"))
    ctx.close()

    # le spunte sono un filtro normale: tutte spuntate si vede tutto, nessuna
    # spuntata non si vede niente. Prima "niente spunte" voleva dire "tutto".
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("flag: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(500)
    def apriC():
        if not pg.locator("#cPop.show").count():
            pg.wait_for_timeout(330); pg.locator("#chips .chip").click(); pg.wait_for_selector("#cPop.show")
    apriC()
    tutte = pg.locator("#cPop .it[data-cat]").count()
    check(f"appena apri, tutte le categorie sono spuntate ({tutte})",
          tutte > 1 and pg.locator("#cPop .it[data-cat][aria-pressed=true]").count() == tutte)
    quanti = pg.locator("#grid > .card").count()
    for i in range(tutte):
        pg.locator("#cPop .it[data-cat]").nth(i).click(); pg.wait_for_timeout(120)
    pg.wait_for_timeout(300)
    check(f"togliendole tutte non si vede niente, e lo dice ({quanti} → {pg.locator('#grid > .card').count()})",
          pg.locator("#grid > .card").count() == 0 and pg.locator("#grid .empty").count() == 1)
    check(f"e l'etichetta lo dice: «{pg.locator('#chips .chip .nm').inner_text()}»",
          pg.locator("#chips .chip .nm").inner_text() == "Categorie: nessuna")
    pg.screenshot(path=R + "/tests/shots/n9_niente_spunte.png")
    apriC(); pg.locator("#cPop .it[data-cat]").first.click(); pg.wait_for_timeout(300)
    check(f"rimessa una spunta, tornano i suoi ({pg.locator('#grid > .card').count()})",
          0 < pg.locator("#grid > .card").count() < quanti)
    ctx.close()

    # ---- il terzo filtro: gli stick, nascosti uno per uno ----
    # nascondere non cancella: e' un filtro di questa vista, e lo stick si
    # ritrova nel pannello con la sua casella ancora li'
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("stick: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(600)
    def apriS():
        if not pg.locator("#sPop.show").count():
            pg.wait_for_timeout(330); pg.locator("#schips .chip").click(); pg.wait_for_selector("#sPop.show")
    quanti = pg.locator("#grid > .card").count()
    etichette = [t.split(":")[0] for t in pg.locator(".fcols .etich .nm").all_inner_texts()]
    check(f"dopo Categorie c'e' Stick: {etichette}", etichette == ["Gruppi", "Categorie", "Stick"])
    primo = pg.locator("#grid > .card").first
    titolo = primo.locator(".k").inner_text()
    primo.locator("[data-a=nascondi]").click(); pg.wait_for_timeout(400)
    check(f"il tastino in basso a sinistra lo nasconde ({quanti} → {pg.locator('#grid > .card').count()})",
          pg.locator("#grid > .card").count() == quanti - 1
          and titolo not in pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(k => k.textContent)"))
    check(f"e lo dice: '{pg.locator('#toast').inner_text()}'",
          pg.locator("#toast").inner_text() == "«" + titolo + "» nascosto: lo ritrovi in Stick")
    check(f"l'etichetta conta i nascosti: «{pg.locator('#schips .chip .nm').inner_text()}»",
          pg.locator("#schips .chip .nm").inner_text() == "Stick: 1 nascosto")
    check("lo stick non e' stato cancellato, sta solo fuori da questa vista",
          titolo in pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)"))
    apriS()
    check("nel pannello c'e' lo stesso senza spunta",
          pg.locator("#sPop .it[data-stick][aria-pressed=false]").count() == 1
          and pg.locator("#sPop .it[data-stick]").count() == quanti)
    pg.screenshot(path=R + "/tests/shots/n10_stick_nascosti.png")
    # i nascosti sono di questa vista: in un'altra lo stick c'e'
    nascosti_qui = pg.evaluate("JSON.parse(localStorage.getItem('postit-viste')).map(v => (v.flt && v.flt.s || []).length)")
    check(f"i nascosti stanno nella vista, non nello stick: {nascosti_qui}", sorted(nascosti_qui)[-1] == 1 and nascosti_qui.count(0) == len(nascosti_qui) - 1)
    apriS(); pg.locator("#sPop .it[data-stick][aria-pressed=false]").click(); pg.wait_for_timeout(400)
    check(f"rimessa la spunta, lo stick torna ({pg.locator('#grid > .card').count()})",
          pg.locator("#grid > .card").count() == quanti and pg.locator("#schips .chip .nm").inner_text() == "Stick")
    # «Mostra tutti» compare solo se ce n'e' qualcuno nascosto
    check("senza nascosti niente «Mostra tutti»", pg.locator("#sPop [data-stutti]").count() == 0)
    for i in range(3):
        pg.locator("#grid > .card").first.locator("[data-a=nascondi]").click(); pg.wait_for_timeout(250)
    check(f"tre nascosti: «{pg.locator('#schips .chip .nm').inner_text()}»",
          pg.locator("#schips .chip .nm").inner_text() == "Stick: 3 nascosti")
    apriS(); pg.locator("#sPop [data-stutti]").click(); pg.wait_for_timeout(400)
    check(f"«Mostra tutti» li rimette ({pg.locator('#grid > .card').count()})", pg.locator("#grid > .card").count() == quanti)
    # la × del pannello elimina davvero, con la domanda
    apriS()
    via = pg.locator("#sPop .it[data-stick]").first
    nome = via.locator(".nm").inner_text()
    via.locator(".x").click(); pg.wait_for_timeout(300)
    check(f"la × chiede conferma: «{pg.locator('#confQ').inner_text()}»",
          pg.locator("#confQ").inner_text() == "Eliminare «" + nome + "»?")
    pg.locator("#confSi").click(); pg.wait_for_timeout(500)
    check(f"eliminato davvero ({pg.locator('#grid > .card').count()})",
          pg.locator("#grid > .card").count() == quanti - 1
          and nome not in pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)"))
    # vista bloccata: non si nasconde e non si elimina
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    pg.click("#lockBtn"); pg.wait_for_timeout(300)
    check("vista bloccata: il tastino per nascondere sparisce",
          pg.locator("#grid > .card [data-a=nascondi]").count() == 0)
    apriS()
    check("e nel pannello niente ×", pg.locator("#sPop .x").count() == 0)
    pg.locator("#sPop .it[data-stick]").first.click(); pg.wait_for_timeout(300)
    check(f"e le caselle non si toccano: '{pg.locator('#toast').inner_text()}'",
          pg.locator("#toast").inner_text() == "Sblocca la vista per interagire con il piano"
          and pg.locator("#grid > .card").count() == quanti - 1)
    ctx.close()

    # telefono: tre etichette nella riga, senza scroll orizzontale
    ctx = b.new_context(viewport={"width":375,"height":740}, is_mobile=True, has_touch=True, device_scale_factor=2)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("tel: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(600)
    sw = pg.evaluate("document.documentElement.scrollWidth")
    check(f"telefono: le tre etichette stanno dentro ({sw})", sw <= 375)
    pg.screenshot(path=R + "/tests/shots/n11_tre_filtri_tel.png")
    ctx.close()
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

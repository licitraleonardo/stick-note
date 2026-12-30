import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
import json, shutil
sys.path.insert(0, os.path.join(R, "tests"))
import aiuti as A
from playwright.sync_api import sync_playwright
results, errors = [], []
def voceMenu(pg, m):
    """I comandi della bacheca stanno nel menu ⋯, non più uno per uno nella barra."""
    pg.click("#menuBtn"); pg.wait_for_timeout(200); pg.click("#menu [data-m=" + m + "]")

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
shutil.copy(R + "/app/stick-note.html", R + "/tests/srv/v4.html")
def go(pg, name):
    pg.evaluate("""(n) => { const g = JSON.parse(localStorage.getItem('postit-gruppi')).find(x => x.name === n);
      const vs = JSON.parse(localStorage.getItem('postit-viste') || '[]'), id = localStorage.getItem('postit-vista');
      const v = vs.find(x => x.id === id) || vs[0]; if (v) { v.sel = g.id; localStorage.setItem('postit-viste', JSON.stringify(vs)); } else localStorage.setItem('postit-gruppo', g.id); }""", name); pg.wait_for_timeout(600); pg.reload()
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def span(el): return el.evaluate("e => e.style.gridColumn")
def ids(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(e => e.textContent)")
def lay(pg): return pg.evaluate("(() => { const vs = JSON.parse(localStorage.getItem('postit-viste') || '[]'), id = localStorage.getItem('postit-vista'); return (vs.find(x => x.id === id) || vs[0]).lay; })()")
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":1280,"height":900}, accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it")
    go(pg, "Basi tech")
    cols = pg.evaluate("getComputedStyle(document.getElementById('grid')).getPropertyValue('--cols')")
    check(f"colonne a 1280px: {cols}", cols.strip() == "5")
    # più post-it aperti
    card(pg, "git rebase").click(); card(pg, "MERGE").click()
    check("due post-it aperti insieme", pg.locator("#grid > .card.open").count() == 2)
    mb = card(pg, "MERGE").bounding_box()
    check(f"aperto senza misura = quadrato di due colonne ({span(card(pg,'MERGE'))}, {mb['width']:.0f}x{mb['height']:.0f})", span(card(pg, "MERGE")) == "span 2" and abs(mb["width"] - mb["height"]) < 2)
    # ridimensiona git rebase dall'angolo: a metà circa
    c = card(pg, "git rebase"); c.locator(".rz-xy").scroll_into_view_if_needed(); bb = c.bounding_box()
    h = c.locator(".rz-xy").bounding_box()
    pg.mouse.move(h["x"] + 9, h["y"] + 9); pg.mouse.down()
    pg.mouse.move(h["x"] + 250, h["y"] + 9, steps=12); pg.mouse.up()
    sp = span(card(pg, "git rebase"))
    check(f"ridimensionato a scatti: {sp}", sp == "span 3")
    L = lay(pg); z = list(L["size"].values())[0]; w = z["w"]
    check(f"misura salvata come frazione ({w})", abs(w - 0.6) < 0.01)
    # incastro: post-it chiusi accanto a quello aperto
    gr = card(pg, "git rebase").bounding_box()
    beside = pg.evaluate("""(g) => [...document.querySelectorAll('#grid > .card:not(.open)')].some(e => { const r = e.getBoundingClientRect(); return r.left > g.x + g.width && r.top < g.y + g.height - 20; })""", gr)
    check("gli altri post-it si incastrano nello spazio accanto", beside)
    pg.screenshot(path=R + "/tests/shots/c0_piano_di_lavoro.png")
    # altezza fissa dal bordo in basso, poi doppio clic per tornare
    check(f"allargato in orizzontale: resta alto come il quadrato ({card(pg, 'git rebase').bounding_box()['height']:.0f})", "h" not in z and abs(card(pg, "git rebase").bounding_box()["height"] - bb["height"]) < 2)
    c = card(pg, "MERGE"); c.locator(".rz-y").scroll_into_view_if_needed(); y = c.locator(".rz-y").bounding_box()
    pg.mouse.move(y["x"] + 30, y["y"] + 4); pg.mouse.down(); pg.mouse.move(y["x"] + 30, y["y"] - 120, steps=8); pg.mouse.up()
    hz = [v for v in lay(pg)["size"].values() if "h" in v]
    check(f"altezza cambiata dal bordo e salvata ({hz})", len(hz) == 1 and abs(hz[0]["h"] - (mb["height"] - 120)) < 6)
    card(pg, "MERGE").locator(".rz-y").scroll_into_view_if_needed(); card(pg, "MERGE").locator(".rz-y").dblclick(position={"x": 20, "y": 4})
    check(f"doppio clic: torna al quadrato ({card(pg, 'MERGE').bounding_box()['height']:.0f})", abs(card(pg, "MERGE").bounding_box()["height"] - mb["height"]) < 2)
    # trascina un post-it chiuso all'inizio (prima chiudo gli aperti)
    azioni = pg.evaluate("[...document.querySelectorAll('#azioni .chip')].map(c => c.getAttribute('aria-label').split(' ')[0])")
    check(f"annulla e avanti sono due frecce, senza scritta: {azioni}",
          azioni == ["Annulla", "Rifai"] and pg.locator("#azioni .chip .nm").count() == 0
          and pg.locator("#azioni .chip .ic svg").count() == 2)
    riga = pg.evaluate("[...document.querySelector('.sotto').children].map(e => e.id || e.className)")
    check(f"nell'ordine riassumi, cerca, annulla, avanti, ordina, menu: {riga}",
          riga == ["sumBtn", "q", "azioni", "grow", "tools"])
    zc = pg.locator("#zoomc").bounding_box(); hh = pg.evaluate("innerHeight")
    check(f"e lo zoom non sta nella barra: e' in basso a sinistra sulla bacheca ({zc['x']:.0f} da sinistra, {hh - zc['y'] - zc['height']:.0f} dal fondo)",
          pg.locator("#zoomc").evaluate("e => getComputedStyle(e).position") == "fixed"
          and zc["x"] < 30 and hh - zc["y"] - zc["height"] < 30)
    # il pannellino dell'ordine si apre verso sinistra: non deve allargare la pagina
    for w in (1280, 900, 700):
        pg.set_viewport_size({"width": w, "height": 900}); pg.wait_for_timeout(250)
        pg.click("#ordBtn"); pg.wait_for_selector("#ordPop.show")
        sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        check(f"a {w} px niente scorrimento laterale ({sw} su {cw})", sw <= cw)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    pg.set_viewport_size({"width": 1280, "height": 900}); pg.wait_for_timeout(250)
    aperti0 = pg.evaluate("[...document.querySelectorAll('#grid > .card.open .k')].map(e => e.textContent)")
    check(f"più d'uno aperto ({len(aperti0)})", len(aperti0) > 1)
    while pg.locator("#grid > .card.open").count():
        pg.locator("#grid > .card.open .vis [data-a=close]").first.click(); pg.wait_for_timeout(150)
    check("richiusi a uno a uno, dal tasto in alto a destra", pg.locator("#grid > .card.open").count() == 0)
    pg.evaluate("window.scrollTo(0,0)")
    before = ids(pg)
    src = card(pg, "Postman").bounding_box(); dst = pg.locator("#grid > .card").first.bounding_box()
    pg.mouse.move(src["x"] + 40, src["y"] + 30); pg.mouse.down()
    pg.mouse.move(src["x"] + 60, src["y"] + 30, steps=3)
    pg.mouse.move(dst["x"] + 10, dst["y"] + 20, steps=20); pg.mouse.up()
    after = ids(pg)
    check(f"trascinato all'inizio: {after[:3]} (prima {before[:3]})", after[0] == "Postman")
    check("il trascinamento non apre il post-it", "open" not in card(pg, "Postman").get_attribute("class"))
    pg.reload()
    check("ordine salvato dopo ricarica", ids(pg)[0] == "Postman")
    # nuovo post-it in ordine manuale: in fondo
    pg.click("#addBtn"); pg.fill("#fk", "AAA nuovo"); pg.click("#fSave")
    check(f"nuovo post-it in ordine manuale va in fondo ({ids(pg)[-1]})", ids(pg)[-1] == "AAA nuovo")
    # Esc chiude l'ultimo aperto
    card(pg, "Docker").click()
    n0 = pg.locator("#grid > .card.open").count(); pg.keyboard.press("Escape")
    check(f"Esc chiude l'ultimo aperto ({n0} -> {pg.locator('#grid > .card.open').count()})", pg.locator("#grid > .card.open").count() == n0 - 1)
    # la vista attuale si salva da sola; il + ne apre una pulita subito sotto
    pg.click("#viewBtn"); pg.wait_for_selector("#vPop.show"); pg.click("#newViewBtn")
    check(f"+ apre una vista vuota ('{pg.locator('#grpName').inner_text()}', post-it {len(ids(pg))})", pg.locator("#grpName").inner_text() == "Nuova vista" and len(ids(pg)) == 0)
    pg.keyboard.press("Escape")
    go(pg, "Casa")
    # la vista nuova nasce in fondo, quindi la cerco per nome invece che per posizione
    pg.keyboard.press("Escape"); pg.wait_for_timeout(330)
    pg.click("#viewBtn"); pg.wait_for_selector("#vPop.show")
    pg.locator("#vlist [data-vsw]", has_text="Basi tech").first.click(); pg.wait_for_timeout(300)
    check(f"la prima vista è rimasta com'era: gruppo '{pg.locator('#grpName').inner_text()}', primo '{ids(pg)[0]}', aperti {pg.locator('#grid > .card.open').count()}",
          pg.locator("#grpName").inner_text() == "Basi tech" and ids(pg)[0] == "Postman" and pg.locator("#grid > .card.open").count() >= 1)
    # l'ordine: cinque modi, e quello tuo non si butta via
    def ordina(nome):
        pg.click("#ordBtn"); pg.wait_for_selector("#ordPop.show")
        pg.locator("#ordPop .it", has_text=nome).first.click(); pg.wait_for_timeout(250)
    check(f"il chip dice l'ordine che hai: '{pg.locator('#ordBtn').inner_text()}'",
          pg.locator("#ordBtn").inner_text() == "Ordine: Il mio ordine")
    pg.click("#ordBtn"); pg.wait_for_selector("#ordPop.show")
    modi = pg.locator("#ordPop .it").all_inner_texts()
    check(f"i modi ci sono tutti: {modi}", modi == ["A–Z", "Z–A", "Più recente", "Dal meno recente", "Il mio ordine"])
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    ordina("A–Z")
    check(f"A–Z ({ids(pg)[0]})", ids(pg)[0] in ("AAA nuovo", "API"))
    az = ids(pg)
    ordina("Z–A")
    check(f"Z–A è l'inverso ({ids(pg)[0]})", ids(pg) == az[::-1])
    ordina("Più recente")
    check(f"il più recente l'hai appena fatto tu ({ids(pg)[0]})", ids(pg)[0] == "AAA nuovo")
    ordina("Dal meno recente")
    check(f"dal meno recente è l'inverso ({ids(pg)[-1]})", ids(pg)[-1] == "AAA nuovo")
    # «Il mio ordine» non è una voce dell'elenco: ci si torna trascinando, e il chip lo dice
    src = card(pg, "Postman").bounding_box(); dst = pg.locator("#grid > .card").first.bounding_box()
    pg.mouse.move(src["x"] + 40, src["y"] + 30); pg.mouse.down()
    pg.mouse.move(src["x"] + 60, src["y"] + 30, steps=3)
    pg.mouse.move(dst["x"] + 10, dst["y"] + 20, steps=20); pg.mouse.up(); pg.wait_for_timeout(250)
    check(f"trascinato uno stick, torna il tuo ordine: '{pg.locator('#ordBtn').inner_text()}' ({ids(pg)[0]})",
          pg.locator("#ordBtn").inner_text() == "Ordine: Il mio ordine" and ids(pg)[0] == "Postman")
    pg.reload(); pg.wait_for_timeout(600)
    check(f"e resta dopo un ricaricamento ({ids(pg)[0]})", ids(pg)[0] == "Postman")

    # «Fissa»: questo tiene il suo posto, gli altri gli scorrono intorno
    def trascina(src_loc, dst_loc):
        src = src_loc.bounding_box(); dst = dst_loc.bounding_box()
        pg.mouse.move(src["x"] + 40, src["y"] + 20); pg.mouse.down()
        pg.mouse.move(src["x"] + 60, src["y"] + 20, steps=3)
        pg.mouse.move(dst["x"] + 10, dst["y"] + 20, steps=18); pg.mouse.up(); pg.wait_for_timeout(350)
    terzo = pg.locator("#grid > .card").nth(2); nome = terzo.locator(".k").inner_text()
    terzo.click(); pg.wait_for_timeout(200)
    terzo.locator("[data-a=pin]").click(); pg.wait_for_timeout(300)
    pg.locator("#grid > .card.fissato [data-a=close]").click(); pg.wait_for_timeout(250)
    check(f"«{nome}» fissato: niente frecce per spostarlo",
          pg.locator("#grid > .card.fissato .mv").count() == 0)
    # la puntina e' a scomparsa: compare col mouse sopra - da chiusa, da
    # aperta e anche da fissata - e se ne va appena esci, senza il mezzo
    # secondo di coda che aveva prima. Il ritardo serviva a non far
    # sfarfallare le icone passando dall'una all'altra; costava che
    # muovendo il mouse sulla bacheca restavano accese dove non eri piu'.
    opa = lambda: pg.locator("#grid > .card.fissato .fix").evaluate("e => getComputedStyle(e).opacity")
    def mouseVia(ms=1300):
        pg.locator("header").hover(); pg.wait_for_timeout(ms)
    for stato in ["chiusa", "aperta"]:
        mouseVia()
        via = opa()
        pg.locator("#grid > .card.fissato").hover(); pg.wait_for_timeout(250)
        sopra = opa()
        mouseVia(200)
        subito = opa(); pg.wait_for_timeout(1300)
        dopo = opa()
        check(f"puntina {stato}: senza mouse {via}, col mouse {sopra}, appena via {subito}, dopo {dopo}",
              via == "0" and sopra == "1" and subito == "0" and dopo == "0")
        if stato == "chiusa": pg.locator("#grid > .card.fissato").click(); pg.wait_for_timeout(300)
    pg.locator("#grid > .card.fissato [data-a=close]").click(); pg.wait_for_timeout(250)
    dove = lambda: [round(v) for v in (lambda q: [q["x"], q["y"]])(pg.locator("#grid > .card.fissato").bounding_box())]
    era = dove()
    src = pg.locator("#grid > .card").first.bounding_box(); dst = pg.locator("#grid > .card").nth(5).bounding_box()
    pg.mouse.move(src["x"] + 40, src["y"] + 20); pg.mouse.down()
    pg.mouse.move(src["x"] + 60, src["y"] + 20, steps=3)
    pg.mouse.move(dst["x"] + 10, dst["y"] + 20, steps=18); pg.wait_for_timeout(250)
    meta = dove()
    pg.mouse.up(); pg.wait_for_timeout(350)
    check(f"spostando gli altri non si muove, nemmeno mentre trascini: {era} → {meta} → {dove()}",
          meta == era and dove() == era)
    trascina(pg.locator("#grid > .card.fissato"), pg.locator("#grid > .card").first)
    check(f"e lui non si trascina ({dove()})", dove() == era)
    # il rosso della puntina e' lo stesso da chiuso e da aperto
    stile = "b => { const s = getComputedStyle(b); return [s.color, s.backgroundColor].join(' | '); }"
    chiuso = pg.locator("#grid > .card.fissato .fix button").evaluate(stile)
    pg.locator("#grid > .card.fissato").click(); pg.wait_for_timeout(300)
    aperto = pg.locator("#grid > .card.fissato .fix button").evaluate(stile)
    check(f"la puntina rossa e' identica chiusa e aperta: {chiuso}", chiuso == aperto and "rgb(" in chiuso)
    pg.locator("#grid > .card.fissato [data-a=close]").click(); pg.wait_for_timeout(250)
    pg.locator("#grid > .card.fissato .fix [data-a=pin]").click(); pg.wait_for_timeout(300)
    check("liberato, torna uno come gli altri", pg.locator("#grid > .card.fissato").count() == 0)
    data = A.salvataggio(pg)
    check(f"backup v7 con le viste ({len(data['viste'])})", data["versione"] == 7 and len(data["viste"]) >= 2 and "disposizioni" not in data)
    ctx.close()

    # ---- lo stick nuovo si apre in sovrimpressione, la modifica no ----
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); go(pg, "Basi tech"); pg.wait_for_timeout(400)
    pg.click("#addBtn"); pg.wait_for_timeout(400)
    check("il nuovo apre una finestra",
          not pg.locator("#fwrap").is_hidden() and pg.evaluate("document.getElementById('form').parentNode.id") == "fwrap")
    fb, vb = pg.locator("#form").bounding_box(), pg.viewport_size
    check(f"centrata ({fb['x']:.0f}+{fb['width']:.0f} su {vb['width']})",
          abs((fb["x"] + fb["width"] / 2) - vb["width"] / 2) < 3)
    check("e la carta «+ Stick» non si vede mentre e' aperta",
          pg.evaluate("document.body.classList.contains('fopen')"))
    pg.select_option("#fc", index=0); pg.wait_for_timeout(200)
    check("cambiando categoria il modulo resta aperto (paintForm non butta via le classi)",
          "show" in (pg.locator("#form").get_attribute("class") or "") and not pg.locator("#fwrap").is_hidden())
    pg.fill("#fk", "qualcosa")
    pg.mouse.click(10, 10); pg.wait_for_timeout(300)
    check("il fondale non la chiude se ci hai scritto", not pg.locator("#fwrap").is_hidden())
    pg.fill("#fk", "")
    pg.mouse.click(10, 10); pg.wait_for_timeout(300)
    check("vuota, il fondale la chiude", pg.locator("#fwrap").is_hidden())
    pg.click("#addBtn"); pg.wait_for_timeout(300)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    check("ed Escape la chiude", pg.locator("#fwrap").is_hidden()
          and "show" not in (pg.locator("#form").get_attribute("class") or ""))
    # anche la modifica e' una finestra, e con della roba dentro non si chiude per sbaglio
    card(pg, "MERGE").click(); pg.wait_for_timeout(200)
    card(pg, "MERGE").locator('[data-a="edit"]').click(); pg.wait_for_timeout(400)
    check("la modifica si apre in finestra",
          not pg.locator("#fwrap").is_hidden() and pg.evaluate("document.getElementById('form').parentNode.id") == "fwrap")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    check("ed Escape non butta via quello che c'era scritto",
          "show" in (pg.locator("#form").get_attribute("class") or ""))
    pg.mouse.click(5, 400); pg.wait_for_timeout(300)
    check("nemmeno il fondale", "show" in (pg.locator("#form").get_attribute("class") or ""))
    pg.click("#fCancel"); pg.wait_for_timeout(300)
    check("Annulla si'", pg.locator("#fwrap").is_hidden())
    ctx.close()

    # telefono: niente maniglie, aperto a tutta larghezza
    ctx = b.new_context(viewport={"width":375,"height":740}, is_mobile=True, has_touch=True, device_scale_factor=2); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("mob: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); go(pg, "Basi tech"); card(pg, "MERGE").click(); pg.wait_for_timeout(300)
    check("telefono: niente maniglie", pg.locator(".rz").count() == 0)
    check(f"telefono: aperto a tutta larghezza ({span(card(pg,'MERGE'))})", span(card(pg, "MERGE")) == "span 2")
    pg.screenshot(path=R + "/tests/shots/c1_telefono.png")
    check(f"telefono: niente scroll orizzontale", pg.evaluate("document.documentElement.scrollWidth") <= 375)
    pg.keyboard.press("Escape"); pg.click("#addBtn"); pg.wait_for_timeout(400)
    fb = pg.locator("#form").bounding_box()
    check(f"telefono: la finestra del nuovo sta nello schermo ({fb['x']:.0f}+{fb['width']:.0f})",
          fb["x"] >= 0 and fb["x"] + fb["width"] <= 375
          and pg.evaluate("document.documentElement.scrollWidth") <= 375)
    pg.screenshot(path=R + "/tests/shots/c2_telefono_nuovo.png")
    ctx.close()

    # lo zoom della bacheca: rimpicciolendo entrano piu' stick per riga
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("zoom: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(500)
    cols = lambda: pg.evaluate("getComputedStyle(document.getElementById('grid')).gridTemplateColumns.split(' ').length")
    pc = lambda: pg.locator("#zoomPc").inner_text()
    c0 = cols()
    check(f"si parte dal 100% con {c0} colonne", pc() == "100%" and c0 > 1)
    for _ in range(5): pg.click("#zoomOut"); pg.wait_for_timeout(120)
    pg.wait_for_timeout(250)
    check(f"al {pc()} le colonne raddoppiano ({c0} → {cols()})", pc() == "50%" and cols() >= c0 * 2)
    check("e la barra non si rimpicciolisce con lei",
          pg.evaluate("getComputedStyle(document.querySelector('header')).zoom") in ("1", "normal"))
    pg.screenshot(path=R + "/tests/shots/c3_zoom50.png")
    # trascinare funziona lo stesso
    prima = pg.locator("#grid > .card .k").all_inner_texts()
    src = pg.locator("#grid > .card").first.bounding_box(); dst = pg.locator("#grid > .card").nth(3).bounding_box()
    pg.mouse.move(src["x"] + 20, src["y"] + 10); pg.mouse.down()
    pg.mouse.move(src["x"] + 40, src["y"] + 10, steps=3)
    pg.mouse.move(dst["x"] + dst["width"] - 5, dst["y"] + 10, steps=15); pg.mouse.up(); pg.wait_for_timeout(400)
    dopo = pg.locator("#grid > .card .k").all_inner_texts()
    check(f"rimpicciolita, gli stick si trascinano lo stesso: {prima[:4]} → {dopo[:4]}", dopo[:3] == prima[1:4])
    # la rotella col Ctrl, e il tasto con la percentuale che riporta al 100%
    pg.mouse.move(640, 300); pg.keyboard.down("Control"); pg.mouse.wheel(0, -120); pg.keyboard.up("Control"); pg.wait_for_timeout(300)
    check(f"Ctrl e rotella sulla bacheca: {pc()}", pc() == "60%")
    pg.click("#zoomPc"); pg.wait_for_timeout(300)
    check(f"il tasto con la percentuale riporta al 100% ({pc()})", pc() == "100%" and cols() == c0)
    for _ in range(30): pg.keyboard.press("Control+Minus")
    pg.wait_for_timeout(400)
    check(f"non si scende sotto il 25% ({pc()}), e la pagina non scorre di lato",
          pc() == "25%" and pg.evaluate("document.documentElement.scrollWidth") <= 1280)
    for _ in range(30): pg.keyboard.press("Control+Equal")
    pg.wait_for_timeout(400)
    check(f"e non si sale sopra il 200% ({pc()}), idem",
          pc() == "200%" and pg.evaluate("document.documentElement.scrollWidth") <= 1280)
    # se lo ricorda, per vista
    pg.click("#zoomPc"); pg.wait_for_timeout(200)
    for _ in range(3): pg.click("#zoomOut"); pg.wait_for_timeout(120)
    pg.reload(); pg.wait_for_timeout(700)
    check(f"e la vista si ricorda a quanto l'avevi lasciata ({pc()})", pc() == "70%")
    pg.click("#zoomPc"); pg.wait_for_timeout(300)

    # rimpicciolita, gli stick non si devono accavallare: le righe della griglia
    # si contano in pixel veri, non in quelli che si vedono
    sovrapposte = """() => {
      const c = [...document.querySelectorAll('#grid > .card')].map(e => e.getBoundingClientRect());
      let n = 0;
      for (let i = 0; i < c.length; i++) for (let j = i + 1; j < c.length; j++){
        const a = c[i], b = c[j];
        const ov = Math.max(0, Math.min(a.right,b.right) - Math.max(a.left,b.left))
                 * Math.max(0, Math.min(a.bottom,b.bottom) - Math.max(a.top,b.top));
        if (ov > 4) n++;
      }
      return n;
    }"""
    pg.locator("#grid > .card").nth(2).click(); pg.wait_for_timeout(400)   # uno aperto, alto il doppio
    guai = []
    for quanto in (100, 70, 50, 30, 150, 200):
        pg.keyboard.press("Control+0"); pg.wait_for_timeout(200)
        for _ in range(abs(quanto - 100) // 10):
            pg.keyboard.press("Control+Minus" if quanto < 100 else "Control+Equal"); pg.wait_for_timeout(60)
        pg.wait_for_timeout(400)
        guai.append((pc(), pg.evaluate(sovrapposte)))
    check(f"a nessuno zoom gli stick si accavallano: {guai}", all(g[1] == 0 for g in guai))
    pg.keyboard.press("Control+0"); pg.wait_for_timeout(300)
    pg.locator("#grid > .card.open").first.click(); pg.wait_for_timeout(300)

    # il cursore dice cosa si puo' fare, e lo stick si prende da qualsiasi punto
    cur = lambda: pg.locator("#grid > .card").first.evaluate("e => getComputedStyle(e).cursor")
    check(f"sullo stick c'e' la mano aperta, non il dito: {cur()}", cur() == "grab")
    pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(200)
    c = pg.locator("#grid > .card").first; c.click(); pg.wait_for_timeout(400)
    prima = pg.locator("#grid > .card .k").all_inner_texts()
    suo = prima[0]
    bb = c.bounding_box(); dst = pg.locator("#grid > .card").nth(4).bounding_box()
    pg.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] - 24); pg.mouse.down()
    pg.mouse.move(bb["x"] + bb["width"] / 2 + 40, bb["y"] + bb["height"] - 24, steps=4)
    pg.mouse.move(dst["x"] + dst["width"] - 5, dst["y"] + 200, steps=12); pg.mouse.up(); pg.wait_for_timeout(400)
    dopo = pg.locator("#grid > .card .k").all_inner_texts()
    ora = pg.locator("#grid > .card", has=pg.locator(".k", has_text=suo)).first.bounding_box()
    check(f"lo stick aperto si trascina anche dal corpo: «{suo}» da ({round(bb['x'])},{round(bb['y'])}) a ({round(ora['x'])},{round(ora['y'])})",
          abs(ora["x"] - bb["x"]) + abs(ora["y"] - bb["y"]) > 100 and dopo[0] != suo)
    check("e la selezione del testo non resta appesa", pg.evaluate("String(window.getSelection())") == "")

    # ---- le caselle: uno stick sta dove lo metti, e dietro lascia il buco ----
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("celle: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(600)
    def dove(t):
        q = pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first.bounding_box()
        return (round(q["x"]), round(q["y"]))
    def chi(x, y):
        return pg.evaluate("""([x, y]) => {
          const e = document.elementFromPoint(x, y), c = e && e.closest ? e.closest('.card') : null;
          return c ? c.querySelector('.k').textContent : '';
        }""", [x, y])
    primo = pg.locator("#grid > .card").first.locator(".k").inner_text()
    casa = dove(primo)
    q = pg.locator("#grid > .card").first.bounding_box()
    pg.mouse.move(q["x"] + 40, q["y"] + 30); pg.mouse.down()
    pg.mouse.move(q["x"] + 300, q["y"] + 200, steps=8); pg.wait_for_timeout(200)
    celle = pg.locator("#celle i").count()
    check(f"mentre trascini si vedono le caselle ({celle})", celle > 20 and pg.locator("#celle b").evaluate("e => e.style.display") == "block")
    pg.mouse.move(q["x"] + 540, q["y"] + 420, steps=10); pg.wait_for_timeout(150)
    pg.mouse.up(); pg.wait_for_timeout(400)
    check("lasciato lo stick, le caselle se ne vanno", pg.locator("#celle").count() == 0)
    check(f"«{primo}» e' andato dove l'hai messo: {casa} → {dove(primo)}",
          dove(primo)[0] > casa[0] + 200 and dove(primo)[1] > casa[1] + 200)
    check(f"e dietro ha lasciato il buco: nella sua casella adesso c'e' «{chi(casa[0] + 40, casa[1] + 30)}»",
          chi(casa[0] + 40, casa[1] + 30) == "")
    pg.reload(); pg.wait_for_timeout(700)
    check(f"il buco resta anche dopo un ricaricamento ({dove(primo)})", chi(casa[0] + 40, casa[1] + 30) == "")
    # un altro stick dentro il buco
    altro = pg.locator("#grid > .card").nth(3).locator(".k").inner_text()
    suo = dove(altro)
    q = pg.locator("#grid > .card", has=pg.locator(".k", has_text=altro)).first.bounding_box()
    pg.mouse.move(q["x"] + 40, q["y"] + 30); pg.mouse.down()
    pg.mouse.move(q["x"] - 60, q["y"] - 60, steps=6)
    pg.mouse.move(casa[0] + 40, casa[1] + 30, steps=10); pg.wait_for_timeout(150)
    pg.mouse.up(); pg.wait_for_timeout(400)
    ora = dove(altro)
    check(f"un altro stick ci entra: nel buco adesso c'e' «{chi(casa[0] + 40, casa[1] + 30)}» {ora}",
          chi(casa[0] + 40, casa[1] + 30) == altro and abs(ora[0] - casa[0]) < 4 and abs(ora[1] - casa[1]) < 4)
    check(f"e al suo posto adesso non c'e' nessuno ({suo})", chi(suo[0] + 40, suo[1] + 30) == "")
    # l'ordine alfabetico non ha buchi: e' lui a decidere dove vanno
    def ordina2(nome):
        pg.click("#ordBtn"); pg.wait_for_selector("#ordPop.show")
        pg.locator("#ordPop .it", has_text=nome).first.click(); pg.wait_for_timeout(300)
    ordina2("A–Z")
    check(f"A–Z: niente buchi, si riempie tutto (in alto a sinistra «{chi(casa[0] + 40, casa[1] + 30)}»)",
          chi(casa[0] + 40, casa[1] + 30) != "")
    ordina2("Il mio ordine")
    check(f"tornando al mio ordine le caselle sono quelle di prima ({dove(altro)})",
          dove(altro) == casa and chi(suo[0] + 40, suo[1] + 30) == "")
    # sul telefono i buchi non ci sono: lo schermo e' troppo stretto per
    # tenerli, e la stessa bacheca si impacchetta da sola
    pg.set_viewport_size({"width": 375, "height": 740}); pg.wait_for_timeout(500)
    q = pg.locator("#grid > .card").first.bounding_box()
    sw = pg.evaluate("document.documentElement.scrollWidth")
    check(f"telefono: tutto impacchettato, il primo stick e' in alto a sinistra ({round(q['x'])},{round(q['y'])}) e niente scroll laterale ({sw})",
          q["x"] < 20 and sw <= 375)
    pg.set_viewport_size({"width": 1280, "height": 900}); pg.wait_for_timeout(500)
    check(f"e tornando grande le caselle sono ancora le tue ({dove(altro)})",
          chi(suo[0] + 40, suo[1] + 30) == "")
    ctx.close()
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

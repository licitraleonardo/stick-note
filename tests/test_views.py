import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
import json, shutil, re, tempfile
TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def rows(pg): return pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => (r.classList.contains('on') ? '*' : '') + r.querySelector('#grpName, .vbtn').textContent)")
def nviews(pg): return len(json.loads(pg.evaluate('localStorage.getItem("postit-viste")')))
def menu(pg): pg.wait_for_timeout(330); pg.click("#grpBtn"); pg.wait_for_selector("#grpPop.show")
def add_grp(pg, name):
    if pg.locator("#grpPop [data-add]").count() == 0: pg.locator("#grpPop [data-addopen]").click()
    pg.locator("#grpPop [data-add]", has_text=name).first.click()
def gov(pg, name):
    if pg.locator("#grpName").inner_text() == name: return
    if pg.locator("#vlist [data-vsw]", has_text=name).count() == 0: pg.click("#vlist .vmore")
    pg.locator("#vlist [data-vsw]", has_text=name).first.click(); pg.wait_for_timeout(330)
def drag(pg, src, dst_y):
    bb = src.bounding_box(); pg.mouse.move(bb["x"] + 30, bb["y"] + bb["height"] / 2); pg.mouse.down()
    for k in range(1, 9): pg.mouse.move(bb["x"] + 30, bb["y"] + bb["height"] / 2 + (dst_y - bb["y"] - bb["height"] / 2) * k / 8); pg.wait_for_timeout(20)
    pg.mouse.up(); pg.wait_for_timeout(150)
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":1280,"height":900}, accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto("file://" + R + "/app/stick-note.html"); pg.wait_for_timeout(400)
    hdr = lambda: pg.locator("#grpName").inner_text()
    check(f"partenza: {rows(pg)}, niente occhio", rows(pg) == ["*Gergo di progetto", "Basi tech", "Casa"] and pg.locator("#viewBtn").count() == 0)
    righe = pg.evaluate("[...document.querySelectorAll('#vlist .vrow')].map(r => r.className)")
    check(f"il + e' l'ultima riga della pila, non dentro la vista attiva: {righe}",
          righe[-1] == "vrow vnewrow" and pg.locator(".vrow.on #newViewBtn").count() == 0)
    card(pg, "SAL").click()
    pg.click("#newViewBtn")
    check(f"+ : la vista nuova nasce in fondo {rows(pg)} + …",
          rows(pg) == ["Basi tech", "Casa", "*Nuova vista"] and pg.locator("#vlist .vmore").count() == 1 and pg.locator("#grid > *").count() == 0)
    check("e il + resta l'ultima riga, sotto il …",
          pg.evaluate("[...document.querySelectorAll('#vlist .vrow')].map(r => r.className)")[-1] == "vrow vnewrow")
    check("+ : il menu è già aperto con i gruppi da aggiungere", pg.locator("#grpPop").is_visible() and pg.locator("#grpPop [data-add]").count() == 3)
    top = pg.evaluate("parseFloat(getComputedStyle(document.getElementById('grpPop')).top)"); rb = pg.evaluate("(() => { const r = document.querySelector('#vlist .vrow.on'); return r.offsetTop + r.offsetHeight; })()")
    check(f"menu sotto la vista attiva ({top} > {rb})", top > rb)
    pg.screenshot(path=R + "/tests/shots/n0_vista_vuota.png")
    add_grp(pg, "Basi tech"); add_grp(pg, "Casa"); pg.keyboard.press("Escape")
    check(f"la vista nuova ha i suoi gruppi: '{hdr()}'", hdr() == "Basi tech + Casa")
    card(pg, "MERGE").click()
    gov(pg, "Gergo di progetto")
    check("tornato alla prima: SAL ancora aperto", "open" in card(pg, "SAL").get_attribute("class"))
    gov(pg, "Basi tech + Casa")
    check("e alla nuova: MERGE aperto", "open" in card(pg, "MERGE").get_attribute("class"))
    # Duplica: copia esatta, poi indipendente
    gov(pg, "Gergo di progetto"); menu(pg); pg.locator("#grpPop [data-vdup]").click()
    check(f"Duplica: copia subito sotto, SAL aperto {rows(pg)}", rows(pg)[:2] == ["Gergo di progetto", "*Gergo di progetto · 2"] and "open" in card(pg, "SAL").get_attribute("class"))
    menu(pg); add_grp(pg, "Casa"); pg.keyboard.press("Escape")
    check(f"la copia cambia: '{hdr()}'", hdr() == "Gergo di progetto + Casa")
    gov(pg, "Gergo di progetto")
    check(f"l'originale no: '{hdr()}' {rows(pg)}", hdr() == "Gergo di progetto" and pg.locator("#grid > .card").count() == 35)
    # … e trascinamento
    n = nviews(pg)
    check(f"con {n} viste se ne vedono 3 + …", len(rows(pg)) == 3 and pg.locator("#vlist .vmore").count() == 1)
    pg.click("#vlist .vmore")
    check(f"… le mostra tutte ({len(rows(pg))})", len(rows(pg)) == n)
    vid = lambda: pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => r.dataset.id)")
    before = vid(); last = pg.locator("#vlist .vrow[data-id]").last; first = pg.locator("#vlist .vrow[data-id]").first.bounding_box()
    drag(pg, last, first["y"] + 2); after = vid()
    check("trascinata l'ultima in cima", after[0] == before[-1] and after[1:] == before[:-1])
    pg.wait_for_timeout(400); pg.reload(); pg.wait_for_timeout(300)
    pg.click("#vlist .vmore")
    check("ordine salvato dopo il ricaricamento", vid() == after)
    pg.click("#vlist .vmore")
    # rinomina con doppio clic
    gov(pg, "Gergo di progetto")
    pg.dblclick("#grpBtn"); pg.wait_for_timeout(400)
    check(f"doppio clic: campo col nome '{pg.locator('#vlist .pin').input_value()}', menu chiuso", pg.locator("#vlist .pin").input_value() == "Gergo di progetto" and not pg.locator("#grpPop").is_visible())
    pg.keyboard.press("Control+a"); pg.keyboard.type("Riunioni"); pg.keyboard.press("Enter")
    check(f"rinominata: '{hdr()}'", hdr() == "Riunioni")
    pg.wait_for_timeout(400); pg.dblclick("#grpBtn"); pg.keyboard.type("XXX"); pg.keyboard.press("Escape")
    check(f"Esc annulla: '{hdr()}'", hdr() == "Riunioni")
    pg.wait_for_timeout(400); pg.dblclick("#grpBtn"); pg.keyboard.press("Control+a"); pg.keyboard.press("Delete"); pg.keyboard.press("Enter")
    check(f"nome vuoto: torna ai gruppi '{hdr()}'", hdr() == "Gergo di progetto")
    pg.wait_for_timeout(400); pg.dblclick("#grpBtn"); pg.keyboard.press("Control+a"); pg.keyboard.type("Riunioni"); pg.keyboard.press("Enter")
    pg.wait_for_timeout(400); pg.reload(); pg.wait_for_timeout(300)
    check(f"il nome resta dopo il ricaricamento '{hdr()}'", hdr() == "Riunioni")
    # elimina una vista
    n0 = nviews(pg); gov(pg, "Basi tech + Casa"); menu(pg); pg.locator("#grpPop [data-vdel]").click()
    check(f"elimina vista: '{pg.locator('#mTxt').inner_text()}'", pg.locator("#mTxt").inner_text() == "Eliminare la vista «Basi tech + Casa»?")
    pg.locator("#mBtns button", has_text="Elimina").click(); pg.wait_for_timeout(200)
    check(f"eliminata: {n0} -> {nviews(pg)}", nviews(pg) == n0 - 1)
    # modifica con la stessa misura
    gov(pg, "Riunioni")
    pg.evaluate("""() => { const vs = JSON.parse(localStorage.getItem('postit-viste')), id = localStorage.getItem('postit-vista');
      const v = vs.find(x => x.id === id), sal = JSON.parse(localStorage.getItem('postit-miei')).find(m => m.k === 'SAL');
      v.lay.open = [sal.id]; v.lay.size = v.lay.size || {}; v.lay.size[sal.id] = { w: 0.4, h: 260 }; localStorage.setItem('postit-viste', JSON.stringify(vs)); }""")
    pg.wait_for_timeout(400); pg.reload(); pg.wait_for_timeout(300)
    c = card(pg, "SAL"); sp = c.evaluate("e => e.style.gridColumn"); hh = c.evaluate("e => e.style.height")
    c.locator("[data-a=edit]").click()
    f = pg.evaluate("(() => { const f = document.getElementById('form'); return [f.style.gridColumn, f.style.height, f.classList.contains('fixed')]; })()")
    check(f"Modifica tiene la misura: {sp} {hh} -> {f}", f[0] == sp and f[1] == hh and f[2] and not card(pg, "SAL").is_visible())
    pg.click("#fCancel")
    # salva e carica
    with pg.expect_download() as dl: pg.click("#saveBtn")
    data = json.load(open(dl.value.path(), encoding="utf-8")); shutil.copy(dl.value.path(), os.path.join(TMP, "b7.json"))
    check(f"salvataggio v7 con {len(data['viste'])} viste", data["versione"] == 7 and len(data["viste"]) == nviews(pg))
    check(f"nome del file: '{dl.value.suggested_filename}'", re.fullmatch(r"Stick Note \d{4}-\d\d-\d\d \d\d-\d\d\.json", dl.value.suggested_filename) is not None)
    pg.click("#newViewBtn"); pg.keyboard.press("Escape"); pg.click("#addBtn"); pg.fill("#fk", "DOPO IL SALVATAGGIO"); pg.click("#fSave")
    with pg.expect_file_chooser() as fc: pg.click("#loadBtn")
    fc.value.set_files(os.path.join(TMP, "b7.json")); pg.wait_for_timeout(300)
    btns = pg.locator("#mBtns button").all_inner_texts()
    check(f"carica: {btns} '{pg.locator('#mTxt').inner_text()}'", btns == ["Annulla", "Aggiungi a quelli che ho", "Sostituisci tutto"] and pg.locator("#mTxt").inner_text() == "Caricare «b7»?")
    pg.locator("#mBtns button", has_text="Sostituisci tutto").click(); pg.wait_for_timeout(600)
    gone = pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).every(m => m.k !== 'DOPO IL SALVATAGGIO')")
    check(f"Sostituisci tutto: tornato alla versione salvata ({nviews(pg)} viste, '{hdr()}')", nviews(pg) == len(data["viste"]) and gone and hdr() == "Riunioni")
    ctx.close()
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("imp: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html"); pg.wait_for_timeout(300); n1 = nviews(pg)
    with pg.expect_file_chooser() as fc: pg.click("#loadBtn")
    fc.value.set_files(os.path.join(TMP, "b7.json")); pg.wait_for_timeout(300)
    pg.locator("#mBtns button", has_text="Aggiungi").click(); pg.wait_for_timeout(600)
    check(f"Aggiungi: viste {n1} + {len(data['viste'])} = {nviews(pg)}", nviews(pg) == n1 + len(data["viste"]))
    ctx.close()
    # da v12: la pagina che guardavi diventa la prima vista, i gruppi rimasti fuori prendono una vista loro
    ctx = b.new_context(); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("migr: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html"); pg.wait_for_timeout(300)
    pg.evaluate("""() => { const g = JSON.parse(localStorage.getItem('postit-gruppi')); const casa = g.find(x => x.name === 'Casa').id, basi = g.find(x => x.name === 'Basi tech').id;
      localStorage.removeItem('postit-vista'); localStorage.removeItem('postit-viste'); localStorage.setItem('postit-gruppo', casa);
      const lay = {}; lay[casa] = { manual: false, order: [], size: {}, open: [] };
      const m = JSON.parse(localStorage.getItem('postit-miei')); lay[casa].open = [m.find(x => x.k === 'Carbonara').id];
      localStorage.setItem('postit-layout', JSON.stringify(lay));
      localStorage.setItem('postit-viste', JSON.stringify([{ id: 'vOld', name: 'Studio SQL', sel: basi, lay: { manual: false, order: [], size: {}, open: [] } }])); }""")
    pg.wait_for_timeout(400); pg.reload(); pg.wait_for_timeout(300)
    check(f"migrazione da v12: {rows(pg)}, Carbonara aperta", rows(pg) == ["*Casa", "Studio SQL", "Gergo di progetto"] and "open" in card(pg, "Carbonara").get_attribute("class"))
    ctx.close()
    # telefono
    ctx = b.new_context(viewport={"width":375,"height":740}, is_mobile=True, has_touch=True, device_scale_factor=2); pg = ctx.new_page()
    pg.goto("file://" + R + "/app/stick-note.html"); pg.wait_for_timeout(300); pg.click("#newViewBtn"); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    pg.screenshot(path=R + "/tests/shots/f1_tel_pila.png")
    check(f"telefono: 3 righe + …, niente scroll orizzontale", len(rows(pg)) == 3 and pg.evaluate("document.documentElement.scrollWidth") <= 375)
    pg.tap("#vlist [data-vsw] >> nth=0"); pg.wait_for_timeout(200)
    check(f"telefono: tocco su una riga cambia vista {rows(pg)}", rows(pg)[0].startswith("*"))
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

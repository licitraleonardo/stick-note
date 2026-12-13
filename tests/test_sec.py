import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
import json, shutil, tempfile
TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
results, errors = [], []
def voceMenu(pg, m):
    """I comandi della bacheca stanno nel menu ⋯, non più uno per uno nella barra."""
    pg.click("#menuBtn"); pg.wait_for_timeout(200); pg.click("#menu [data-m=" + m + "]")

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
# com'e' fatta ogni sezione: "testo" liscia, "lista" a punti, "riga" a carattere
# fisso, "+img" se ci sono anche immagini. Prima erano tre tipi separati.
TIPI = """c => [...c.querySelectorAll('.sec')].map(s => [...s.classList]
  .filter(x => x !== 'sec' && x !== 'nt').map(x => x.replace('sec-', '')).join('+') || 'testo')"""
shutil.copy(R + "/app/stick-note.html", R + "/tests/srv/v4.html")
def go(pg, name):
    pg.evaluate("""(n) => { const g = JSON.parse(localStorage.getItem('postit-gruppi')).find(x => x.name === n);
      const vs = JSON.parse(localStorage.getItem('postit-viste') || '[]'), id = localStorage.getItem('postit-vista');
      const v = vs.find(x => x.id === id) || vs[0]; if (v) { v.sel = g.id; localStorage.setItem('postit-viste', JSON.stringify(vs)); } else localStorage.setItem('postit-gruppo', g.id); }""", name); pg.wait_for_timeout(600); pg.reload()
def card(pg, title): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=title)).first
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    # anteprima protetta
    pg = b.new_page(); pg.on("pageerror", lambda e: errors.append("sandbox: " + str(e)))
    pg.goto("http://127.0.0.1:8765/frame4.html"); pg.wait_for_timeout(700)
    fr = pg.frame_locator("#f")
    fr.locator("#addBtn").click(); fr.locator("#fk").fill("X")
    fr.locator('#fsecs [data-g="riga"]').first.click()
    fr.locator(".sbody.code").fill("SELECT 1;"); fr.locator("#fSave").click(); pg.wait_for_timeout(300)
    check("anteprima: salva una sezione a testo esatto", fr.locator(".card.open pre").inner_text() == "SELECT 1;")
    pg.close()

    ctx = b.new_context(viewport={"width":1280,"height":900}, accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto("file://" + R + "/app/stick-note.html")
    check("modulo: Titolo e Descrizione", pg.get_attribute("#fk", "placeholder") == "Titolo" and pg.get_attribute("#ft", "placeholder") == "Descrizione")
    # esempi a sezioni
    card(pg, "SAL").click()
    titles = pg.locator(".card.open .sect").all_inner_texts()
    check(f"SAL: sezioni {titles}, Copia su ognuna", titles == ["LE TRE DOMANDE"] and pg.locator(".card.open .cp").count() == 2)
    pg.locator(".card.open .cp").nth(1).click()
    try:
        pg.wait_for_function("document.querySelectorAll('.card.open .cp')[1].classList.contains('ok')", timeout=2000); ok = True
    except Exception: ok = False
    check("Copia (icona dentro la cella) -> spunta", ok)
    inside = pg.evaluate("[...document.querySelectorAll('.card.open .cp')].every(b => b.parentElement.classList.contains('cell'))")
    check("ogni Copia sta dentro la sua cella", inside)
    go(pg, "Basi tech")
    card(pg, "git rebase").click()
    kinds = card(pg, "git rebase").evaluate(TIPI)
    titles = pg.locator(".card.open .sect").all_inner_texts()
    check(f"git rebase: {kinds} {titles}", kinds == ["testo", "riga", "testo"] and titles == ["PASSI", "ATTENZIONE"])
    pg.screenshot(path=R + "/tests/shots/a0_git_rebase.png")
    go(pg, "Casa")
    card(pg, "Carbonara").click()
    pg.screenshot(path=R + "/tests/shots/a1_carbonara.png")
    check("Carbonara: Ingredienti e Procedimento", pg.locator(".card.open .sect").all_inner_texts() == ["INGREDIENTI PER 2", "PROCEDIMENTO"])

    # nuovo post-it: una sezione per volta, vestita con gli interruttori
    pg.keyboard.press("Escape")
    pg.click("#addBtn")
    check("nuovo: parte con una sezione di testo", pg.locator("#fsecs .sec").count() == 1 and pg.locator("#fsecs .sbody:not(.code)").count() == 1)
    check("e il tasto per aggiungerne e' uno solo", pg.locator(".adds button").count() == 1)
    gg = pg.locator("#fsecs .sec").first.locator(".tg").evaluate_all("b => b.map(x => x.getAttribute('aria-label'))")
    check(f"ogni sezione ha i suoi tre interruttori: {gg}",
          gg == ["Elenco puntato", "Testo esatto: carattere a macchina, non va a capo", "Metti un'immagine qui"])
    pg.fill("#fk", "Report vendite"); pg.fill("#ft", "Query del lunedì")
    pg.locator("#fsecs .sbody").first.fill("Si lancia dopo il caricamento notturno.")
    pg.locator('.adds [data-add="text"]').click()
    pg.locator('#fsecs .sec').nth(1).locator('[data-g="riga"]').click()
    pg.locator("#fsecs .sbody").nth(1).click()
    pg.keyboard.type("SELECT *"); pg.keyboard.press("Enter"); pg.keyboard.press("Tab"); pg.keyboard.type("FROM vendite;")
    pg.locator("#fsecs .stitle").nth(1).fill("Query")
    pg.locator('.adds [data-add="text"]').click()
    with pg.expect_file_chooser() as fc:
        pg.locator('#fsecs .sec').nth(2).locator('[data-g="img"]').click()
    fc.value.set_files(R + "/demo/wip.png")
    pg.wait_for_function("document.querySelectorAll('#fsecs .th img[src]').length === 1", timeout=8000)
    check("l'interruttore immagine apre la scelta e aggiunge la foto, con il + accanto", pg.locator("#fsecs .addimg").count() == 1)
    with pg.expect_file_chooser() as fc:
        pg.locator("#fsecs .addimg").click()
    fc.value.set_files(R + "/tests/shots/a0_git_rebase.png")
    pg.wait_for_function("document.querySelectorAll('#fsecs .th img[src]').length === 2", timeout=8000)
    check("il + accanto aggiunge un'altra immagine nella stessa sezione", pg.locator("#fsecs .sec-img").count() == 1)
    pg.locator("#fsecs .stitle").nth(2).fill("Risultato")
    ph = pg.get_attribute("#fsecs .stitle >> nth=0", "placeholder")
    check(f"il campo si chiama '{ph}'", ph == "Titolo")
    pg.locator('#fsecs .sec-img .th').first.locator('[data-i="bigger"]').click() if pg.locator('#fsecs .sec-img .th').first.locator('[data-i="bigger"]').is_enabled() else None
    dis = pg.locator('#fsecs .sec-img .th').first.locator('[data-i="bigger"]').is_disabled()
    check("immagini: standard è la misura massima", dis)
    pg.locator('#fsecs .sec').nth(2).locator('[data-s="up"]').click()
    order = pg.locator("#fsecs").evaluate(TIPI)
    check(f"sposta su: {order}", order == ["testo", "img", "riga"])
    pg.screenshot(path=R + "/tests/shots/a2_modulo_sezioni.png")
    pg.click("#fSave")
    pg.wait_for_function("document.querySelectorAll('.card.open .im[src]').length === 2", timeout=8000)
    kinds = card(pg, "Report vendite").evaluate(TIPI)
    check(f"salvato con le sezioni in ordine {kinds}", kinds == ["testo", "img", "riga"])
    check("testo esatto con l'indentazione", card(pg, "Report vendite").locator("pre").inner_text() == "SELECT *\n  FROM vendite;")
    pg.screenshot(path=R + "/tests/shots/a3_postit_sezioni.png")

    # l'elenco puntato: lo stesso testo, vestito a punti. I trattini scritti a
    # mano se ne vanno, se no si vedrebbero due volte (il punto e il trattino).
    pg.keyboard.press("Escape")
    pg.click("#addBtn"); pg.fill("#fk", "Spesa")
    pg.locator("#fsecs .sbody").first.fill("- pane\n- latte\n\n- caffè")
    pg.locator('#fsecs [data-g="lista"]').first.click(); pg.wait_for_timeout(200)
    acceso = pg.locator('#fsecs [data-g="lista"]').first.get_attribute("aria-pressed")
    ph = pg.get_attribute("#fsecs .sbody", "placeholder")
    check(f"elenco: l'interruttore resta acceso e il campo dice «{ph}»", acceso == "true" and ph == "Una voce per riga")
    pg.locator('#fsecs [data-g="riga"]').first.click(); pg.wait_for_timeout(200)
    check("elenco e testo esatto si escludono",
          pg.locator('#fsecs [data-g="lista"]').first.get_attribute("aria-pressed") == "false"
          and pg.locator('#fsecs [data-g="riga"]').first.get_attribute("aria-pressed") == "true")
    pg.locator('#fsecs [data-g="riga"]').first.click(); pg.wait_for_timeout(150)
    pg.locator('#fsecs [data-g="lista"]').first.click(); pg.wait_for_timeout(150)
    pg.click("#fSave"); pg.wait_for_timeout(400)
    punti = card(pg, "Spesa").locator(".lis li").all_inner_texts()
    check(f"sullo stick diventa un elenco: {punti}", punti == ["pane", "latte", "caffè"])
    check("e non resta una cella di testo", card(pg, "Spesa").locator(".txt").count() == 0)
    check("si copia anche l'elenco", card(pg, "Spesa").locator(".cp").count() == 1)
    pg.screenshot(path=R + "/tests/shots/a3b_elenco.png")
    card(pg, "Spesa").locator("[data-a=edit]").click(); pg.wait_for_timeout(300)
    check("riaprendola l'interruttore e' ancora acceso",
          pg.locator('#fsecs [data-g="lista"]').first.get_attribute("aria-pressed") == "true"
          and pg.locator("#fsecs .sbody").input_value() == "pane\nlatte\ncaffè")
    pg.click("#fCancel"); pg.wait_for_timeout(200)

    # la × di una sezione: va via subito se è vuota, chiede conferma se dentro c'è
    # qualcosa. Prima toglieva tutto al primo clic, senza modo di rimettere niente.
    pg.keyboard.press("Escape")
    pg.click("#addBtn")
    pg.locator('.adds [data-add="text"]').click()
    check("il modulo nuovo ha due sezioni", pg.locator("#fsecs .sec").count() == 2)
    nome = pg.locator("#fsecs .sec").first.locator('[data-s="rm"]').get_attribute("aria-label")
    check(f"e la × dice cosa toglie: «{nome}»", nome == "Togli questa sezione")
    pg.locator("#fsecs .sec").nth(1).locator('[data-s="rm"]').click()
    check("una sezione vuota va via al primo clic", pg.locator("#fsecs .sec").count() == 1)
    pg.locator("#fsecs .sbody").first.fill("roba che non voglio perdere")
    via = pg.locator("#fsecs .sec").first.locator('[data-s="rm"]')
    via.click()
    check(f"con del testo dentro il primo clic chiede conferma: «{via.get_attribute('aria-label')}»",
          pg.locator("#fsecs .sec").count() == 1 and via.get_attribute("aria-label") == "Confermi?"
          and "armed" in (via.get_attribute("class") or ""))
    via.click()
    check("il secondo clic la toglie", pg.locator("#fsecs .sec").count() == 0)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)

    # la modifica e' una finestra: prima prendeva il posto dello stick nella griglia,
    # e bastava cambiare vista perche' restasse li' sopra, aperta su uno stick che in
    # quella bacheca non c'era
    go(pg, "Basi tech")
    card(pg, "MERGE").click()
    card(pg, "MERGE").locator("[data-a=edit]").click(); pg.wait_for_timeout(300)
    check("la modifica si apre in una finestra, non dentro la griglia",
          pg.evaluate("document.getElementById('form').parentElement.id") == "fwrap"
          and not pg.locator("#fwrap").is_hidden())
    check("e lo stick resta al suo posto sotto", card(pg, "MERGE").count() == 1)
    pg.wait_for_timeout(500)
    pg.screenshot(path=R + "/tests/shots/b0_modifica_finestra.png")
    # finche' e' aperta non si tocca il resto: il fondale copre la barra
    coperto = pg.evaluate("""() => {
      const t = document.getElementById('grpBtn') || document.querySelector('#vlist button');
      if (!t) return 'niente titolo';
      const r = t.getBoundingClientRect();
      const e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
      return e && e.closest('#fwrap') ? 'coperto' : 'cliccabile';
    }""")
    check(f"e il resto non si tocca: la barra e' {coperto}", coperto == "coperto")
    pg.fill("#fk", "MERGE corretto")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    check("Escape non butta via quello che hai scritto", not pg.locator("#fwrap").is_hidden())
    pg.click("#fCancel"); pg.wait_for_timeout(250)
    check("Annulla chiude", pg.locator("#fwrap").is_hidden()
          and pg.evaluate("document.getElementById('form').parentElement.id !== 'fwrap'"))
    # solo titolo: basta
    pg.click("#addBtn"); pg.fill("#fk", "Solo titolo"); pg.click("#fSave")
    check("si salva anche con il solo titolo", "open" in card(pg, "Solo titolo").get_attribute("class"))

    # post-it della versione vecchia -> sezioni
    pg.evaluate("""() => { const m = JSON.parse(localStorage.getItem('postit-miei')); const vs = JSON.parse(localStorage.getItem('postit-viste')); const g = (vs.find(x => x.id === localStorage.getItem('postit-vista')) || vs[0]).sel.split(',')[0];
      m.push({id:'mOld', grp:g, cat:'mio', k:'VECCHIO', t:'formato v9', d:'un dettaglio', code:'print(1)'});
      localStorage.setItem('postit-miei', JSON.stringify(m)); }""")
    pg.wait_for_timeout(600); pg.reload()
    card(pg, "VECCHIO").click()
    kinds = card(pg, "VECCHIO").evaluate(TIPI)
    check(f"post-it vecchio diventa sezioni {kinds}", kinds == ["testo", "riga"])
    card(pg, "VECCHIO").locator("[data-a=edit]").click()
    check("e si modifica a sezioni", pg.locator("#fsecs .sec").count() == 2)
    pg.click("#fCancel")

    # backup e import diretto dal file
    with pg.expect_download() as dl:
        voceMenu(pg, "export")
    path = dl.value.path(); data = json.load(open(path, encoding="utf-8"))
    rv = [m for m in data["miei"] if m["k"] == "Report vendite"][0]
    forme = [s["type"] + (":" + s["stile"] if s.get("stile") else "") + ("+img" if s.get("imgs") else "") for s in rv["secs"]]
    check(f"backup v7 con sezioni e immagini ({len(data['immagini'])}): {forme}",
          data["versione"] == 7 and forme == ["text", "text+img", "text:riga"] and len(data["immagini"]) == 2)
    shutil.copy(path, os.path.join(TMP, "backup.json"))
    ctx.close()
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("imp: " + str(e)))
    pg.goto("file://" + R + "/app/stick-note.html")
    with pg.expect_file_chooser() as fc:
        voceMenu(pg, "import")
    check("Importa apre subito la scelta del file", fc.value is not None)
    fc.value.set_files(os.path.join(TMP, "backup.json")); pg.wait_for_timeout(300)
    pg.locator("#mBtns button", has_text="Aggiungi").click()
    pg.wait_for_timeout(800)
    go(pg, "Casa")
    card(pg, "Report vendite").click()
    pg.wait_for_function("document.querySelectorAll('.card.open .im[src]').length === 2", timeout=8000)
    check("import: post-it con sezioni e immagini", card(pg, "Report vendite").locator("pre").count() == 1)
    ctx.close()

    for scheme in ["light", "dark"]:
        ctx = b.new_context(viewport={"width":375,"height":740}, color_scheme=scheme, is_mobile=True, has_touch=True, device_scale_factor=2)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append("mob: " + str(e)))
        pg.goto("file://" + R + "/app/stick-note.html")
        go(pg, "Basi tech"); card(pg, "row_number").click(); pg.wait_for_timeout(300)
        pg.screenshot(path=f"{R}/tests/shots/a4_mobile_{scheme}.png")
        pg.click("#addBtn"); pg.locator('#fsecs [data-g="riga"]').first.click(); pg.wait_for_timeout(300)
        pg.screenshot(path=f"{R}/tests/shots/a5_mobile_modulo_{scheme}.png")
        sw = pg.evaluate("document.documentElement.scrollWidth")
        check(f"telefono {scheme}: niente scroll orizzontale ({sw})", sw <= 375)
        ctx.close()
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

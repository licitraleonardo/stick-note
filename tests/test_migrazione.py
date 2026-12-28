"""Il database delle immagini si chiamava "postilla": alla prima apertura le porta in "stick-note".

Ricostruisce la situazione di chi aggiorna: un post-it che usa un'immagine, e
l'immagine solo nel database vecchio.
"""
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)

APP = "file://" + R + "/app/stick-note.html?lingua=it"
GIUR = "file://" + R + "/dist/stick-note-giurisprudenza.html?lingua=it"

LEGGI = """([nome, id]) => new Promise(res => {
  const r = indexedDB.open(nome, 1);
  r.onupgradeneeded = () => r.result.createObjectStore("img");
  r.onsuccess = () => { const d = r.result, q = d.transaction("img", "readonly").objectStore("img").get(id);
    q.onsuccess = () => { const v = q.result || null; d.close(); res(v); };
    q.onerror = () => { d.close(); res(null); }; };
  r.onerror = () => res(null);
})"""
SCRIVI = """([nome, id, dato]) => new Promise(res => {
  const r = indexedDB.open(nome, 1);
  r.onupgradeneeded = () => r.result.createObjectStore("img");
  r.onsuccess = () => { const d = r.result, t = d.transaction("img", "readwrite");
    t.objectStore("img").put(dato, id);
    t.oncomplete = () => { d.close(); res(true); };
    t.onerror = () => { d.close(); res(false); }; };
  r.onerror = () => res(false);
})"""
TOGLI = """([nome, id]) => new Promise(res => {
  const r = indexedDB.open(nome, 1);
  r.onupgradeneeded = () => r.result.createObjectStore("img");
  r.onsuccess = () => { const d = r.result, t = d.transaction("img", "readwrite");
    t.objectStore("img").delete(id);
    t.oncomplete = () => { d.close(); res(true); };
    t.onerror = () => { d.close(); res(false); }; };
  r.onerror = () => res(false);
})"""
CHIAVI = """(nome) => new Promise(res => {
  const r = indexedDB.open(nome, 1);
  r.onupgradeneeded = () => r.result.createObjectStore("img");
  r.onsuccess = () => { const d = r.result, q = d.transaction("img", "readonly").objectStore("img").getAllKeys();
    q.onsuccess = () => { const k = [...q.result]; d.close(); res(k); };
    q.onerror = () => { d.close(); res([]); }; };
  r.onerror = () => res([]);
})"""

def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto(APP); pg.wait_for_timeout(400)

    # un post-it con un'immagine, fatto dall'app: id veri, così gcImages non lo tocca
    pg.click("#addBtn"); pg.fill("#fk", "Con foto")
    with pg.expect_file_chooser() as fc:
        pg.locator('#fsecs [data-g="img"]').first.click()
    fc.value.set_files(R + "/demo/wip.png")
    pg.wait_for_function("document.querySelectorAll('#fsecs .th img[src]').length === 1", timeout=8000)
    pg.click("#fSave"); pg.wait_for_timeout(500)
    ids = pg.evaluate(CHIAVI, "stick-note")
    check(f"preparazione: l'app salva l'immagine in stick-note ({len(ids)})", len(ids) == 1)
    iid = ids[0]

    # torno indietro nel tempo: l'immagine sta solo nel database vecchio e la bandierina non c'è
    dato = pg.evaluate(LEGGI, ["stick-note", iid])
    pg.evaluate(SCRIVI, ["postilla", iid, dato])
    pg.evaluate(TOGLI, ["stick-note", iid])
    pg.evaluate('localStorage.removeItem("postit-img-mig")')
    check("preparazione: stick-note svuotato, postilla pieno",
          pg.evaluate(CHIAVI, "stick-note") == [] and pg.evaluate(CHIAVI, "postilla") == [iid])

    pg.reload(); pg.wait_for_timeout(1200)
    src = card(pg, "Con foto").locator("img[data-img]").first.get_attribute("src") or ""
    check(f"l'immagine di prima del rinomino si rivede ({src[:22]}…)", src.startswith("data:image/"))
    check(f"copiata in stick-note: {pg.evaluate(CHIAVI, 'stick-note')}", pg.evaluate(CHIAVI, "stick-note") == [iid])
    check(f"il database vecchio resta intatto: {pg.evaluate(CHIAVI, 'postilla')}", pg.evaluate(CHIAVI, "postilla") == [iid])
    check("la bandierina è alzata", pg.evaluate('localStorage.getItem("postit-img-mig")') == "1")

    # con la bandierina alzata non copia una seconda volta
    pg.evaluate(TOGLI, ["stick-note", iid])
    pg.reload(); pg.wait_for_timeout(1200)
    check(f"non ricopia: {pg.evaluate(CHIAVI, 'stick-note')}", pg.evaluate(CHIAVI, "stick-note") == [])
    ctx.close()

    # spazio dati separato: il nome del database prende il suffisso
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("giur: " + str(e)))
    pg.goto(GIUR); pg.wait_for_timeout(1200)
    ng, ns = len(pg.evaluate(CHIAVI, "stick-note-giurisprudenza")), len(pg.evaluate(CHIAVI, "stick-note"))
    check(f"data-spazio usa stick-note-giurisprudenza ({ng} immagini) e non stick-note ({ns})", ng == 2 and ns == 0)
    ctx.close()

    # i filtri delle viste: prima dentro c'erano i gruppi SPUNTATI (vuoto = tutti),
    # adesso quelli senza spunta. Chi aggiorna deve ritrovare la stessa bacheca.
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("flt: " + str(e)))
    pg.goto(GIUR); pg.wait_for_timeout(900)
    pg.evaluate("""() => {
      const k = "giurisprudenza:postit-viste", vs = JSON.parse(localStorage.getItem(k));
      const v = vs.filter(x => x.sel)[0];
      v.flt = { g: [v.sel.split(",")[0]], c: [] };     /* il vecchio: un gruppo spuntato */
      localStorage.setItem(k, JSON.stringify(vs));
    }""")
    pg.reload(); pg.wait_for_timeout(1200)
    f = pg.evaluate('JSON.parse(localStorage.getItem("giurisprudenza:postit-viste")).filter(v => v.sel)[0]')
    check(f"il filtro vecchio diventa la lista dei non spuntati: {f['flt']}",
          f["flt"]["v"] == 2 and f["flt"]["g"] == f["sel"].split(",")[1:])
    check(f"e la bacheca resta quella ({pg.locator('#grid > .card').count()} stick)",
          pg.locator("#grid > .card").count() > 0)
    ctx.close()
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")

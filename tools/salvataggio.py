"""Legge il salvataggio di una pagina aperta, senza passare dal menu.

«Salva su file» non c'è più: la bacheca si tiene nel browser e basta. Ma la
costruzione dell'esempio (demo/make_demo.py) e qualche test hanno bisogno dei
dati in forma di salvataggio v7. Qui c'è il pezzo di JavaScript che li rimette
insieme leggendo dove stanno davvero: localStorage per gruppi, categorie,
post-it e viste, IndexedDB per le immagini.

È la stessa forma che descrive `schema/stick-note-v7.schema.json`.
"""

BACKUP = """(spazio) => new Promise(res => {
  const pre = spazio ? spazio + ':' : '';
  const leggi = (k, d) => { try { return JSON.parse(localStorage.getItem(pre + k) || d); } catch (e) { return JSON.parse(d); } };
  const dati = {
    app: 'stick-note', versione: 7,
    gruppi: leggi('postit-gruppi', '[]'), categorie: leggi('postit-categorie', '[]'),
    miei: leggi('postit-miei', '[]'), immagini: {},
    viste: leggi('postit-viste', '[]'), vista: localStorage.getItem(pre + 'postit-vista') || ''
  };
  const db = spazio ? 'stick-note-' + spazio.replace(/:$/, '') : 'stick-note';
  const r = indexedDB.open(db, 1);
  r.onupgradeneeded = () => { try { r.result.createObjectStore('img'); } catch (e) {} };
  r.onerror = () => res(dati);
  r.onsuccess = () => {
    const d = r.result;
    let st; try { st = d.transaction('img', 'readonly').objectStore('img'); } catch (e) { d.close(); return res(dati); }
    const ck = st.getAllKeys(), cv = st.getAll();
    cv.onsuccess = () => {
      (ck.result || []).forEach((k, i) => { const v = cv.result[i]; if (typeof v === 'string') dati.immagini[k] = v; });
      d.close(); res(dati);
    };
    cv.onerror = () => { d.close(); res(dati); };
  };
})"""


def leggi(pg, spazio=""):
    """L'oggetto v7 com'è adesso nella pagina."""
    return pg.evaluate(BACKUP, spazio)

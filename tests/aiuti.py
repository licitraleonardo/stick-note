"""Due mestieri che prima faceva il menu, e che il menu non ha più.

«Carica da file» e «Salva su file» sono spariti: un file adesso si trascina
sulla bacheca, e il salvataggio non si scarica più. Qui dentro ci sono le due
cose che servono ai test:

- `lascia_file` simula il trascinamento di un file sulla pagina;
- `salvataggio` rifà l'oggetto v7 leggendo dove i dati stanno davvero, cioè
  localStorage più il database delle immagini. Non è l'export dell'app (non
  esiste più): è la stessa roba, presa dalla dispensa invece che dal piatto.
"""
import io, json, os, sys

DROP = """([nome, testo, tipo]) => {
  const dt = new DataTransfer();
  dt.items.add(new File([testo], nome, { type: tipo }));
  document.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
}"""

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from salvataggio import BACKUP


def lascia_file(pg, percorso, nome=None, tipo="application/json"):
    """Trascina un file sulla bacheca, come farebbe una persona."""
    testo = io.open(percorso, encoding="utf-8").read()
    pg.evaluate(DROP, [nome or os.path.basename(percorso), testo, tipo])


def lascia_testo(pg, nome, testo, tipo="application/json"):
    """Come sopra, ma il contenuto lo scrive il test."""
    pg.evaluate(DROP, [nome, testo, tipo])


def salvataggio(pg, spazio=""):
    """L'oggetto v7 com'è adesso nel browser."""
    return pg.evaluate(BACKUP, spazio)


def salva_su(pg, percorso, spazio=""):
    """Lo stesso, scritto su file: i test lo passano a tools/valida.py."""
    dati = salvataggio(pg, spazio)
    io.open(percorso, "w", encoding="utf-8", newline="\n").write(json.dumps(dati, ensure_ascii=False, indent=2))
    return dati

"""In che lingua sono i file: lo dice il codice, non lo indovina il modello."""

from app import ingest as I, prompt
from app.lingua import di_piu, qual_e

INGLESE = ("Kickoff meeting notes. The team agreed to run the pilot with one "
           "department only, not the whole company. Twelve people will be chosen "
           "by the department head before the end of January, and the client has "
           "to send anonymised sample data before the pilot can start.")
ITALIANO = ("Appunti della riunione di avvio. Il gruppo ha deciso di fare il "
            "pilota con un reparto solo e non con tutta l'azienda. Dodici "
            "persone saranno scelte dal responsabile entro la fine di gennaio, "
            "e il cliente deve mandare i dati di esempio prima di cominciare.")


def test_riconosce_le_due_lingue():
    assert qual_e(INGLESE) == "inglese"
    assert qual_e(ITALIANO) == "italiano"


def test_quando_non_basta_tace():
    """Meglio zitti che sbagliare: il modello il testo ce l'ha davanti."""
    assert qual_e("") == ""
    assert qual_e("Tre parole sole") == ""
    assert qual_e("a b c " * 30) == ""              # nessuna spia


def test_la_maggioranza_decide_ma_non_un_pareggio():
    assert di_piu([INGLESE, ITALIANO, INGLESE]) == "inglese"
    assert di_piu([ITALIANO, ITALIANO, INGLESE]) == "italiano"
    assert di_piu([INGLESE, ITALIANO]) == ""
    assert di_piu([]) == ""


def test_la_lingua_arriva_al_modello_scritta_chiara():
    """Da un verbale inglese usciva "Progetto pilot": il nome del gruppo lo
    inventa, non lo copia, e senza un'indicazione secca seguiva il prompt."""
    sez = prompt.sezioni("ingest")
    t = I._system(sez, "estrai", {"indice": "0", "tipo": "testo",
                                  "lingua": I.IN_CHE_LINGUA["inglese"]})
    assert "scrivi in inglese" in t
    assert "{{" not in t, "un segnaposto non riempito arriva cosi' com'e' al modello"


def test_nessun_nodo_lascia_segnaposto_in_giro():
    sez = prompt.sezioni("ingest")
    valori = {"indice": "0", "tipo": "testo", "contesto": "", "nome_vista": "V",
              "errori_precedenti": "", "lingua": I.IN_CHE_LINGUA[""]}
    for nodo in ("estrai", "raggruppa", "componi"):
        assert "{{" not in I._system(sez, nodo, valori), nodo

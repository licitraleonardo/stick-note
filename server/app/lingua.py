"""In che lingua e' scritto un testo, per dirlo al modello invece di sperare.

Il prompt lo chiedeva gia': "scrivi nella lingua dei file che leggi". Un
contratto inglese veniva bene, perche' il titolo da copiare ce l'aveva
davanti; un verbale di riunione, dove il nome del gruppo bisogna
inventarlo, tornava in italiano - la lingua delle istruzioni. Chiedere
piu' forte non serviva: la lingua del prompt pesa, e il modello non ha
motivo di sentirla come un errore.

Quindi la si calcola qui e gliela si dice. Non serve un riconoscitore
serio: bastano le parole che reggono le frasi, quelle che in un testo di
qualche riga ci sono per forza. Sotto le venti parole si tace, che e'
meglio di tirare a indovinare.
"""

import re

# Parole che non si possono evitare scrivendo: le piu' frequenti delle due
# lingue, senza quelle che esistono in tutte e due ("e" inglese non c'e',
# ma "in", "a", "no" si': fuori).
SPIE = {
    "italiano": ("di", "che", "il", "la", "per", "con", "non", "una", "del",
                 "sono", "come", "anche", "piu", "più", "nel", "alla", "dei",
                 "le", "si", "da", "un", "lo", "gli", "delle", "questo",
                 "essere", "fare", "entro", "prima", "dopo"),
    "inglese": ("the", "of", "and", "to", "is", "that", "for", "with", "on",
                "as", "by", "are", "be", "this", "it", "from", "or", "was",
                "will", "have", "has", "they", "their", "which", "we", "you",
                "before", "after", "within"),
}

MINIMO = 20          # sotto questo numero di parole non si dice niente


def parole(testo):
    return re.findall(r"[a-zA-ZàèéìòùÀÈÉÌÒÙ']+", (testo or "").lower())


def qual_e(testo):
    """"italiano", "inglese", o "" quando non c'e' abbastanza da dire.

    Vuole il doppio delle spie dell'altra lingua: con un margine stretto
    si sbaglia, e sbagliare qui vuol dire far riscrivere tutto nella
    lingua che non c'entra. Nel dubbio e' meglio lasciar decidere al
    modello, che almeno il testo ce l'ha davanti.
    """
    ps = parole(testo)
    if len(ps) < MINIMO:
        return ""
    conti = {nome: sum(1 for p in ps if p in spie) for nome, spie in SPIE.items()}
    primo, secondo = sorted(conti.items(), key=lambda kv: -kv[1])
    if primo[1] == 0:
        return ""
    return primo[0] if primo[1] >= 2 * secondo[1] else ""


def di_piu(testi):
    """La lingua della maggior parte dei testi, o "" se non si capisce."""
    conti = {}
    for t in testi or []:
        l = qual_e(t)
        if l:
            conti[l] = conti.get(l, 0) + 1
    if not conti:
        return ""
    primo, *resto = sorted(conti.items(), key=lambda kv: -kv[1])
    if resto and resto[0][1] == primo[1]:
        return ""                    # meta' e meta': che decida il modello
    return primo[0]

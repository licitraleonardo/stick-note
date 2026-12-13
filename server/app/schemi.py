"""Gli schemi dei passaggi intermedi del grafo "carica e riassumi".

Stanno qui e non in schema/ di proposito: schema/ è il contratto fra l'app e
l'agente (il salvataggio e la bozza), questi invece sono affari interni del
backend e possono cambiare senza toccare l'app.
"""
from .bozza import PALETTE

# nota: un appunto preso di fretta, scritto o dettato. Può valere più di uno stick:
# se nell'appunto ci sono infilate cose separate, si dividono invece di schiacciarle
# insieme. Restano tutte in "Bozze": il gruppo lo scegli tu.
NOTA = {
    "type": "object", "additionalProperties": False, "required": ["note"],
    "properties": {"note": {
        "type": "array",
        "description": "Uno stick per ogni cosa di cui l’appunto parla. Quasi sempre uno solo: si divide soltanto se le cose sono davvero separate.",
        "items": {
            "type": "object", "additionalProperties": False, "required": ["titolo", "descrizione"],
            "properties": {
                "titolo": {"type": "string", "description": "Di cosa parla questo pezzo. Massimo 40 caratteri, senza punto finale."},
                "descrizione": {"type": "string", "description": "Lo stesso appunto, ripulito. Massimo 280 caratteri. Niente di aggiunto."},
            },
        },
    }},
}
MAX_NOTE = 5                     # oltre non è un appunto preso di fretta

# estrai: gli appunti ricavati da un file solo
APPUNTI = {
    "type": "object", "additionalProperties": False, "required": ["appunti"],
    "properties": {"appunti": {
        "type": "array",
        "description": "Gli appunti utili trovati nel file. Vuoto se non c'è niente da tenere.",
        "items": {
            "type": "object", "additionalProperties": False,
            "required": ["titolo", "descrizione", "punti", "citazione", "argomento", "immagine_utile"],
            "properties": {
                "titolo": {"type": "string", "description": "Una sigla, un termine, un nome. Massimo 40 caratteri."},
                "descrizione": {"type": "string", "description": "Una riga, massimo 90 caratteri."},
                "punti": {"type": "array", "items": {"type": "string"}, "description": "Da 1 a 4 righe di contenuto."},
                "citazione": {"type": "string", "description": "Una riga da riportare esatta come sta nel file: un comando, una formula, un modello da copiare. Vuota se non ce n'è."},
                "argomento": {"type": "string", "description": "Da 1 a 3 parole."},
                "immagine_utile": {"type": "boolean", "description": "Vero solo se il file è un'immagine che vale la pena allegare allo stick."},
            },
        },
    }},
}

# raggruppa: a quale gruppo e categoria va ogni appunto
RAGGRUPPA = {
    "type": "object", "additionalProperties": False, "required": ["gruppi"],
    "properties": {"gruppi": {
        "type": "array", "description": "Da 1 a 4 gruppi, per argomento.",
        "items": {
            "type": "object", "additionalProperties": False, "required": ["nome", "categorie", "appunti"],
            "properties": {
                "nome": {"type": "string", "description": "Massimo 30 caratteri. Se combacia con un gruppo che l'utente ha già, usa lo stesso nome."},
                "categorie": {
                    "type": "array", "description": "Da 2 a 5 categorie, colori tutti diversi.",
                    "items": {
                        "type": "object", "additionalProperties": False, "required": ["nome", "colore"],
                        "properties": {
                            "nome": {"type": "string", "description": "Massimo 24 caratteri. Non usare 'Nota'."},
                            "colore": {"type": "string", "enum": PALETTE},
                        },
                    },
                },
                "appunti": {
                    "type": "array", "description": "Gli appunti di questo gruppo. Gli appunti che dicono la stessa cosa si uniscono in uno solo.",
                    "items": {
                        "type": "object", "additionalProperties": False, "required": ["indici", "categoria"],
                        "properties": {
                            "indici": {"type": "array", "items": {"type": "integer"},
                                       "description": "I numeri degli appunti ricevuti che finiscono in questo stick: più di uno se dicono la stessa cosa."},
                            "categoria": {"type": "string", "description": "Nome di una categoria di questo gruppo, o stringa vuota per 'Nota'."},
                        },
                    },
                },
            },
        },
    }},
}

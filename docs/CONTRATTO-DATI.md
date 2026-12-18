# Contratto dati

## 1. Salvataggio v7 (quello che l'app già importa ed esporta)

Schema: `schema/stick-note-v7.schema.json`. Esempio reale: `dist/Stick Note esempio.json`.

```jsonc
{
  "app": "stick-note", "versione": 7,   // i salvataggi fatti prima del rinomino hanno "postilla": valgono ancora
  "gruppi":    [{ "id": "g…", "name": "Tirocinio" }],
  "categorie": [{ "id": "u…", "grp": "g…", "name": "Pratica", "color": "#CFF0D8" }],   // 'mio' (Nota) è implicita
  "miei": [{
    "id": "m…", "grp": "g…", "cat": "u…" /* o "mio" */, "k": "Registro ore", "t": "Modello da copiare",
    "secs": [
      { "type": "text", "title": "", "body": "…" },
      { "type": "text", "title": "Passi", "body": "primo\nsecondo", "stile": "lista" },   // a punti
      { "type": "text", "title": "Riga", "body": "Data  Entrata …", "stile": "riga" },   // carattere fisso
      { "type": "text", "title": "Schema", "body": "", "imgs": [{ "id": "img-…", "s": "m" }] }   // s: "s" piccola, "m" standard
    ]
  }],
  "immagini": { "img-…": "data:image/webp;base64,…" },                              // niente SVG
  "viste": [{
    "id": "v…", "name": "Tirocinio",                    // name vuoto = si chiama come i suoi gruppi
    "sel": "gA,gB,gC",                                    // gruppi nell'ordine dei filtri
    "lay": { "manual": true, "ord": "mio", "order": ["m1","m2"], "size": { "m1": { "w": 0.6 } }, "open": ["m1"],
             "pos": { "m1": { "c": 0, "r": 0 }, "m2": { "c": 2, "r": 20 } },  // la casella di ognuno: colonna, riga da 6px
             "pin": [], "zoom": 1 },
    "flt": { "g": [], "c": [], "s": [], "v": 2 }          // gruppi, categorie e stick SENZA spunta; vuoti = si vede tutto
  }],
  "vista": "v…"
}
```

Cosa fa l'import (`importJSON` in `app/stick-note.html`):
- **Sostituisci tutto** svuota gruppi, categorie, post-it e viste, poi importa. **Aggiungi** unisce: un gruppo con lo stesso nome (senza maiuscole e accenti) diventa lo stesso gruppo; post-it con un id già presente vengono saltati.
- Le categorie si ricreano per nome dentro il gruppo del post-it.
- Le immagini vengono accettate solo come data URL png/jpeg/webp/gif.
- I gruppi che restano fuori da ogni vista: con Aggiungi entrano nella vista attuale; con Sostituisci prendono una vista loro.
- `ord`: come sono ordinati gli stick — `az`, `za`, `new` (dal più nuovo), `old`, `mio`. Assente vuol dire `az`, o `mio` se c'è `manual: true`: le bacheche salvate prima del chip «Ordine» si leggono così senza conversioni.
- `lock` (sulla vista, accanto a `lay`): la vista è bloccata. Il lucchetto non tocca gli stick, ma mette in pausa nome, gruppi, elimina e duplica, e il trascinare e ridimensionare.
- `pin`: gli stick fissati, che tengono il loro posto quando gli altri si spostano (e non si trascinano).
- Il vecchio `riapri` (chi era aperto all'ultimo «Chiudi tutti») non c'è più: quel comando è stato sostituito da «Annulla»/«Avanti» e da «Solo aperti». Nei salvataggi vecchi viene semplicemente ignorato.
- Misure: `w` è la frazione della larghezza della griglia (con 5 colonne, 0.6 = 3 colonne); `h` in pixel, tra 60 e 6000. Senza misura un post-it aperto è un quadrato di due colonne.

## 2. Bozza (quello che produce l'agente)

Schema: `schema/bozza.schema.json`. Esempio: `tests/fixtures/bozza-esempio.json`.

```jsonc
{
  "gruppi": [{
    "nome": "Tirocinio",
    "categorie": [{ "nome": "Pratica", "colore": "#CFF0D8" }],        // colori solo dalla palette
    "postit": [{
      "titolo": "Registro ore", "descrizione": "Modello da copiare", "categoria": "Pratica",   // "" = Nota
      "sezioni": [
        { "tipo": "testo",    "titolo": "",      "testo": "…", "immagine": -1 },
        { "tipo": "elenco",   "titolo": "Passi", "testo": "primo\nsecondo", "immagine": -1 },   // una voce per riga
        { "tipo": "immagine", "titolo": "Foto",  "testo": "",  "immagine": 2 }   // indice del file caricato
      ],
      "fonti": [0, 2]                                                    // file da cui viene; [] nell'onboarding
    }]
  }],
  "viste": [{ "nome": "Tirocinio", "gruppi": ["Tirocinio", "Casa"], "aperti": ["Registro ore"], "ordine": ["Registro ore"] }]
}
```

Palette: `#FFF1A8 #CFF0D8 #FFD6E0 #CFE4FF #FFDDB8 #B8EBE3 #F3D1FF #FFC4C4`.

Regole che lo schema non può esprimere (le controlla `tools/valida.py`; il backend le usa dopo ogni risposta):
- 1–6 gruppi, nomi unici, massimo 30 caratteri; 1–4 viste; ogni gruppo in almeno una vista.
- Categorie: 2–6 per gruppo, colori diversi, mai "Nota", massimo 24 caratteri.
- Post-it: titolo unico nel gruppo, massimo 40 caratteri; descrizione massimo 90; 1–5 sezioni; nessuna sezione testo/elenco vuota.
- Viste: massimo 2 post-it aperti, massimo 6 in `ordine`.

Nota per l'API: inviare lo schema senza le chiavi `$schema`, `$id`, `title` in cima, e verificarlo con una chiamata reale prima di usarlo.

## 3. Convertitore `bozzaToBackup(bozza, files)` (nell'app)

Input: la bozza e la lista dei file caricati (stesso ordine degli indici). Output: un salvataggio v7 da passare a `importJSON` dopo l'anteprima.

1. Per ogni gruppo: `id = "g" + uid`; nomi tagliati a 30.
2. Per ogni categoria: `id = "u" + uid`, `grp` = gruppo, colore dalla palette (se non valido: primo colore libero).
3. Per ogni post-it: `id = "m" + uid`; `cat` = id della categoria con quel nome nel gruppo, altrimenti `"mio"`; `k` = titolo, `t` = descrizione.
4. Sezioni: sono tutte `text`. `testo` → niente stile, `elenco` → `stile: "lista"` (una voce per riga, i trattini davanti si tolgono), `immagine` → `imgs` con l'immagine del file `immagine` (compressa a WebP con la funzione che l'app già usa per gli upload), `s: "m"`. Indice fuori dai file o file non immagine: sezione scartata. Titoli tagliati a 60. Bozze vecchie: `codice` → `stile: "riga"`.
5. Post-it senza sezioni valide e senza descrizione: scartati. Titoli doppi nel gruppo: si aggiunge " (2)".
6. Viste: `sel` = id dei gruppi nell'ordine della bozza; `lay.open` e `lay.order` dai titoli (cercati nei gruppi della vista); `lay.manual = order non vuoto`; `size = {}`; `flt = {g:[], c:[], v:2}`; `name` tagliato a 30.
7. `vista` = la prima vista. Con "Metti in: vista attuale" (carica e riassumi) niente viste nuove: i gruppi nuovi vanno nella vista attuale tramite l'import.
8. Il risultato deve passare `tools/valida.py` (stesse regole, riscritte in JS nei test o richiamate da Playwright).

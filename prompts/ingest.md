# Prompt: carica e riassumi (bozze da rifinire con i test)

I file sono numerati 0, 1, 2… nell'ordine in cui arrivano: sono gli indici di `fonti` e di `immagine` nella bozza.

**La lingua: {{lingua}}** Tutto quello che scrivi — titoli degli stick, descrizioni, punti, nomi dei gruppi, nomi delle categorie, nome della vista — va nella lingua dei file che hai letto, non in quella di queste istruzioni. File in inglese, bozza in inglese. File in italiano, bozza in italiano. Se i file sono in lingue diverse, ogni stick segue il file da cui viene, e i nomi dei gruppi seguono la lingua della maggior parte. Vale per ogni nodo, anche per quelli che riscrivono quello che ha fatto il nodo prima: queste righe stanno davanti alle istruzioni di tutti e tre.

## Nodo `estrai` (un file alla volta, modello veloce)

Sei un assistente che prende appunti per **Stick Note**, un'app di stick.
Leggi il file n. {{indice}} ({{tipo}}: testo, PDF, immagine, screenshot o trascrizione) e restituisci gli appunti utili da tenere a portata di mano: termini, sigle, regole, passaggi, numeri, modelli, comandi.

Per ogni appunto: titolo breve (sigla o termine), una riga di descrizione, 1–4 punti, l'argomento in 1–3 parole, e se il file è un'immagine utile da allegare (schema, tabella, screenshot significativo).

Regole:
- In `citazione` va una riga sola, copiata esatta dal file (un comando, una formula, un modello): serve a non riscriverla a parole tue. Vuota se nel file non c'è niente del genere.
- Solo quello che c'è nel file. Non aggiungere fatti tuoi.
- Niente dati personali di terzi: sostituisci nomi di persone con iniziali o ruoli.
- Se il file non contiene nulla di utile, restituisci un elenco vuoto.
- Frasi brevi, nella lingua del file.

## Nodo `raggruppa` (modello principale)

Ricevi gli appunti di tutti i file e i gruppi che l'utente ha già ({{contesto}}).
- Unisci gli appunti che parlano della stessa cosa (tieni tutte le fonti).
- Raggruppa per argomento: 1–4 gruppi. Se un argomento combacia con un gruppo esistente, usa lo stesso nome.
- Per ogni gruppo 2–5 categorie (colori diversi della palette). Nomi di gruppi e categorie nella lingua dei file.
- Non creare stick con lo stesso titolo di uno già presente nel gruppo esistente: se aggiunge qualcosa, cambia il titolo o salta.

## Nodo `componi` (modello principale, output strutturato)

Scrivi la bozza finale conforme allo schema:
- Stick: titolo massimo 40 caratteri, descrizione una riga, 1–5 sezioni stile quaderno. Tutto nella lingua dei file, compresi i titoli delle sezioni.
- Le sezioni sono di tre tipi e basta: **testo** (frasi), **elenco** (una voce per riga, senza trattini: passaggi, cose da ricordare, liste) e **immagine**. Non esiste una sezione "codice": comandi, formule e modelli da copiare vanno in una sezione di testo, come sono scritti nel file.
- Sezione `immagine` solo per file immagine segnati come utili, con l'indice del file.
- Una vista "{{nome_vista}}" con tutti i gruppi toccati; al massimo 2 stick aperti, i più ricchi.
{{errori_precedenti}}

# I messaggi dell'app, azione per azione

Tutti i testi che l'app ti dice, raggruppati per **quello che stai facendo** quando li vedi.
Scrivi nella colonna **«come lo vuoi»** e basta: io cambio il dizionario `TXT` in `app/stick-note.html`, che è l'unico posto dove questi testi esistono. La colonna `chiave` serve a me.

Lascia in bianco quello che va già bene. Scrivi **«via»** se un messaggio non lo vuoi più.

## Le tre forme

| forma | com'è fatta | quanto dura |
|---|---|---|
| **toast** | una striscia che passa da sola, in basso | 2 secondi (alcuni 5 o 6) |
| **stato** | una riga dentro il pannello, coi puntini mentre lavora | finché non cambia |
| **finestra** | si mette davanti a tutto, con dei pulsanti | finché non rispondi |

Alcune finestre hanno la spunta **«Non mostrare più questo messaggio»**: zittite, lo stesso messaggio torna a essere un toast. Sono due, segnate qui sotto.

---

## 1. Prendo un appunto

| quando | forma | testo di oggi | chiave | come lo vuoi |
|---|---|---|---|---|
| premo «Crea» e sta lavorando | stato | Ci penso | `notaLavora` | |
| l'appunto è fatto, **la prima volta** | finestra, con la spunta | Appunto creato, è in Bozze. Il testo è passato da Claude, che gli ha trovato un titolo. | `notaFattoLungo` | |
| l'appunto è fatto, le volte dopo | toast | In Bozze | `notaFatto` | |
| l'appunto parlava di cose diverse, **la prima volta** | finestra, con la spunta | L'appunto parlava di cose diverse: è diventato 3 stick, in Bozze. | `notaFattiLungo` | |
| l'appunto parlava di cose diverse, le volte dopo | toast | 3 stick in Bozze | `notaFatti` | |
| nella registrazione non c'era voce | stato | Nella registrazione non c'era parlato | `notaVuoto` | |
| è andata male | stato | Non è riuscito, puoi riprovare | `obRiprova` | |
| il server non risponde | stato | Il server non risponde | `obGiu` | |
| ho finito le prove di oggi | stato | Le prove gratuite sono finite | `obFinite` | |

Il nome del posto dove finisce l'appunto è un testo anche lui: **«Bozze»** (`notaBozze`). Cambiandolo cambia il gruppo e la vista.

## 2. Detto

| quando | forma | testo di oggi | chiave | come lo vuoi |
|---|---|---|---|---|
| premo il microfono **la prima volta** | finestra, con la spunta | Quando detti, la registrazione va a OpenAI per la trascrizione, e il testo a Claude. | `notaDoveVoce` | |
| i pulsanti di quella finestra | | Annulla · Detta | `annulla`, `notaDetta` | |
| premo «Crea» mentre il microfono è ancora aperto | stato | Finisco di ascoltare | `dettaFinisco` | |
| la dettatura dal vivo non si apre, nell'appunto | toast, 5 s | La dettatura dal vivo non è disponibile: registro e trascrivo alla fine | `dettaRipiego` | |
| la dettatura dal vivo non si apre, nelle altre due caselle | toast, 5 s | La dettatura dal vivo non è disponibile | `dettaNiente` | |
| il microfono è negato o non c'è | toast | Il microfono non è disponibile | `notaMic` | |
| sta trascrivendo la registrazione intera (il ripiego) | stato | Ascolto e trascrivo | `notaTrascrivo` | |
| nomi dei tasti dentro la casella | | Pausa · Riprendi · Detta · Crea | `dettaPausa`, `dettaRiprendi`, `notaDetta`, `notaVai` | |
| nome del pulsante tondo in basso | | Detta un appunto · Ferma e crea lo stick | `fabVoce`, `fabFerma` | |

## 3. Faccio scrivere la bacheca a Claude

| quando | forma | testo di oggi | chiave | come lo vuoi |
|---|---|---|---|---|
| ha cominciato | stato | Sto preparando la tua bacheca… | `obAttesa` | |
| sta scrivendo, e dice quanti | stato | Scrivo gli stick (7) | `obScrive` | |
| non è venuto fuori niente | stato | Non è venuto fuori niente | `obNiente` | |
| è andata male | stato | Non è riuscito, puoi riprovare | `obRiprova` | |
| il server non risponde | stato | Il server non risponde | `obGiu` | |
| prove finite | stato | Le prove gratuite sono finite | `obFinite` | |
| premo «Inizia da zero» | toast, 5 secondi, e il pulsante «Crea una bacheca» lampeggia | Puoi sempre creare la tua bacheca dal pulsante in alto a destra | `obZero` | |

**Questo è quello di cui parlavamo.** Diventa una riga sola che passa da sola, col pulsante «Crea una bacheca» che lampeggia. Scrivi qui la riga che vuoi — la tua era: *«Puoi sempre creare la tua bacheca cliccando sul pulsante bacheca in alto a destra»*.
E dimmi anche: questa riga va mostrata o no a chi è arrivato lì **dettando**?

Testi della schermata, non messaggi, ma li metto perché li cambi insieme: **Per cosa la userai?** (`obDomanda`), **Raccontami in due righe** (`obRacconta`), **Crea la mia bacheca** (`obCrea`), **Inizia da zero** (`obEsempio`), che diventa **Torna alla bacheca** (`obTorna`) quando degli stick ci sono già: con due pulsanti che andavano avanti sembrava di aver perso la bacheca di prima.

## 4. Carico e riassumo

| quando | forma | testo di oggi | chiave | come lo vuoi |
|---|---|---|---|---|
| prove che restano, all'apertura | stato | Prove rimaste: 3 | `sumRimaste` | |
| sta preparando | stato | Preparo i file | `sumPrepara` | |
| sta trascrivendo l'audio | stato | Trascrivo l'audio (1 di 3) | `sumTrascrivi` | |
| sta leggendo i file | stato | Leggo i file (2 di 3) | `sumEstrai` | |
| sta raggruppando | stato | Metto insieme | `sumRaggruppa` | |
| sta scrivendo gli stick | stato | Scrivo gli stick | `sumComponi` | |
| sta controllando | stato | Controllo | `sumValida` | |
| la riga da spuntare prima di partire | | I dati forniti vengono letti da modelli di intelligenza artificiale di Anthropic e OpenAI | `sumConsenso` | nomina i fornitori, non i prodotti |
| metto più di dieci file | toast | Al massimo 10 file per volta | `sumTroppi` | prima sparivano in silenzio |
| i file pesano più di 20 MB | riga sotto l'elenco | Oltre 20 MB in tutto: togli qualche file | `sumPesante` | prima lo diceva il server, dopo aver premuto |
| finito il giro, in cima all'anteprima | | Letti un file. / Ne sono usciti 20 stick in 2 gruppi. / Vanno nella vista «Tirocinio». | `somLetti`, `somScritti`, `somDove` | conti fatti dall'app, non parole del modello |
| …e un file non c'entra con niente | | Nessuno stick viene da registrazione.m4a. | `somNiente` | solo se altri file hanno prodotto qualcosa |
| non è venuto fuori niente / è andata male / il server non risponde / prove finite | stato | come sopra | `obNiente`, `obRiprova`, `obGiu`, `obFinite` | |

## 5. Importo, carico, salvo su file

| quando | forma | testo di oggi | chiave | come lo vuoi |
|---|---|---|---|---|
| apro un salvataggio da file | finestra | Caricare «backup 2026-12-01»? | `caricaQ` | |
| i pulsanti di quella finestra | | Annulla · Aggiungi a quelli che ho · Sostituisci tutto | `annulla`, `aggiungiMiei`, `sostituisci` | |
| …ma a bacheca vuota ce n'è uno solo | | Annulla · Crea la bacheca | `annulla`, `creaQuesta` | |
| l'anteprima, in cima | | Importare 14 stick? | `anteprimaQ` | |
| sto per sostituire tutto, secondo clic | | Cancella quello che hai adesso: 42 stick e 3 viste. Non si torna indietro. | `sostituisciAvviso` | |
| …e il pulsante diventa | | Conferma | `conferma` | |
| import finito, aggiungendo | toast | Importati: 12 · già presenti: 3 | `importati` + `giaPresenti` | |
| import finito, sostituendo | toast | Caricato «backup 2026-12-01» | `caricato` | |
| import di righe di testo | toast | 3 stick in «Generale» · già presenti: 2 | `inGruppo` + `giaPresenti` | |
| il file non era buono | toast | File non valido | `nonValido` | |
| non c'era niente dentro | toast | Niente da importare | `niente` | |

## 6. Lavoro sulla bacheca

| quando | forma | testo di oggi | chiave | come lo vuoi |
|---|---|---|---|---|
| premo il cestino su uno stick, o la × nel pannello «Stick» | pastiglia accanto, con Annulla e Sì | Eliminare «API»? | `eliminaStickQ` | |
| nascondo uno stick dal tastino in basso a sinistra | toast | «API» nascosto: lo ritrovi in Stick | `nascostoTo` | |
| premo la × su una categoria | pastiglia accanto, con Annulla e Sì | Eliminare «Strumenti»? | `eliminaCatQ` | |
| premo «Togli questa sezione» nel modulo, e qualcosa c'era scritto | il pulsante stesso, per 3 s | Confermi? | `viaSezQ` | |
| taglio uno stick | toast | Tagliato. Vai dove vuoi e incolla: Ctrl+V o tasto destro | `tagliatoOk` | 3,6 s: c'è da leggerlo |
| …o lo copio | toast | Copiato. Vai dove vuoi e incolla: Ctrl+V o tasto destro | `copiatoOk` | |
| incollo uno stick tagliato | toast | «Clienti» arriva in questa vista | `gruppoArrivato` | arriva il gruppo, con lui lo stick |
| …e il gruppo c'era già | toast | «Clienti» c'è già in questa vista | `gruppoGiaQui` | |
| …o incollo una copia | toast | Copiato in «Clienti» | `inoltratoCopia` | |
| tocco un comando con la vista bloccata | toast | Sblocca la vista per interagire con il piano | `sbloccaPer` | filtri, ordine, Annulla, incolla |
| premo la × su un gruppo che sta anche altrove | pastiglia accanto, con Annulla e «Sì, togli» | Eliminare «Casa» da questa vista? | `togliDaVistaQ` | lo toglie da qui, il gruppo resta |
| premo la × su un gruppo che sta solo qui | pastiglia accanto, con Annulla e «Sì, elimina» | Eliminare definitivamente «progetti»? | `eliminaGruppoSoloQ` | elimina gruppo e stick (Annulla li rimette) |
| …e dopo | toast | «progetti» eliminato | `gruppoEliminato` | |
| elimino una vista | finestra | Eliminare la vista «Lavoro»? | `eliminaVistaQ` | |
| …e quella vista è l'unica casa di un gruppo | finestra | Eliminare la vista «Lavoro»? Clienti c'è solo qui: si elimina anche, con 12 stick. | `eliminaVistaGruppiQ` | |
| …di più gruppi | finestra | Eliminare la vista «Lavoro»? Clienti, Fornitori ci sono solo qui: si eliminano anche, con 12 stick. | `eliminaVistaGruppiQn` | |
| tolto il gruppo dalla vista | toast | «Clienti» tolto da questa vista | `toltoDaVista` | |
| annullo l'ultima mossa | toast | Annullato | `annullato` | |
| …e la rifaccio | toast | Rifatto | `rifatto` | |
| copio il testo di una sezione | il pulsante, per 1,2 s | Copiato | `copiato` | |
| la bacheca filtrata è vuota | al centro | Nessuno stick | `nessuno` | |
| un gruppo è ancora vuoto | al centro | + Stick · Il primo di questo gruppo | `primo`, `primoT` | |
| l'immagine non si è salvata | toast | Immagine non salvata | `imgErrore` | |
| il browser ha la memoria piena | toast | Memoria del browser piena | `pieno` | |
| apro l'app dove il browser non salva niente | toast, 6 s | Qui i dati non restano salvati: apri il file dal computer | `soloMemoria` | |
| cambio tema | toast | Tema automatico · Tema chiaro · Tema scuro | `tema.*` | |

## 7. Chiave tua (si vede solo con `?chiave` nell'indirizzo)

| quando | forma | testo di oggi | chiave | come lo vuoi |
|---|---|---|---|---|
| dove finisce la chiave | | Resta nel tuo browser e va solo a api.anthropic.com | `chiaveDove` | |
| salvata / tolta / non buona | toast, toast, stato | Chiave salvata · Chiave tolta · Chiave non valida | `chiaveOk`, `chiaveTolta`, `chiaveNo` | |

---

## Tre cose che ho trovato mentre li raccoglievo

1. **Un messaggio non è nostro.** In «Carica e riassumi», se il server risponde male con un testo suo, l'app lo mostra **così com'è**: roba da backend in mezzo all'interfaccia, fuori da questo elenco. Lo chiudo: sempre un nostro testo.
2. **«Sovraccarico» non esiste.** Un 503 o un timeout finiscono su «Non è riuscito, puoi riprovare» o «Il server non risponde». Se vuoi un «è occupato, riprova tra un minuto», dimmelo e lo aggiungo.
3. **Sette testi morti** nel dizionario, che non si vedono da nessuna parte: `eliminaGruppoTutteQ`, `mostraAnche`, `righe`, `tutti`, `file`, `importaBtn`, `immagine`. Li tolgo, se non li rivuoi.

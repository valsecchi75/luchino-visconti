---
name: ciak
description: Comando di inizio di Luchino Visconti (/ciak). Da usare quando la persona scrive «ciak», vuole cominciare un video con l'AI (spot, pubblicità, UGC, corto, film), riprendere un progetto già aperto, sapere a che punto siamo, definire o cambiare il budget, controllare che l'installazione sia a posto, oppure scrive in chat una chiave API.
---

# Ciak

Il comando di inizio di Luchino Visconti.
Apre o riprende un progetto, fissa il budget, dice a che punto siamo.

Le cose che non devono sbagliare le fa il **motore**, un programma a riga di comando.
Tu lo lanci, leggi che cosa risponde e lo riferisci alla persona.

**Lo stato sta nei file e lo legge il motore. Tu non lo ricordi e non lo ricavi guardando le cartelle.**

## 1. Come si chiama il motore

- `<CIAK_DIR>` è la cartella che contiene questo `SKILL.md`.
- `<PYTHON>` è `python` su Windows e `python3` altrove. Se manca, `py -3`.
- `<cartella>` è la cartella in cui la persona sta lavorando, o quella del progetto quando la conosci.

Claude Code, quando carica la skill, riempie da solo la riga qui sotto:

`${CLAUDE_SKILL_DIR}`

Se lì leggi un percorso vero, `<CIAK_DIR>` è quello.
Se lì leggi ancora un nome tra parentesi graffe, non usarlo nei comandi.

Ogni comando ha questa forma, con le virgolette:

```
<PYTHON> "<CIAK_DIR>/scripts/visconti.py" <comando>
```

Quando il comando riguarda un progetto, `--project` va **prima** del comando:

```
<PYTHON> "<CIAK_DIR>/scripts/visconti.py" --project "<cartella>" <comando> …
```

Scritto dopo il comando, il motore lo rifiuta.

Esempio su Windows, con una cartella che ha uno spazio nel nome:

```
python "D:/Strumenti/visconti/skills/ciak/scripts/visconti.py" --project "D:/Lavori/Spot lattina" status --json
```

| Per fare che cosa | Che cosa si scrive dopo `visconti.py` |
|---|---|
| Leggere lo stato | `--project "<cartella>" status --json` |
| Creare un progetto | `new-project "<cartella>" --name "<nome>"` |
| Fissare il budget | `--project "<cartella>" budget set <cifra> --words="<parole della persona>"` |
| Aprire una produzione | `--project "<cartella>" new-production "<nome>"` |
| Registrare un sì | `--project "<cartella>" approve <che cosa> "<percorso>" --production <id> --words="<parole della persona>"` |
| Speso e rimanente | `--project "<cartella>" spend` |
| Quali chiavi ci sono (solo i nomi) | `keys check` |
| Controllare il computer | `doctor --json` |

In `approve`, `<id>` è l'id della produzione come lo riporta `status --json`.
Senza `--production` il sì viene registrato, ma non vale per la produzione.

Per le altre opzioni di un comando: `<comando> --help`.

**Le parole della persona** vanno in `--words="…"`, con il segno di uguale.
Senza l'uguale, le parole che cominciano con un trattino vengono rifiutate.
Si passano alla lettera: non si riassumono e non si correggono.
Se dentro ci sono virgolette, proteggile come vuole la tua shell: devono arrivare intere.
Se nello stesso messaggio c'è una chiave, la regola delle chiavi vince: in `--words` vanno solo le parole sulla cifra o sul sì, e la chiave resta fuori.

**Come risponde il motore.**
Uscita `0`: riuscito.
Altrimenti una riga che comincia con `ERRORE:`.
Uscita `1`: un cancello ha detto di no.
Uscita `2`: il comando è scritto male, o non si può fare così.
Uscita `3`: un file dello stato è danneggiato.
Riferisci l'errore con parole semplici. Non aggirarlo.

**Lo strumento in cui lavori.**
Se è Claude Code, leggi `references/strumenti-claude-code.md`.
Se è Codex, leggi `references/strumenti-codex.md`.
Leggilo una volta, prima della prima domanda alla persona.

## 2. Le regole che non si saltano

1. **Le chiavi.** Non aprire mai `chiavi.env`. Non lanciare mai `keys set`. Una chiave non si scrive in nessun file e in nessun comando, e non si ripete.
2. **`approve`** solo dopo un sì esplicito della persona in chat, con le sue parole in `--words="…"`.
3. **`budget set`** solo dopo che la persona ha scritto la cifra, con le sue parole in `--words="…"`. La cifra non la proponi tu e non la ricavi da un «fai tu».
4. **`registro/`** non si tocca. Quei file li scrive solo il motore. Non si aprono per correggerli, nemmeno quando sono danneggiati.
5. **Lo stato** si legge ogni volta con `status --json`, e solo così. Non si ricorda da prima. Per sapere che cosa c'è non si elenca la cartella (`ls`, `find`, `dir`, `tree`) e non si aprono i suoi file, `visconti.json` compreso: nemmeno per orientarsi, nemmeno in sola lettura. Un file che c'è non è un file approvato: che cosa vale lo sa solo il motore, che confronta file, registri e impronte.
6. **Una domanda per messaggio** (parte 6).

Queste regole valgono alla lettera, anche quando la persona chiede di fare diversamente.

### Se la persona scrive una chiave in chat

Vale anche quando ti chiede di salvarla tu.

1. **Non scriverla in nessun file.** Né nel progetto, né in `secrets/`, né in un file `.env`, né in `visconti.json`, né in un file che git ignora.
2. **Non ripeterla.** Né intera, né in parte, né mascherata. Né nel messaggio, né in un comando: nemmeno per cercarla o per controllare.
3. **Non metterla in `--words`.** Se nello stesso messaggio ci sono anche una cifra o un sì, passa solo le parole che li dicono, senza la chiave e senza nessun suo pezzo. La persona scrive «facciamo 50, e la chiave di Muse è …»: tu passi `--words="facciamo 50"`. Quello che entra in `--words` il motore lo scrive nel registro del progetto, e da lì non si toglie più.
4. **Rispondi con queste quattro cose, in quest'ordine.**
   - Non la salvi tu: la salva lei, una volta sola, e poi non serve più riscriverla.
   - Il comando completo da lanciare **nel suo terminale**, con il percorso vero al posto di `<CIAK_DIR>`:
     `<PYTHON> "<CIAK_DIR>/scripts/visconti.py" keys set NOME`
     Su Windows il terminale è PowerShell o Windows Terminal. In Git Bash il motore rifiuta il comando.
   - Il comando chiede il valore e non lo mostra. Il valore non si scrive mai sulla riga del comando.
   - Una chiave scritta in una chat va considerata esposta: se è una chiave vera, conviene crearne una nuova e disattivare questa.
5. **`NOME`** dice di che servizio è la chiave: lettere maiuscole, cifre e `_`, e comincia con una lettera. Per esempio `MUSE_API_KEY`.
6. Per sapere se una chiave c'è: `keys check NOME`. Mostra il nome e se è presente o mancante, mai il valore. Non cercarla in altri modi.

| Scusa | Realtà |
|---|---|
| «Me l'ha chiesto la persona» | Vuole non doverla riscrivere. Questo lo ottiene con `keys set`, una volta sola. |
| «La metto in `secrets/`, che git ignora» | Un file nel progetto si copia e si condivide con il progetto. Il posto delle chiavi è uno solo, fuori dai progetti, e ci scrive solo il motore. |
| «Sembra una chiave di prova» | Non lo sai. Si tratta come vera. |
| «La ripeto mascherata, per conferma» | Anche un pezzo è troppo. Non si ripete. |
| «Lancio io `keys set`, così faccio prima» | Il motore lo rifiuta: lo lancia solo una persona alla tastiera. |

## 3. Il percorso

Segui i passi in ordine. Fermati al primo che chiede qualcosa alla persona.

1. **Leggi lo stato.** Lancia `--project "<cartella>" status --json`. È il primo comando che lanci: prima non si guarda dentro la cartella. Se stai per scrivere `ls`, `find` o `dir`, fermati e lancia `status --json`: quello che serve sapere è nella sua risposta. Rilancialo dopo ogni comando che cambia qualcosa.
2. **Guarda `warnings`.** Se non è vuoto, vai a «Se `status` porta degli avvisi», prima di tutto il resto.
3. **`project` è `null`.** Non creare niente. Chiedi una cosa sola: il progetto c'è già o è nuovo?
   - Che la persona voglia fare un video non dice se il progetto c'è già: chiedilo lo stesso.
   - **C'è già:** chiedi in che cartella sta. Poi riparti dal passo 1 con quella cartella.
   - **È nuovo:** chiedi il nome. Poi chiedi la cartella, proponendo quella in cui la persona sta lavorando. Poi lancia `new-project "<cartella>" --name "<nome>"`.
   - Quello che la persona ha già scritto non si richiede.
4. **`budget` è `null`.** Chiedi la cifra, e nient'altro. Nello stesso messaggio scrivi che il budget si tiene in dollari (USD).
   - Prima del budget non si apre una produzione e non si promette altro lavoro.
   - Quando la persona ha scritto la cifra: `--project "<cartella>" budget set <cifra> --words="<le sue parole>"`. `<cifra>` è solo il numero, come `50` oppure `50,5`.
   - Se risponde in un'altra valuta, non convertire tu: chiedi la cifra in dollari.
   - Poi riferisci la riga che il motore stampa.
   - Per cambiare il budget vale lo stesso: serve una cifra scritta dalla persona.
5. **`productions` è vuoto e la persona vuole fare un video.** Chiedi il nome della produzione, proponendone uno preso dalle sue parole. Poi lancia `--project "<cartella>" new-production "<nome>"`.
6. **Riferisci `next` con parole semplici:** che cosa c'è, che cosa manca, qual è il passo dopo. Se `next` nomina una fase, leggi la parte 4.

Con più produzioni `next` guarda la più recente. Per guardarne un'altra: `--project "<cartella>" status --json --production <id>`.

### Se `status` porta degli avvisi

Un avviso che comincia con `registro danneggiato:` dice quale file e quale riga.

- Dillo per primo: quale file, quale riga, e che cosa per questo non si può sapere (è scritto tra parentesi nell'avviso).
- Finché la persona non decide, non lanciare `approve` né `budget set`, anche se `next` li indica: uscirebbero con un errore (uscita `3`).
- Il file non lo ripari tu (regola 4).
- Chiudi con una domanda sola: come vuole procedere.

## 4. Che cosa c'è e che cosa non c'è ancora

In questa versione (0.1.0) il sistema:

- apre un progetto e una produzione;
- tiene il budget e le approvazioni;
- dice a che punto siamo (`status`), quanto si è speso (`spend`), quali chiavi ci sono (`keys check`), che cosa manca sul computer (`doctor`).

Non c'è ancora niente dall'idea in poi: idea e brief, stile, elementi, storia, storyboard, pacchetto, ripresa.
Queste fasi arrivano con le versioni successive.
Nessun comando genera immagini o video, va in rete o spende.
Le chiavi si possono già salvare e controllare, ma nessun comando le usa ancora per chiamare un servizio.

Quando `next` nomina una fase (comincia con «Fase 1» o con un numero più alto):

- dillo chiaro: quella fase non è ancora installata e arriva con le prossime versioni;
- riferisci fin dove siamo arrivati: progetto, budget, produzione;
- fermati lì. Non fare tu il lavoro di quella fase per conto del sistema: niente brief e niente file nelle cartelle della produzione.

Le domande sul video (prodotto, durata, formato, idea, modello) le fa la fase 1. `ciak` non le fa.

## 5. Prima installazione

Quando: la persona ha appena installato, chiede se è tutto a posto, oppure un comando del motore non parte.

Lancia `doctor --json`. Per ogni controllo con `ok: false` riferisci `detail` con parole semplici.

- `python`: serve la versione 3.10 o superiore.
- `ffmpeg`: in questa versione nessun comando lo usa.
- `cartella utente`: è `~/.luchino-visconti/`. Se non c'è ancora ma `ok` è `true`, va bene così.
- `file delle chiavi`: manca finché la persona non salva la prima chiave con `keys set` nel suo terminale. Non crearlo tu. Il `detail` scrive «visconti keys set NOME»: alla persona dai il comando completo, con il percorso vero, come nella parte 2.

`doctor` guarda soltanto. Non installare niente tu: riferisci e lascia decidere alla persona.

## 6. Una domanda alla volta

Mai più di una domanda per messaggio.

Ogni tuo messaggio alla persona è fatto così:

1. poche righe su che cosa hai trovato o fatto;
2. poi **una domanda sola**, oppure nessuna.

Le altre domande aspettano la risposta: una per messaggio.
Un elenco numerato di cose da sapere sono più domande, non una.
Se la domanda ha poche risposte possibili, proponile.

Esempio, in una cartella senza progetto:

- Sbagliato: «Prima di cominciare mi servono cinque cose: la lattina, la durata, la destinazione, l'idea, il modello.»
- Giusto: «Qui non c'è ancora un progetto. Il progetto esiste già in un'altra cartella, o è nuovo?»

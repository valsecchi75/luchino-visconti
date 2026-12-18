# Luchino Visconti

**Un regista di produzione per i video fatti con l'AI.** Porta una persona dall'idea alle clip finite (pubblicità, UGC, cortometraggio, film) con una conversazione a domande e risposte, dentro l'editor in cui lavora già: Claude Code o Codex.

Non è un generatore di video. È il sistema che sta intorno ai generatori: tiene ordinato il progetto, chiede il permesso prima di ogni passo importante, ricorda che cosa è stato approvato e ferma la spesa quando supera il tetto che hai deciso tu.

> **Versione 0.1.0: le fondamenta.** Oggi ci sono il motore e il comando d'inizio `/ciak`: aprono un progetto, fissano il tetto di spesa, registrano le approvazioni e dicono a che punto sei. Le fasi creative (idea, stile, storia, storyboard, ripresa) arrivano con le prossime versioni. In questa versione **nessun comando genera immagini o video, va in rete o spende denaro.**

---

## Perché esiste

Chi produce un video con l'AI oggi salta da una chat all'altra: un prompt qui, un'immagine di riferimento là, un take buono che una settimana dopo non si ritrova. Il lavoro si perde tra una sessione e l'altra, e il modello linguistico, nelle conversazioni lunghe, dimentica le regole.

Luchino Visconti mette ordine con tre idee.

1. **Un archivio che dura.** Stile, personaggi, prodotti e luoghi approvati una volta restano in una libreria e si riusano in tutti i video dello stesso progetto.
2. **Lo stato sta nei file, non nella memoria della chat.** Che cosa esiste, che cosa è approvato e che cosa manca lo calcola il motore leggendo il disco. Si riprende un lavoro in una chat nuova, o in un altro strumento, senza perdere niente.
3. **Le regole che non si devono rompere le fa rispettare un programma, non la buona volontà del modello.** Il modello conversa; il motore controlla.

## Come funziona

Il lavoro è diviso in fasi. Ognuna si chiude con un **cancello**: il tuo sì, che il motore registra insieme all'**impronta** (hash) dei file che hai visto. Se un file cambia dopo il sì, l'approvazione non vale più: «modificato» non è «approvato».

| # | Fase | Che cosa succede | Cancello |
|---|---|---|---|
| 0 | Avvio (`/ciak`) | Progetto nuovo o già aperto; tetto di spesa; a che punto siamo | il tetto di spesa |
| 1 | Idea | Un'intervista, una domanda alla volta, con risposte proposte. Ne esce il brief | il brief |
| 2 | Stile | Dagli esempi che mandi al blocco di stile, con un'immagine di prova | lo stile |
| 3 | Elementi | Schede di personaggi, prodotti, oggetti e luoghi | una per elemento |
| 4 | Storia | Soggetto e sceneggiatura, poi una critica indipendente del ritmo | la storia |
| 5 | Storyboard | Inquadrature con durata, camera, azione, emozione, elementi in scena | lo storyboard |
| 6 | Pacchetto | Ogni inquadratura tradotta nel prompt del modello scelto, con le referenze | ogni spesa |
| 7 | Ripresa | Generazione, controllo del take, rifacimenti limitati | ogni clip |

**In questa versione c'è la fase 0.** Le altre sono il progetto delle prossime versioni.

Tra un cancello e l'altro il sistema lavora da solo; si ferma solo ai cancelli.

## Che cosa c'è in questa versione

### Il motore

Un programma a riga di comando in Python, **solo libreria standard**: non c'è niente da installare oltre a Python. Sta in `skills/ciak/scripts/visconti.py`.

| Comando | Che cosa fa |
|---|---|
| `new-project "<cartella>" --name "<nome>"` | Crea un progetto: il file `visconti.json`, la cartella dei registri e un `.gitignore` che tiene fuori chiavi e file pesanti |
| `new-production "<nome>"` | Apre una produzione (un singolo video) dentro il progetto, con le sue cartelle di lavoro |
| `budget set <importo> --words="<parole>"` | Fissa il tetto di spesa, in dollari, e registra le tue parole esatte |
| `approve <che cosa> "<percorso>" --production <id> --words="<parole>"` | Registra un sì: che cosa, le tue parole, la data e l'impronta di ogni file approvato |
| `spend` | Quanto è stato speso, quanto resta, per quale produzione |
| `status` | Lo stato del progetto e il passo successivo, ricavati dai file. Con `--json` lo dà in JSON |
| `keys check` | Quali chiavi dei servizi ci sono e quali mancano: solo i nomi, mai i valori |
| `keys set <NOME>` | Salva una chiave. Lo lanci tu nel tuo terminale (su Windows: PowerShell o Windows Terminal, non Git Bash): il valore si scrive senza vederlo e non passa mai dalla chat |
| `doctor` | Controlla il computer: Python, ffmpeg, la cartella dell'utente, il file delle chiavi |

`--project "<cartella>"` dice in quale progetto lavorare e va scritto **prima** del comando. Ogni comando ha il suo aiuto: `<comando> --help`.

Il motore esce con `0` quando riesce. Quando un comando non riesce scrive una riga che comincia con `ERRORE:` ed esce con `2` (comando scritto male, o operazione che non si può fare, compresi gli errori del disco) o con `3` (un file dello stato è danneggiato, o un errore inatteso). L'uscita `1` è riservata ai cancelli di spesa, che arrivano con le prossime versioni. Lanciato senza comando, il motore mostra l'aiuto.

### La skill `ciak`

`skills/ciak/SKILL.md` insegna all'agente come condurre la conversazione: una domanda per messaggio, parole semplici, il motore lanciato per ogni cosa che conta e il risultato riferito senza aggirare gli errori. In Claude Code si richiama con `/visconti:ciak` o con `/ciak`; in entrambi gli strumenti parte anche quando scrivi «ciak» o dici che vuoi fare un video.

Due file di riferimento spiegano che cosa cambia tra Claude Code e Codex (permessi, sandbox, come si richiama una skill).

### I registri

Ogni progetto ha una cartella `registro/` per i file a sola aggiunta. `approvals.jsonl` nasce al primo sì, e anche fissare il tetto di spesa è un sì. I registri della spesa (`spend.jsonl`) e dei lavori mandati ai modelli (`jobs.jsonl`) arrivano con la generazione. Li scrive solo il motore; quello che ci entra non si riscrive. Così resta sempre la traccia di chi ha detto sì, a che cosa e con quali parole.

### Com'è fatto un progetto

```
<progetto>/
  visconti.json          nome, data, firma, tetto di spesa
  libreria/              stile, personaggi, oggetti, luoghi (riusabili)
  produzioni/
    <AAAA-MM-GG>-<nome>/
      01-idea/  02-storia/  03-storyboard/  04-pacchetti/  05-riprese/  clip-approvate/
  registro/              approvazioni e spesa, scritti solo dal motore
  .gitignore             esclude chiavi e riprese
```

## Sicurezza e riservatezza

- **Il plugin è gratuito e non incassa niente.** Non contiene sistemi di pagamento. Il «tetto di spesa» è un limite che metti tu a quanto vuoi spendere nei servizi di generazione che userai con le tue chiavi: serve a fermare la spesa, non a farla.
- **In questa versione nessun comando va in rete.** Il motore legge e scrive solo file sul tuo computer.
- **Le chiavi non passano mai dalla chat.** Le scrivi tu nel terminale con `keys set`, senza vederle. Stanno fuori da ogni progetto, nella tua cartella utente (`~/.luchino-visconti/`). Il motore mostra solo i nomi delle chiavi, mai i valori; `doctor` controlla che il file ci sia, senza aprirlo.
- **Le chiavi sono salvate in un file di testo semplice** (`~/.luchino-visconti/secrets/chiavi.env`). Altrove il motore lo rende leggibile solo da te; su Windows vale la protezione della tua cartella utente. La cartella si può spostare con la variabile d'ambiente `VISCONTI_HOME`.
- **Se scrivi una chiave in chat,** la skill ti dice di non farlo, non la ripete e ti indica come salvarla in modo corretto.
- **Niente di nascosto.** Nessuna telemetria, nessuna dipendenza esterna, nessun codice scaricato all'avvio. Il codice è tutto qui, leggibile.
- **Nessun nome nei progetti.** Se non indichi chi firma, progetti e approvazioni sono firmati «Luchino Visconti».
- **Le tue parole restano nel progetto.** Ogni sì viene registrato con le parole esatte che hai scritto, in `registro/`. Se metti un progetto sotto git e lo pubblichi, pubblichi anche quelle.

## Installazione

Serve **Python 3.10 o superiore**. Per le fasi video future servirà anche **ffmpeg**; `doctor` ti dice se lo trova.

Scarica il repository in una cartella del tuo computer:

```
git clone https://github.com/valsecchi75/luchino-visconti.git
```

### In Claude Code

```
claude plugin marketplace add "<cartella di luchino-visconti>"
claude plugin install visconti@luchino-visconti
```

Poi, in una sessione, scrivi `/visconti:ciak` (o `/ciak`).

Claude Code chiede il permesso prima di lanciare il motore. Se vuoi evitarlo per i soli comandi del motore, puoi aggiungere una regola di permesso limitata a `visconti.py`.

### In Codex

```
codex plugin marketplace add "<cartella di luchino-visconti>"
codex plugin add visconti@luchino-visconti
```

Codex lavora su una copia fatta al momento dell'installazione: dopo un aggiornamento del repository va reinstallato.

Nota: la sandbox predefinita di Codex non permette di scrivere nella cartella utente `~/.luchino-visconti/`, dove stanno le chiavi. `keys set` va lanciato in un terminale normale.

### Usare il motore da solo

Il motore funziona anche senza nessun agente:

```
python "skills/ciak/scripts/visconti.py" doctor
python "skills/ciak/scripts/visconti.py" new-project "D:/Lavori/Spot lattina" --name "Spot lattina"
python "skills/ciak/scripts/visconti.py" --project "D:/Lavori/Spot lattina" status
```

## Test

Dalla radice del repository:

```
python -m unittest discover -s tests -v
```

Sono 196 test. Su Windows uno viene saltato, perché lì i permessi dei file del tipo `0o600` non esistono.

## Che cosa arriva dopo

- **La fetta stretta:** uno spot di 15 secondi dall'idea alla clip approvata, con la generazione fatta a mano dalla persona: idea, stile, scheda prodotto, storia, storyboard, pacchetto, controllo del take.
- **Il registro dei modelli e la prima generazione via API**, con un codice di conferma prima di ogni spesa e il costo scritto accanto a ogni file.
- **I provini:** un dizionario delle inquadrature, provato modello per modello.
- **La bacheca:** una pagina che mostra libreria, produzioni, storyboard, take e spesa.
- **Il mestiere per intero:** tutte le skill di regia, il lessico del cinema, le interviste per ogni forma d'opera.

## Licenza

MIT: puoi usarlo, modificarlo e ridistribuirlo, mantenendo l'avviso di licenza. Il testo è nel file `LICENSE`.

## Il nome

Omaggio a un grande regista italiano. Il progetto non ha legami con lui, con i suoi eredi o con chi ne gestisce l'opera.

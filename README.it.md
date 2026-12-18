<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
  <img alt="Luchino Visconti: idea, storia, storyboard, clip. Per Claude Code e Codex." src="assets/banner-light.svg" width="100%">
</picture>

[English](README.md) · **Italiano**

### Un regista di produzione per i video fatti con l'AI, dentro il tuo editor.

Dalla prima idea alle clip approvate (pubblicità, UGC, cortometraggi, film) con una conversazione guidata in **Claude Code** o **Codex**.

[![Versione](https://img.shields.io/badge/versione-0.1.0-C9A227?style=flat-square)](#che-cosa-arriva-dopo)
[![Licenza: MIT](https://img.shields.io/badge/licenza-MIT-1A1714?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-1A1714?style=flat-square)](#installazione)
[![Dipendenze: nessuna](https://img.shields.io/badge/dipendenze-nessuna-1A1714?style=flat-square)](#sicurezza-e-riservatezza)
[![Test: 196](https://img.shields.io/badge/test-196-1A1714?style=flat-square)](#test)

[Perché](#perché) · [Come funziona](#come-funziona) · [Installazione](#installazione) · [Comandi](#il-motore) · [Sicurezza](#sicurezza-e-riservatezza) · [Che cosa arriva dopo](#che-cosa-arriva-dopo)

</div>

---

> [!NOTE]
> **Versione 0.1.0: le fondamenta.** Contiene il motore e il comando d'inizio `/ciak`. Insieme aprono un progetto, fissano il tetto di spesa, registrano le approvazioni e dicono a che punto sei.
> Le fasi creative (idea, stile, storia, storyboard, ripresa) arrivano con le prossime versioni.
> In questa versione **nessun comando genera immagini o video, va in rete o spende denaro.**

## Perché

Chi produce un video con l'AI oggi salta da una chat all'altra: un prompt qui, un'immagine di riferimento là, un take buono che una settimana dopo non si ritrova. Il lavoro si perde tra una sessione e l'altra. Nelle conversazioni lunghe il modello linguistico dimentica le regole.

Luchino Visconti non è un generatore di video. È il sistema che sta *intorno* ai generatori, e si regge su tre idee:

<table>
<tr>
<td width="33%" valign="top">

**Un archivio che dura**

Stile, personaggi, prodotti e luoghi si approvano una volta. Poi restano in una libreria e si riusano in tutti i video dello stesso progetto.

</td>
<td width="33%" valign="top">

**Lo stato sta nei file**

Che cosa esiste, che cosa è approvato e che cosa manca lo calcola il motore da quello che c'è sul disco, non lo prende dalla memoria della chat. Riprendi il lavoro in una chat nuova, o in un altro strumento, e non perdi niente.

</td>
<td width="33%" valign="top">

**Regole fatte rispettare dal codice**

Le regole che non si devono rompere le fa rispettare un programma, non la buona volontà del modello. Il modello conversa; il motore controlla.

</td>
</tr>
</table>

## Come funziona

Il lavoro è diviso in fasi. Ognuna si chiude con un **cancello**: il tuo *sì*. Il motore lo registra insieme all'**impronta** (hash) dei file che hai visto. Se un file cambia dopo il sì, l'approvazione non vale più: *modificato* non è *approvato*.

```mermaid
flowchart LR
    P0["<b>0 · Ciak</b><br/>progetto, tetto di spesa"]:::now
    P1["<b>1 · Idea</b><br/>intervista → brief"]
    P2["<b>2 · Stile</b><br/>dai tuoi esempi"]
    P3["<b>3 · Elementi</b><br/>personaggi, prodotti, luoghi"]
    P4["<b>4 · Storia</b><br/>sceneggiatura + critica del ritmo"]
    P5["<b>5 · Storyboard</b><br/>inquadrature, camera, durate"]
    P6["<b>6 · Pacchetto</b><br/>prompt per il modello scelto"]
    P7["<b>7 · Ripresa</b><br/>generazione, controllo del take"]
    P0 -->|sì| P1 -->|sì| P2 -->|sì| P3 -->|sì| P4 -->|sì| P5 -->|sì| P6 -->|sì, a ogni spesa| P7
    classDef now stroke:#C9A227,stroke-width:3px
```

| # | Fase | Che cosa succede | Cancello |
|:-:|---|---|---|
| **0** | **Avvio (`/ciak`)** | **Progetto nuovo o già aperto, tetto di spesa, a che punto sei** | **il tetto di spesa** ✅ *disponibile* |
| 1 | Idea | Un'intervista, una domanda alla volta, con risposte proposte. Ne esce il brief | il brief |
| 2 | Stile | Dagli esempi che mandi al blocco di stile, con un'immagine di prova | lo stile |
| 3 | Elementi | Schede di personaggi, prodotti, oggetti e luoghi | una per elemento |
| 4 | Storia | Soggetto e sceneggiatura, poi una critica indipendente del ritmo | la storia |
| 5 | Storyboard | Inquadrature con durata, camera, azione, emozione, elementi in scena | lo storyboard |
| 6 | Pacchetto | Ogni inquadratura tradotta nel prompt del modello scelto, con le referenze | ogni spesa |
| 7 | Ripresa | Generazione, controllo del take, rifacimenti limitati | ogni clip |

Tra un cancello e l'altro il sistema lavora da solo; si ferma solo ai cancelli.

## Installazione

Serve **Python 3.10 o superiore**. Per le fasi video che arriveranno servirà anche **ffmpeg**; `doctor` ti dice se lo trova.

```bash
git clone https://github.com/valsecchi75/luchino-visconti.git
```

<details open>
<summary><b>Claude Code</b></summary>

```bash
claude plugin marketplace add "<cartella di luchino-visconti>"
claude plugin install visconti@luchino-visconti
```

Poi, in una sessione, scrivi `/visconti:ciak` (o `/ciak`).

Claude Code chiede il permesso prima di lanciare il motore. Per evitarlo solo per il motore, aggiungi una regola di permesso limitata a `visconti.py`.

</details>

<details open>
<summary><b>Codex</b></summary>

```bash
codex plugin marketplace add "<cartella di luchino-visconti>"
codex plugin add visconti@luchino-visconti
```

Codex lavora su una copia fatta al momento dell'installazione: dopo un aggiornamento del repository va reinstallato.
La sandbox predefinita di Codex non permette di scrivere in `~/.luchino-visconti/`, dove stanno le chiavi: `keys set` va lanciato in un terminale normale.

</details>

<details>
<summary><b>Il motore da solo, senza agente</b></summary>

```bash
python "skills/ciak/scripts/visconti.py" doctor
python "skills/ciak/scripts/visconti.py" new-project "D:/Lavori/Spot lattina" --name "Spot lattina"
python "skills/ciak/scripts/visconti.py" --project "D:/Lavori/Spot lattina" status
```

</details>

> [!IMPORTANT]
> In questa versione **la conversazione, i messaggi del motore e le cartelle dei progetti sono in italiano.** Il codice e i nomi dei campi JSON sono in inglese semplice.

## Che cosa c'è in questa versione

### Il motore

Un programma a riga di comando in Python, **solo libreria standard**: non c'è niente da installare oltre a Python. Sta in `skills/ciak/scripts/visconti.py`.

| Comando | Che cosa fa |
|---|---|
| `new-project "<cartella>" --name "<nome>"` | Crea un progetto: `visconti.json`, la cartella dei registri e un `.gitignore` che tiene fuori chiavi e file pesanti |
| `new-production "<nome>"` | Apre una produzione (un singolo video) dentro il progetto, con le sue cartelle di lavoro |
| `budget set <importo> --words="<parole>"` | Fissa il tetto di spesa, in dollari, e registra le tue parole esatte |
| `approve <che cosa> "<percorso>" --production <id> --words="<parole>"` | Registra un sì: che cosa, le tue parole, la data e l'impronta di ogni file approvato |
| `spend` | Quanto è stato speso, quanto resta, per quale produzione |
| `status` | Lo stato del progetto e il passo successivo, ricavati dai file. Con `--json` lo dà in JSON |
| `keys check` | Quali chiavi dei servizi ci sono e quali mancano: solo i nomi, mai i valori |
| `keys set <NOME>` | Salva una chiave. Lo lanci tu nel tuo terminale (su Windows: PowerShell o Windows Terminal, non Git Bash). Il valore si scrive senza vederlo e non passa mai dalla chat |
| `doctor` | Controlla il computer: Python, ffmpeg, la cartella dell'utente, il file delle chiavi |

<details>
<summary><b>Opzioni e codici di uscita</b></summary>

- `--project "<cartella>"` sceglie il progetto e va scritto **prima** del comando. Ogni comando ha il suo aiuto: `<comando> --help`.
- `0` vuol dire riuscito.
- Quando un comando non riesce, il motore scrive una riga che comincia con `ERRORE:` ed esce con:
  - `2`: comando scritto male, o operazione che non si può fare, compresi gli errori del disco;
  - `3`: un file dello stato è danneggiato, o un errore inatteso.
- L'uscita `1` è riservata ai cancelli di spesa che arrivano con le prossime versioni.
- Lanciato senza comando, il motore mostra l'aiuto.

</details>

### La skill `ciak`

`skills/ciak/SKILL.md` insegna all'agente come condurre la conversazione:
- una domanda per messaggio, con parole semplici;
- il motore lanciato per ogni cosa che conta;
- il risultato riferito, senza mai aggirare gli errori.

In Claude Code si richiama con `/visconti:ciak` o con `/ciak`. In entrambi gli strumenti parte anche quando scrivi «ciak» o dici che vuoi fare un video.

Due file di riferimento spiegano che cosa cambia tra Claude Code e Codex: permessi, sandbox, come si richiama una skill.

<details>
<summary><b>I registri e com'è fatto un progetto</b></summary>

Ogni progetto ha una cartella `registro/` per i file a sola aggiunta.
- `approvals.jsonl` nasce al primo sì; anche fissare il tetto di spesa è un sì.
- I registri della spesa (`spend.jsonl`) e dei lavori mandati ai modelli (`jobs.jsonl`) arrivano con la generazione.
- Li scrive solo il motore, e quello che ci entra non si riscrive. Resta sempre la traccia di chi ha detto sì, a che cosa e con quali parole.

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

</details>

## Sicurezza e riservatezza

> [!TIP]
> **Gratuito, e non incassa niente.** Il plugin non contiene sistemi di pagamento. Il *tetto di spesa* è un limite che metti tu a quanto vuoi spendere nei servizi di generazione che userai con le tue chiavi. Serve a fermare la spesa, non a farla.

- **In questa versione nessun comando va in rete.** Il motore legge e scrive solo file sul tuo computer.
- **Le chiavi non passano mai dalla chat.**
  - Le scrivi tu nel terminale con `keys set`, senza vederle.
  - Stanno fuori da ogni progetto, nella tua cartella utente (`~/.luchino-visconti/`).
  - Il motore mostra i nomi delle chiavi, mai i valori. `doctor` controlla che il file delle chiavi ci sia, senza aprirlo.
- **Le chiavi sono salvate in un file di testo semplice** (`~/.luchino-visconti/secrets/chiavi.env`).
  - Sui sistemi diversi da Windows il motore lo rende leggibile solo da te.
  - Su Windows lo protegge la tua cartella utente.
  - La variabile d'ambiente `VISCONTI_HOME` sposta la cartella.
- **Se incolli una chiave in chat,** la skill ti dice di non farlo, non la ripete e ti mostra il modo giusto per salvarla.
- **Niente di nascosto.** Nessuna telemetria, nessuna dipendenza esterna, nessun codice scaricato all'avvio. Il codice è tutto qui, leggibile.
- **Nessun nome nei progetti.** Se non dici chi firma, progetti e approvazioni sono firmati «Luchino Visconti».
- **Le tue parole restano nel progetto.** Ogni sì viene registrato in `registro/` con le parole esatte che hai scritto. Se metti un progetto sotto git e lo pubblichi, pubblichi anche quelle.

## Test

Dalla radice del repository:

```bash
python -m unittest discover -s tests -v
```

Sono 196 test. Su Windows uno viene saltato, perché lì i permessi dei file del tipo `0o600` non esistono.

## Che cosa arriva dopo

- [x] **Le fondamenta:** motore, `/ciak`, approvazioni con impronta, registri, chiavi, tetto di spesa
- [ ] **La fetta stretta:** uno spot di 15 secondi dall'idea alla clip approvata, con la generazione fatta a mano. Comprende idea, stile, scheda prodotto, storia, storyboard, pacchetto e controllo del take
- [ ] **Il registro dei modelli e la prima generazione via API:** un codice di conferma prima di ogni spesa, e il costo scritto accanto a ogni file
- [ ] **I provini:** un dizionario delle inquadrature, provato modello per modello
- [ ] **La bacheca:** una pagina che mostra libreria, produzioni, storyboard, take e spesa
- [ ] **Il mestiere per intero:** tutte le skill di regia, il lessico del cinema, le interviste per ogni forma d'opera

## Licenza

[MIT](LICENSE): puoi usarlo, modificarlo e ridistribuirlo, mantenendo l'avviso di licenza.

## Il nome

Omaggio a un grande regista italiano. Il progetto non ha legami con lui, con i suoi eredi o con chi ne gestisce l'opera.

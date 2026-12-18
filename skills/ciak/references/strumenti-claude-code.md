# Claude Code: che cosa cambia per `ciak`

Fatti letti il **17.12.2026**.
Vengono da una ricerca sugli strumenti fatta quel giorno, che cita le pagine indicate qui sotto.
Versione di Claude Code risultante quel giorno: CLI 2.1.351 del 16.12.2026 (changelog del produttore).
Uno strumento cambia in fretta: quando un fatto non torna, vale quello che vedi, e lo dici alla persona.

| Che cosa | In Claude Code | Fonte, letta il 17.12.2026 |
|---|---|---|
| Come si richiama la skill | Una skill di plugin si richiama come `/nome-plugin:nome-skill`. Per questo plugin: `/visconti:ciak`. Parte anche da sola quando la descrizione corrisponde alla richiesta. | code.claude.com/docs/en/skills, produttore |
| Le domande a scelta | Lo strumento `AskUserQuestion`: domande a scelta multipla, con la riga «Other» per il testo libero. | code.claude.com/docs/en/tools-reference, produttore |
| Guardare un'immagine dal disco | Lo strumento `Read` restituisce PNG, JPEG, GIF e WebP come contenuto visivo. Le ridimensiona se sono grandi e le rifiuta oltre i 128 MB. | code.claude.com/docs/en/tools-reference, produttore |
| La cartella della skill | `${CLAUDE_SKILL_DIR}` è la cartella della skill. Claude Code la sostituisce nel testo della skill. | code.claude.com/docs/en/skills, produttore |
| Lanciare i comandi | Lo strumento `Bash`; `PowerShell` su Windows senza Git for Windows. Nella modalità predefinita, Manual, Claude Code chiede alla persona prima di eseguire un comando; i comandi di sola lettura passano senza domanda. | code.claude.com/docs/en/permission-modes, produttore |

## Che cosa ne segue per `ciak`

- **Le domande.** Per una domanda con poche risposte possibili usa `AskUserQuestion`, con una domanda sola per chiamata. Vale la parte 6 della skill.
- **`<CIAK_DIR>`.** Nella parte 1 di `SKILL.md` c'è una riga con `${CLAUDE_SKILL_DIR}`. Se lì leggi un percorso vero, usalo al posto di `<CIAK_DIR>`.
- **Le conferme.** La persona può vedere una richiesta di conferma prima di un comando del motore. È lo strumento che la chiede, non il motore.
- **Le immagini.** In questa versione `ciak` non ne guarda. Serviranno alle fasi che arrivano con le versioni successive.

## Da verificare

Queste cose non sono ancora state provate su questo plugin. Finché non lo sono, non darle per certe.

- Se la skill si richiama anche come `/ciak`, oltre che come `/visconti:ciak`.
- Se la riga con `${CLAUDE_SKILL_DIR}` in `SKILL.md` arriva riempita con il percorso vero.
- Che conferme chiede Claude Code prima di lanciare `visconti.py`.
